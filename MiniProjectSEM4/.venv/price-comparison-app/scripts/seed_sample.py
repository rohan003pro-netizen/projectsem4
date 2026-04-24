"""Seed sample data for testing. Run after init_db: python scripts/seed_sample.py"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import SessionLocal
from database.models import MasterProduct, VendorOffer

def seed():
    db = SessionLocal()
    try:
        # Skip if already seeded
        if db.query(MasterProduct).first():
            print("Database already has data. Skipping seed.")
            return

        products = [
            ("Apple iPhone 15", "https://example.com/iphone.jpg"),
            ("Samsung Galaxy S24", "https://example.com/s24.jpg"),
            ("Sony WH-1000XM5", None),
        ]
        for name, img in products:
            norm = name.lower().strip()
            master = MasterProduct(
                canonical_name=name,
                normalized_name=norm,
                image_url=img,
            )
            db.add(master)
            db.commit()
            db.refresh(master)

            # Add dummy offers
            platforms = [
                ("Amazon", 79999, "https://amazon.in/iphone"),
                ("Flipkart", 78999, "https://flipkart.com/iphone"),
                ("Croma", 81999, "https://croma.com/iphone"),
            ]
            for platform, price, url in platforms:
                offer = VendorOffer(
                    master_product_id=master.id,
                    platform=platform,
                    price=price,
                    url=url,
                    raw_product_name=name,
                )
                db.add(offer)
            db.commit()

        print("Seeded sample data. Try searching 'iPhone' or 'Samsung'.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
