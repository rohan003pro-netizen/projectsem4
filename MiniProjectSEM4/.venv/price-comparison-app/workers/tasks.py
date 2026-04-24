"""Celery tasks - scraping and pipeline jobs."""

import json
from pathlib import Path

from workers.celery_app import celery_app

try:
    from config import settings
except ImportError:
    settings = type("Settings", (), {"STAGING_DIR": "./staging", "USE_PROXY": False})()


@celery_app.task(name="scrape.search_products", bind=True)
def scrape_search_task(self, query: str):
    """
    Scrape all platforms for a search query. Writes raw results to staging.
    Scheduled by cron (top 1000 electronics) or triggered by pipeline.
    """
    from workers.scrapers.runner import run_scrapers

    results = run_scrapers(query, use_proxy=settings.USE_PROXY)
    staging_path = Path(settings.STAGING_DIR) / f"raw_{query.replace(' ', '_')}_{self.request.id[:8]}.json"
    staging_path.parent.mkdir(parents=True, exist_ok=True)
    with open(staging_path, "w", encoding="utf-8") as f:
        json.dump({"query": query, "results": results}, f, indent=2)

    # Chain pipeline to clean and load into PostgreSQL
    pipeline_clean_and_load_task.delay(str(staging_path))

    return {"staging_file": str(staging_path), "query": query, "count": len(results)}


@celery_app.task(name="pipeline.clean_and_load")
def pipeline_clean_and_load_task(staging_file: str):
    """Run cleaning and dedupe on staging file, then load into PostgreSQL."""
    from pipeline.runner import run_pipeline

    run_pipeline(staging_file)
    return {"status": "ok", "file": staging_file}


@celery_app.task(name="scrape.full_refresh", bind=True)
def full_refresh_task(self):
    """Cron job: scrape top 1000 electronics from all platforms."""
    from config import settings

    for query in settings.TOP_SEARCH_QUERIES:
        scrape_search_task.delay(query)
    return {"status": "enqueued", "queries": settings.TOP_SEARCH_QUERIES}


@celery_app.task(name="scrape.refresh_product")
def refresh_product_task(master_product_id: int):
    """
    High-priority: refresh prices for one master product.
    Used by on-demand "Refresh" button.
    """
    from database.connection import SessionLocal
    from database.models import MasterProduct
    from workers.scrapers.runner import run_scrapers

    db = SessionLocal()
    try:
        product = db.query(MasterProduct).filter(MasterProduct.id == master_product_id).first()
        if not product:
            return {"error": "Product not found"}

        query = product.canonical_name
        results = run_scrapers(query, use_proxy=settings.USE_PROXY)
        # Pipeline will update this product's offers
        staging_path = Path(settings.STAGING_DIR) / f"refresh_{master_product_id}_{id(results) % 100000}.json"
        staging_path.parent.mkdir(parents=True, exist_ok=True)
        with open(staging_path, "w", encoding="utf-8") as f:
            json.dump({"query": query, "master_product_id": master_product_id, "results": results}, f)

        # Run pipeline synchronously so DB is updated before task completes
        from pipeline.runner import run_pipeline
        run_pipeline(str(staging_path))
        return {"status": "ok", "master_product_id": master_product_id}
    finally:
        db.close()
