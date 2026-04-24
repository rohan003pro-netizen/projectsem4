"""Data cleaning - strip noise from raw scrape output."""

import re


def normalize_price(val) -> float:
    if val is None:
        return 0.0
    s = str(val).strip()
    nums = re.sub(r"[^\d.]", "", s)
    try:
        return float(nums) if nums else 0.0
    except ValueError:
        return 0.0


def clean_product_name(name: str) -> str:
    if not name or not isinstance(name, str):
        return ""
    s = name.strip()
    # Remove extra whitespace
    s = re.sub(r"\s+", " ", s)
    # Truncate
    return s[:500] if len(s) > 500 else s


def clean_row(raw: dict) -> dict | None:
    """Clean a single raw product row. Returns None if invalid."""
    name = clean_product_name(raw.get("name") or raw.get("raw_product_name", ""))
    price = normalize_price(raw.get("price"))
    platform = str(raw.get("platform", "")).strip()
    url = str(raw.get("url", "")).strip()
    image_url = str(raw.get("image_url", "")).strip() or None

    if not name or not platform or price <= 0:
        return None

    return {
        "name": name,
        "price": price,
        "platform": platform,
        "url": url or None,
        "image_url": image_url,
    }
