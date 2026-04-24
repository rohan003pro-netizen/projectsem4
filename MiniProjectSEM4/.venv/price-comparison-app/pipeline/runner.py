"""Pipeline runner: load raw JSON from staging, clean, dedupe, load to PostgreSQL."""

import json
from datetime import datetime
from pathlib import Path

from .cleaner import clean_row
from .dedupe import cluster_products, pick_canonical_name


def run_pipeline(staging_file: str):
    """Load staging file, clean, dedupe, upsert into PostgreSQL."""
    path = Path(staging_file)
    if not path.exists():
        raise FileNotFoundError(f"Staging file not found: {staging_file}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_results = data.get("results", [])
    refresh_master_id = data.get("master_product_id")

    # Clean
    cleaned = []
    for r in raw_results:
        row = clean_row(r)
        if row:
            cleaned.append(row)

    if not cleaned:
        return

    # Dedupe (cluster by similar name)
    clusters = cluster_products(cleaned)

    sys_path = Path(__file__).resolve().parent.parent
    import sys
    sys.path.insert(0, str(sys_path))

    from database.connection import SessionLocal
    from database.models import MasterProduct, VendorOffer

    db = SessionLocal()
    try:
        if refresh_master_id:
            # On-demand refresh: only update this master product's offers
            master = db.query(MasterProduct).filter(MasterProduct.id == refresh_master_id).first()
            if not master:
                return
            for row in cleaned:
                platform = row.get("platform", "")
                existing = (
                    db.query(VendorOffer)
                    .filter(
                        VendorOffer.master_product_id == master.id,
                        VendorOffer.platform == platform,
                    )
                    .first()
                )
                now = datetime.utcnow()
                if existing:
                    existing.price = row.get("price", 0)
                    existing.url = row.get("url")
                    existing.raw_product_name = row.get("name")
                    existing.image_url = row.get("image_url")
                    existing.last_updated = now
                else:
                    offer = VendorOffer(
                        master_product_id=master.id,
                        platform=platform,
                        price=row.get("price", 0),
                        url=row.get("url"),
                        raw_product_name=row.get("name"),
                        image_url=row.get("image_url"),
                    )
                    db.add(offer)
            master.updated_at = datetime.utcnow()
            db.commit()
            return

        for cluster in clusters:
            canonical = pick_canonical_name(cluster)
            if not canonical:
                continue

            # Find or create MasterProduct
            norm = canonical.lower().strip()
            master = db.query(MasterProduct).filter(MasterProduct.normalized_name == norm).first()
            if not master:
                master = MasterProduct(
                    canonical_name=canonical,
                    normalized_name=norm,
                    image_url=cluster[0].get("image_url"),
                )
                db.add(master)
                db.commit()
                db.refresh(master)

            # Upsert VendorOffers (by platform)
            for row in cluster:
                platform = row.get("platform", "")
                existing = (
                    db.query(VendorOffer)
                    .filter(
                        VendorOffer.master_product_id == master.id,
                        VendorOffer.platform == platform,
                    )
                    .first()
                )
                now = datetime.utcnow()
                if existing:
                    existing.price = row.get("price", 0)
                    existing.url = row.get("url")
                    existing.raw_product_name = row.get("name")
                    existing.image_url = row.get("image_url")
                    existing.last_updated = now
                else:
                    offer = VendorOffer(
                        master_product_id=master.id,
                        platform=platform,
                        price=row.get("price", 0),
                        url=row.get("url"),
                        raw_product_name=row.get("name"),
                        image_url=row.get("image_url"),
                    )
                    db.add(offer)

            db.commit()
    finally:
        db.close()
