"""
Selenium-based scrapers (fallback when Playwright is blocked or unavailable).
Uses webdriver-manager for automatic Chrome driver setup.
"""
import re
from urllib.parse import quote_plus

from .base import ProductResult

# Lazy import to avoid requiring Selenium when not used
_selenium_available = None


def _check_selenium():
    global _selenium_available
    if _selenium_available is None:
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.chrome.options import Options
            from webdriver_manager.chrome import ChromeDriverManager
            _selenium_available = True
        except ImportError:
            _selenium_available = False
    return _selenium_available


def _parse_price(s: str) -> float:
    if not s:
        return 0.0
    nums = re.sub(r"[^\d.]", "", s)
    try:
        return float(nums) if nums else 0.0
    except ValueError:
        return 0.0


def scrape_amazon_selenium(query: str, headless: bool = True) -> list[ProductResult]:
    """Selenium-based Amazon scraper."""
    if not _check_selenium():
        return []

    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager

    results = []
    url = f"https://www.amazon.in/s?k={quote_plus(query)}"

    try:
        options = Options()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"
        )
        driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()), options=options
        )
        driver.get(url)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[data-component-type="s-search-result"]'))
        )
        import time
        time.sleep(2)
        items = driver.find_elements(By.CSS_SELECTOR, '[data-component-type="s-search-result"]')
        for item in items[:12]:
            try:
                title_el = item.find_elements(By.CSS_SELECTOR, "h2 a span")
                title = title_el[0].text if title_el else ""
                price_el = item.find_elements(By.CSS_SELECTOR, ".a-price .a-offscreen")
                price_str = price_el[0].text if price_el else ""
                link_el = item.find_elements(By.CSS_SELECTOR, "h2 a")
                href = link_el[0].get_attribute("href") if link_el else ""
                img_el = item.find_elements(By.CSS_SELECTOR, "img.s-image")
                img_url = img_el[0].get_attribute("src") if img_el else None
                price = _parse_price(price_str)
                if title and price > 0:
                    results.append(
                        ProductResult(
                            name=title.strip()[:200],
                            price=price,
                            url=href or url,
                            platform="Amazon (Selenium)",
                            image_url=img_url,
                        )
                    )
            except Exception:
                continue
        driver.quit()
    except Exception as e:
        print(f"Amazon Selenium scraper error: {e}")
    return results


def scrape_flipkart_selenium(query: str, headless: bool = True) -> list[ProductResult]:
    """Selenium-based Flipkart scraper."""
    if not _check_selenium():
        return []

    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from webdriver_manager.chrome import ChromeDriverManager

    results = []
    url = f"https://www.flipkart.com/search?q={quote_plus(query)}"

    try:
        options = Options()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()), options=options
        )
        driver.get(url)
        import time
        time.sleep(4)
        items = driver.find_elements(By.CSS_SELECTOR, '[data-id]')
        if not items:
            items = driver.find_elements(By.CSS_SELECTOR, 'div[class*="_2kHMtA"]')
        for item in items[:12]:
            try:
                title_el = item.find_elements(By.CSS_SELECTOR, "a[title], ._4rR01T, [class*='s1Q9rs']")
                title = title_el[0].get_attribute("title") or title_el[0].text if title_el else ""
                price_el = item.find_elements(By.CSS_SELECTOR, "._30jeq3, [class*='_30jeq3']")
                price_str = price_el[0].text if price_el else ""
                link_el = item.find_elements(By.CSS_SELECTOR, "a[href*='/p/']")
                href = link_el[0].get_attribute("href") if link_el else ""
                if href and not href.startswith("http"):
                    href = "https://www.flipkart.com" + href
                img_el = item.find_elements(By.CSS_SELECTOR, "img")
                img_url = img_el[0].get_attribute("src") if img_el else None
                price = _parse_price(price_str)
                if title and price > 0:
                    results.append(
                        ProductResult(
                            name=str(title).strip()[:200],
                            price=price,
                            url=href or url,
                            platform="Flipkart (Selenium)",
                            image_url=img_url,
                        )
                    )
            except Exception:
                continue
        driver.quit()
    except Exception as e:
        print(f"Flipkart Selenium scraper error: {e}")
    return results
