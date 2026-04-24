"""Search endpoint - queries PostgreSQL only. Returns in milliseconds."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_

from database.models import MasterProduct, VendorOffer
from api.db import get_db

router = APIRouter(prefix="/api", tags=["search"])

# Query suggestions when no results
QUERY_SUGGESTIONS = {
    "iphone 17": ["iPhone 16", "iPhone 15"],
    "iphone 18": ["iPhone 16", "iPhone 15"],
    "samsung galaxy s26": ["Samsung Galaxy S24", "Samsung Galaxy"],
}


def _get_suggestions(query: str) -> list[str]:
    return QUERY_SUGGESTIONS.get(query.lower().strip(), [])


@router.get("/search")
def search(
    q: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
):
    """Query database only. Returns instantly. No scraping."""
    # Build search terms from query (e.g. "iphone 15" -> ["%iphone%", "%15%"])
    terms = [t.strip() for t in q.split() if len(t.strip()) >= 2]
    if not terms:
        return {
            "query": q,
            "products": [],
            "count": 0,
            "platforms_found": [],
            "suggested_queries": _get_suggestions(q),
        }

    # Match master_products where canonical_name contains ALL terms (ILIKE)
    conditions = [MasterProduct.canonical_name.ilike(f"%{t}%") for t in terms]

    products = (
        db.query(MasterProduct)
        .filter(and_(*conditions))
        .all()
    )

    # Collect all vendor offers for these products, sorted by price
    result_rows = []
    platforms_found = set()
    for p in products:
        for offer in p.offers:
            platforms_found.add(offer.platform)
            result_rows.append({
                "master_product_id": p.id,
                "name": p.canonical_name,
                "price": offer.price,
                "url": offer.url or "",
                "platform": offer.platform,
                "image_url": offer.image_url or p.image_url or "",
                "last_updated": offer.last_updated.isoformat() if offer.last_updated else None,
            })

    result_rows.sort(key=lambda x: x["price"])

    return {
        "query": q,
        "products": result_rows,
        "count": len(result_rows),
        "platforms_found": list(platforms_found),
        "suggested_queries": _get_suggestions(q) if len(result_rows) == 0 else [],
    }
