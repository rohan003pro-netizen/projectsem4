"""Scraper runner - uses Selenium/UC with optional rotating proxy."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

# Import existing scrapers
from scrapers.selenium_scrapers import (
    scrape_amazon,
    scrape_flipkart,
    scrape_croma,
    scrape_reliance_digital,
)


def run_scrapers(query: str, use_proxy: bool = False) -> list[dict]:
    """
    Run all platform scrapers. Returns list of raw product dicts.
    Proxy support: set USE_PROXY=True and PROXY_URL in config.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    scrapers = [scrape_amazon, scrape_flipkart, scrape_croma, scrape_reliance_digital]
    results = []

    # Run scrapers in parallel (each uses its own browser instance)
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(fn, query, headless=True): fn for fn in scrapers}
        for future in as_completed(futures):
            try:
                items = future.result()
                for item in items:
                    results.append(item.to_dict())
            except Exception as e:
                print(f"Scraper error: {e}")

    return results
