import re
from database.connection import SessionLocal
from database.models import MasterProduct, VendorOffer

def scrub():
    db = SessionLocal()
    try:
        # Fetch all master products
        products = db.query(MasterProduct).all()
        deleted_count = 0
        for p in products:
            if not p.canonical_name:
                continue
            name = p.canonical_name.strip()
            if len(name) < 8 or re.match(r"(?i)^(add|apple|add to compare|to compare|currently|unavailable|\d+\.)$", name):
                db.delete(p)
                deleted_count += 1
        
        db.commit()
        print(f"Scrubbed {deleted_count} garbage MasterProducts.")
        
        # Scrub VendorOffers if they exist independently
        offers = db.query(VendorOffer).all()
        deleted_offers = 0
        for o in offers:
            if not o.url:
                continue
            if len(o.url) < 5 or "javascript" in o.url.lower():
                db.delete(o)
                deleted_offers += 1
        
        db.commit()
        print(f"Scrubbed {deleted_offers} VendorOffers.")
    finally:
        db.close()

if __name__ == "__main__":
    scrub()
