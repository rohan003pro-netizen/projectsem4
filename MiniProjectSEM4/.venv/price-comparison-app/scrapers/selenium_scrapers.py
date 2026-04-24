"""
Selenium-based scrapers for Amazon, Flipkart, Croma, Reliance Digital.
Uses undetected-chromedriver to reduce anti-bot blocking.
Includes retry logic, longer waits, and flexible selectors.
"""
import random
import re
import time
from urllib.parse import quote_plus

from .base import ProductResult

# Try undetected_chromedriver first (better anti-bot evasion)
try:
    import undetected_chromedriver as uc
    UC_AVAILABLE = True
except ImportError:
    UC_AVAILABLE = False

# Fallback to regular Selenium
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _parse_price(s: str) -> float:
    if not s:
        return 0.0
    nums = re.sub(r"[^\d.]", "", str(s))
    try:
        return float(nums) if nums else 0.0
    except ValueError:
        return 0.0


def _random_delay(min_s: float = 1.5, max_s: float = 3.5):
    time.sleep(random.uniform(min_s, max_s))


def _create_driver(headless: bool = True):
    """Create Chrome driver - prefer undetected-chromedriver for anti-bot evasion."""
    if not SELENIUM_AVAILABLE and not UC_AVAILABLE:
        raise ImportError("Selenium or undetected-chromedriver required")

    if UC_AVAILABLE:
        try:
            options = uc.ChromeOptions()
            if headless:
                options.add_argument("--headless=new")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--window-size=1920,1080")
            driver = uc.Chrome(options=options, use_subprocess=True)
            return driver
        except Exception as e:
            print(f"undetected-chromedriver failed ({e}), falling back to regular Chrome")

    # Fallback: regular Selenium with stealth-like options
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-infobars")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(f"user-agent={USER_AGENT}")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), options=options
    )


def _scroll_page(driver):
    """Scroll to trigger lazy loading."""
    try:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(0.8)
        driver.execute_script("window.scrollTo(0, 0);")
    except Exception:
        pass


def _run_with_retry(scraper_fn, query: str, headless: bool, max_retries: int = 2) -> list[ProductResult]:
    """Run scraper with retries."""
    last_error = None
    for attempt in range(max_retries):
        try:
            results = scraper_fn(query, headless)
            if results:
                return results
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                _random_delay(2, 4)
    if last_error:
        print(f"Scraper error after {max_retries} attempts: {last_error}")
    return []


def scrape_amazon(query: str, headless: bool = True) -> list[ProductResult]:
    """Scrape Amazon India for electronics."""
    results = []
    url = f"https://www.amazon.in/s?k={quote_plus(query)}"
    if not SELENIUM_AVAILABLE and not UC_AVAILABLE:
        return results

    def _scrape(query: str, headless: bool) -> list[ProductResult]:
        driver = _create_driver(headless)
        try:
            driver.get(url)
            _random_delay(2, 4)
            # Wait for search results - try multiple selectors
            selectors = [
                '[data-component-type="s-search-result"]',
                '.s-result-item[data-component-type="s-search-result"]',
                'div[data-asin]',
            ]
            items = []
            for sel in selectors:
                try:
                    WebDriverWait(driver, 18).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                    )
                    items = driver.find_elements(By.CSS_SELECTOR, sel)
                    items = [i for i in items if i.get_attribute("data-asin")]
                    if len(items) >= 3:
                        break
                except Exception:
                    continue

            _scroll_page(driver)
            _random_delay(1, 2)

            for item in items[:15]:
                try:
                    title_el = item.find_elements(By.CSS_SELECTOR, "h2 a span")
                    title = title_el[0].text if title_el else ""
                    # Price: try multiple selectors (Amazon uses .a-offscreen or .a-price-whole)
                    price_el = (
                        item.find_elements(By.CSS_SELECTOR, ".a-price .a-offscreen") or
                        item.find_elements(By.CSS_SELECTOR, ".a-price-whole") or
                        item.find_elements(By.CSS_SELECTOR, "span.a-price span")
                    )
                    price_str = price_el[0].text if price_el else ""
                    link_el = item.find_elements(By.CSS_SELECTOR, "h2 a")
                    href = link_el[0].get_attribute("href") if link_el else ""
                    img_el = item.find_elements(By.CSS_SELECTOR, "img.s-image, img")
                    img_url = img_el[0].get_attribute("src") if img_el else None
                    price = _parse_price(price_str)
                    if title and price > 0 and len(title) > 2:
                        results.append(
                            ProductResult(
                                name=title.strip()[:200],
                                price=price,
                                url=href or url,
                                platform="Amazon",
                                image_url=img_url,
                            )
                        )
                except Exception:
                    continue
        finally:
            driver.quit()
        return results

    return _run_with_retry(_scrape, query, headless)


def scrape_flipkart(query: str, headless: bool = True) -> list[ProductResult]:
    """Scrape Flipkart for electronics."""
    results = []
    url = f"https://www.flipkart.com/search?q={quote_plus(query)}"
    if not SELENIUM_AVAILABLE and not UC_AVAILABLE:
        return results

    def _scrape(query: str, headless: bool) -> list[ProductResult]:
        driver = _create_driver(headless)
        try:
            driver.get(url)
            _random_delay(3, 5)
            # Flipkart loads dynamically - wait for product grid
            item_selectors = [
                '[data-id]',
                'div[class*="_2kHMtA"]',
                'div[class*="_1AtVbE"]',
                'div[class*="tUxRFH"]',
                'a[href*="/p/"]',
            ]
            items = []
            for sel in item_selectors:
                try:
                    WebDriverWait(driver, 15).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                    )
                    _random_delay(2, 3)
                    found = driver.find_elements(By.CSS_SELECTOR, sel)
                    # Filter to product-like items (have link to /p/)
                    items = [i for i in found if "/p/" in (i.get_attribute("href") or "")]
                    if not items:
                        items = found
                    if len(items) >= 3:
                        break
                except Exception:
                    continue

            _scroll_page(driver)
            _random_delay(1, 2)

            for item in items[:15]:
                try:
                    title_el = item.find_elements(By.CSS_SELECTOR, "a[title], ._4rR01T, [class*='s1Q9rs']")
                    title = ""
                    if title_el:
                        title = title_el[0].get_attribute("title") or title_el[0].text or ""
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
                                platform="Flipkart",
                                image_url=img_url,
                            )
                        )
                except Exception:
                    continue
        finally:
            driver.quit()
        return results

    return _run_with_retry(_scrape, query, headless)


def scrape_croma(query: str, headless: bool = True) -> list[ProductResult]:
    """Scrape Croma for electronics."""
    results = []
    url = f"https://www.croma.com/search/?q={quote_plus(query)}"
    if not SELENIUM_AVAILABLE and not UC_AVAILABLE:
        return results

    def _scrape(query: str, headless: bool) -> list[ProductResult]:
        driver = _create_driver(headless)
        try:
            driver.get(url)
            _random_delay(3, 5)
            item_selectors = [
                "li.product-item",
                "[class*='product-item']",
                "ul.product-grid li",
                "div[data-product-id]",
                "a[href*='/p/']",
            ]
            items = []
            for sel in item_selectors:
                try:
                    WebDriverWait(driver, 15).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                    )
                    _random_delay(2, 3)
                    items = driver.find_elements(By.CSS_SELECTOR, sel)
                    if len(items) >= 3:
                        break
                except Exception:
                    continue

            _scroll_page(driver)

            for item in items[:15]:
                try:
                    title_el = item.find_elements(By.CSS_SELECTOR, "h3 a, a[href*='/p/'], [class*='product-title'], h3")
                    title = title_el[0].text if title_el else ""
                    price_el = item.find_elements(By.CSS_SELECTOR, ".amount, [class*='price'], .new-price, [class*='Amount']")
                    price_str = price_el[0].text if price_el else ""
                    link_el = item.find_elements(By.CSS_SELECTOR, "a[href*='/p/'], a[href*='croma.com']")
                    href = link_el[0].get_attribute("href") if link_el else ""
                    if href and not href.startswith("http"):
                        href = "https://www.croma.com" + href
                    img_el = item.find_elements(By.CSS_SELECTOR, "img")
                    img_url = img_el[0].get_attribute("src") if img_el else None
                    price = _parse_price(price_str)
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
        finally:
            driver.quit()
        return results

    return _run_with_retry(_scrape, query, headless)


def scrape_reliance_digital(query: str, headless: bool = True) -> list[ProductResult]:
    """Scrape Reliance Digital for electronics."""
    results = []
    url = f"https://www.reliancedigital.in/search?q={quote_plus(query)}"
    if not SELENIUM_AVAILABLE and not UC_AVAILABLE:
        return results

    def _scrape(query: str, headless: bool) -> list[ProductResult]:
        driver = _create_driver(headless)
        try:
            driver.get(url)
            _random_delay(3, 5)
            item_selectors = [
                "div.sp__grid",
                "div[class*='product']",
                "a[href*='/product']",
                "li.pb-item",
                "[class*='ProductCard']",
            ]
            items = []
            for sel in item_selectors:
                try:
                    WebDriverWait(driver, 15).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                    )
                    _random_delay(2, 3)
                    items = driver.find_elements(By.CSS_SELECTOR, sel)
                    if len(items) >= 2:
                        break
                except Exception:
                    continue

            _scroll_page(driver)

            for item in items[:15]:
                try:
                    title_el = item.find_elements(By.CSS_SELECTOR, "p, h2, h3, [class*='head'], [class*='text'], .slp__ttl")
                    title = title_el[0].text if title_el else ""
                    price_el = item.find_elements(By.CSS_SELECTOR, "[class*='price'], .slp__prc, [class*='Amount'], .TextWeb__Text")
                    price_str = price_el[0].text if price_el else ""
                    link_el = item.find_elements(By.CSS_SELECTOR, "a[href*='/product']")
                    href = ""
                    if link_el:
                        href = link_el[0].get_attribute("href") or ""
                    elif item.tag_name.lower() == "a":
                        href = item.get_attribute("href") or ""
                    if href and not href.startswith("http"):
                        href = "https://www.reliancedigital.in" + href
                    img_el = item.find_elements(By.CSS_SELECTOR, "img")
                    img_url = img_el[0].get_attribute("src") if img_el else None
                    price = _parse_price(price_str)
                    if title and price > 0 and len(str(title).strip()) > 3:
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
        finally:
            driver.quit()
        return results

    return _run_with_retry(_scrape, query, headless)
