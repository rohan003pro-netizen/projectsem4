"""PostgreSQL schema: Master Product + Vendor Offers (1-to-Many)."""
from datetime import datetime
from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship

from .connection import Base


class MasterProduct(Base):
    """Canonical product - one row per unique product after deduplication."""
    __tablename__ = "master_products"

    id = Column(Integer, primary_key=True, autoincrement=True)
    canonical_name = Column(String(500), nullable=False, index=True)
    normalized_name = Column(String(500), nullable=True, index=True)  # lower, trimmed for search
    image_url = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    offers = relationship("VendorOffer", back_populates="master_product", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "canonical_name": self.canonical_name,
            "image_url": self.image_url or "",
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class VendorOffer(Base):
    """Price offer from a single vendor/platform - linked to Master Product."""
    __tablename__ = "vendor_offers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    master_product_id = Column(Integer, ForeignKey("master_products.id", ondelete="CASCADE"), nullable=False, index=True)
    platform = Column(String(100), nullable=False, index=True)  # Amazon, Flipkart, Croma, Reliance Digital
    raw_product_name = Column(String(500), nullable=True)
    price = Column(Float, nullable=False)
    url = Column(Text, nullable=True)
    image_url = Column(Text, nullable=True)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    master_product = relationship("MasterProduct", back_populates="offers")

    def to_dict(self):
        return {
            "id": self.id,
            "platform": self.platform,
            "price": self.price,
            "url": self.url or "",
            "image_url": self.image_url or "",
            "raw_product_name": self.raw_product_name or "",
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
        }


