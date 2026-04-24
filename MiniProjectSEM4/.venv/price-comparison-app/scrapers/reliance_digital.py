import asyncio
import re
from urllib.parse import quote_plus

from playwright.async_api import async_playwright

from .base import ProductResult, BaseScraper


class RelianceDigitalScraper(BaseScraper):
    def __init__(self, headless: bool = True):
        self.headless = headless

    async def search(self, query: str) -> list[ProductResult]:
        results = []
        url = f"https://www.reliancedigital.in/search?q={quote_plus(query)}"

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
                    "div.sp__grid",
                    "div[class*='product']",
                    "li.pb-item",
                    "[class*='ProductCard']",
                    ".slider-text",
                ]
                items = []
                for sel in selectors:
                    items = await page.query_selector_all(sel)
                    if len(items) > 2:
                        break

                # Fallback: try common product container
                if not items:
                    items = await page.query_selector_all("a[href*='/product']")

                for item in items[:12]:
                    try:
                        title_el = await item.query_selector("p.sp__name") or await item.query_selector(".sp__name") or await item.query_selector(".pdp__title") or await item.query_selector("[class*='product-title']") or await item.query_selector("[class*='name']") or await item.query_selector("p") or await item.query_selector("h2") or await item.query_selector("[class*='head']")
                        title = await title_el.inner_text() if title_el else ""

                        price_el = await item.query_selector("[class*='price']") or await item.query_selector(".slp__prc") or await item.query_selector("span[class*='Amount']") or await item.query_selector(".TextWeb__Text")
                        price_str = await price_el.inner_text() if price_el else ""

                        link_el = item if await item.get_attribute("href") else await item.query_selector("a[href*='/product']")
                        href = await link_el.get_attribute("href") if link_el else ""
                        
                        if href and href.startswith("javascript"):
                            href = ""

                        if href and not href.startswith("http"):
                            href = "https://www.reliancedigital.in" + href

                        img_el = await item.query_selector("img")
                        img_url = await img_el.get_attribute("src") if img_el else None

                        price = self._parse_price(price_str)
                        if title and price > 0 and len(title) > 3:
                            results.append(
                                ProductResult(
                                    name=str(title).strip()[:200],
                                    price=price,
                                    url=href or url,
                                    platform="Reliance Digital",
                                    image_url=img_url,
                                )
                            )
                    except Exception:
                        continue

                await browser.close()
        except Exception as e:
            print(f"Reliance Digital scraper error: {e}")

        return results

    def _parse_price(self, s: str) -> float:
        if not s:
            return 0.0
        nums = re.sub(r"[^\d.]", "", s)
        try:
            return float(nums) if nums else 0.0
        except ValueError:
            return 0.0
