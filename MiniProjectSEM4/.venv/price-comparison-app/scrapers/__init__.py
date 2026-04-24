from .base import ProductResult, BaseScraper

# Playwright scrapers (optional - requires Python 3.10-3.12)
try:
    from .amazon import AmazonScraper
    from .flipkart import FlipkartScraper
    from .croma import CromaScraper
    from .reliance_digital import RelianceDigitalScraper
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    AmazonScraper = FlipkartScraper = CromaScraper = RelianceDigitalScraper = None
    PLAYWRIGHT_AVAILABLE = False

# Selenium scrapers (primary - works on all Python versions)
from .selenium_scrapers import (
    scrape_amazon,
    scrape_flipkart,
    scrape_croma,
    scrape_reliance_digital,
)

__all__ = [
    "ProductResult",
    "BaseScraper",
    "scrape_amazon",
    "scrape_flipkart",
    "scrape_croma",
    "scrape_reliance_digital",
]
