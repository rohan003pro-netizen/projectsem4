import asyncio
import re
from urllib.parse import quote_plus

from playwright.async_api import async_playwright

from .base import ProductResult, BaseScraper


class FlipkartScraper(BaseScraper):
    def __init__(self, headless: bool = True):
        self.headless = headless

    async def search(self, query: str) -> list[ProductResult]:
        results = []
        url = f"https://www.flipkart.com/search?q={quote_plus(query)}"

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=self.headless)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                page = await context.new_page()

                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                await asyncio.sleep(3)

                # Flipkart uses various class names - try multiple selectors
                selectors = [
                    '[data-id]',
                    'div[data-tkid]',
                    '._1AtVbE',
                    '[class*="_2kHMtA"]',
                ]
                items = []
                for sel in selectors:
                    items = await page.query_selector_all(sel)
                    if len(items) > 2:
                        break

                for item in items[:12]:
                    try:
                        # Flipkart recently updated UI: wrapping whole card in <a> and breaking title into KzD99D
                        title_el = await item.query_selector("div.KzD99D") or await item.query_selector("a[title]") or await item.query_selector("._4rR01T") or await item.query_selector("[class*='s1Q9rs']")
                        link_el = await item.query_selector("a[href*='/p/']") or await item.query_selector("a[href*='flipkart.com']")
                        title = ""
                        
                        img_el = await item.query_selector("img[src*='flipkart']") or await item.query_selector("img")
                        
                        if title_el:
                            title = await title_el.get_attribute("title") or await title_el.inner_text()
                        elif link_el:
                            # Do NOT use link_el inner_text directly because it dumps the entire card content
                            if img_el:
                                title = await img_el.get_attribute("alt") or ""
                        
                        if "add to compare" in title.lower() or not title or len(title) < 5:
                            if img_el:
                                title = await img_el.get_attribute("alt") or title
                        
                        title = re.sub(r"(?i)add to compare", "", title).strip()

                        price_el = await item.query_selector("div.Nx9B0j") or await item.query_selector("._30jeq3") or await item.query_selector("[class*='_30jeq3']") or await item.query_selector(".price")
                        price_str = await price_el.inner_text() if price_el else ""

                        link_el = await item.query_selector("a[href*='/p/']") or await item.query_selector("a[href*='flipkart.com']")
                        href = await link_el.get_attribute("href") if link_el else ""
                        
                        if href and href.startswith("javascript"):
                            href = ""

                        if href and not href.startswith("http"):
                            href = "https://www.flipkart.com" + href

                        img_el = await item.query_selector("img[src*='flipkart']") or await item.query_selector("img")
                        img_url = await img_el.get_attribute("src") if img_el else None

                        price = self._parse_price(price_str)
                        
                        # Final aggressive validation to ensure we reject layout blocks (paginators, currently unavailable strings, bare compare buttons)
                        if len(title) < 8: continue
                        if re.match(r"(?i)^(add|apple|add to compare|to compare|currently|unavailable|\d+\.)$", title.strip()): continue
                        
                        if title and price > 0:
                            results.append(
                                ProductResult(
                                    name=str(title).strip()[:200],
                                    price=price,
                                    url=href or url,
                                    platform="Flipkart",
                                    image_url=img_url,
                                )
                            )
                    except Exception:
                        continue

                await browser.close()
        except Exception as e:
            print(f"Flipkart scraper error: {e}")

        return results

    def _parse_price(self, s: str) -> float:
        if not s:
            return 0.0
        nums = re.sub(r"[^\d.]", "", s)
        try:
            return float(nums) if nums else 0.0
        except ValueError:
            return 0.0
