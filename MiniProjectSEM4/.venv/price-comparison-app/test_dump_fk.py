import asyncio
from scrapers.flipkart import FlipkartScraper

async def run():
    scraper = FlipkartScraper(headless=True)
    res = await scraper.search("iphone 15")
    for r in res[:5]:
        print(r)

if __name__ == "__main__":
    asyncio.run(run())
