import asyncio
import re
from urllib.parse import quote_plus

from playwright.async_api import async_playwright

from .base import ProductResult, BaseScraper


class CromaScraper(BaseScraper):
    def __init__(self, headless: bool = True):
        self.headless = headless

    async def search(self, query: str) -> list[ProductResult]:
        results = []
        url = f"https://www.croma.com/search/?q={quote_plus(query)}"

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=self.headless)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                page = await context.new_page()

                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                await asyncio.sleep(3)

                selectors = [
                    "li.product-item",
                    "[class*='product-item']",
                    ".cp-product",
                    "ul.product-grid li",
                    "div[data-product]",
                ]
                items = []
                for sel in selectors:
                    items = await page.query_selector_all(sel)
                    if len(items) > 2:
                        break

                for item in items[:12]:
                    try:
                        title_el = await item.query_selector("h3 a") or await item.query_selector("a[href*='/p/']") or await item.query_selector("[class*='product-title']")
                        title = await title_el.inner_text() if title_el else ""

                        price_el = await item.query_selector(".amount") or await item.query_selector("[class*='price']") or await item.query_selector(".new-price") or await item.query_selector("span[class*='price']")
                        price_str = await price_el.inner_text() if price_el else ""

                        link_el = await item.query_selector("a[href*='/p/']") or await item.query_selector("a[href*='croma.com']")
                        href = await link_el.get_attribute("href") if link_el else ""
                        
                        if href and href.startswith("javascript"):
                            href = ""

                        if href and not href.startswith("http"):
                            href = "https://www.croma.com" + href

                        img_el = await item.query_selector("img")
                        img_url = None
                        if img_el:
                            img_url = await img_el.get_attribute("data-src")
                            if not img_url:
                                img_url = await img_el.get_attribute("src")

                        price = self._parse_price(price_str)
                        if title and price > 0:
                            results.append(
                                ProductResult(
                                    name=str(title).strip()[:200],
                                    price=price,
                                    url=href or url,
                                    platform="Croma",
                                    image_url=img_url,
                                )
                            )
                    except Exception:
                        continue

                await browser.close()
        except Exception as e:
            print(f"Croma scraper error: {e}")

        return results

    def _parse_price(self, s: str) -> float:
        if not s:
            return 0.0
        nums = re.sub(r"[^\d.]", "", s)
        try:
            return float(nums) if nums else 0.0
        except ValueError:
            return 0.0
