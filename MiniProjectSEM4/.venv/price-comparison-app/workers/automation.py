# workers/automation.py
import json
import re
from pathlib import Path
from typing import Literal

from playwright.async_api import async_playwright, Page, BrowserContext

VendorType = Literal["amazon", "flipkart", "croma"]

BASE_DIR = Path(__file__).parent.parent
COOKIES_DIR = BASE_DIR / "cookies"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"
COOKIES_DIR.mkdir(exist_ok=True)
SCREENSHOTS_DIR.mkdir(exist_ok=True)


async def _load_cookies_if_exist(context: BrowserContext, vendor: VendorType) -> None:
    cookie_file = COOKIES_DIR / f"cookies_{vendor}.json"
    if not cookie_file.exists():
        return
    data = json.loads(cookie_file.read_text(encoding="utf-8"))
    await context.add_cookies(data)


async def _navigate_to_product(page: Page, product_url: str) -> None:
    # Sanity check: Remove any 'javascript:void(0)' that might have leaked into the URL
    clean_url = product_url.split("javascript:")[0]
    clean_url = clean_url.replace("&amp;", "&")
    
    if not clean_url or not clean_url.startswith("http"):
        raise ValueError(f"Invalid product URL: {product_url}")
        
    await page.goto(clean_url, wait_until="domcontentloaded")
    await page.wait_for_timeout(1500)


async def _is_out_of_stock(page: Page) -> bool:
    try:
        # Amazon strict unavailable
        if await page.get_by_text("Currently unavailable.", exact=True).is_visible():
            return True
        # Flipkart / Croma typical OOS buttons
        if await page.get_by_role("button", name="NOTIFY ME", exact=True).is_visible():
            return True
        if await page.get_by_role("button", name="SOLD OUT", exact=True).is_visible():
            return True
    except Exception:
        pass
    return False


# ---------- AMAZON ----------

async def _amazon_add_to_cart(page: Page) -> None:
    for sel in ["#buybox", "#dp", "#centerCol", "#rightCol"]:
        try:
            loc = page.locator(sel)
            if await loc.count():
                await loc.first.scroll_into_view_if_needed(timeout=5000)
                break
        except Exception:
            pass

    for _ in range(2):
        try:
            if await page.locator("#add-to-cart-button:visible").count():
                break
        except Exception:
            pass
        await page.mouse.wheel(0, 80)
        await page.wait_for_timeout(250)

    try:
        await page.locator("#submit\\.add-to-cart:visible").click(timeout=8000)
        await page.wait_for_timeout(2000)
        return
    except Exception:
        pass

    try:
        await page.locator("#add-to-cart-button:visible").click(timeout=8000)
        await page.wait_for_timeout(2000)
        return
    except Exception:
        pass

    try:
        await page.get_by_text("Add to cart", exact=False).click(timeout=8000)
        await page.wait_for_timeout(2000)
        return
    except Exception:
        pass

    await page.screenshot(path=str(SCREENSHOTS_DIR / "before_add_to_cart.png"), full_page=True)


async def _amazon_go_to_checkout(page: Page) -> None:
    try:
        await page.locator("input[name='proceedToRetailCheckout']").click(timeout=10000)
        await page.wait_for_timeout(2000)
        return
    except Exception:
        pass
    try:
        await page.get_by_role("button", name="Proceed to Buy").click(timeout=10000)
        await page.wait_for_timeout(2000)
    except Exception:
        return


async def _amazon_select_address_and_delivery(page: Page) -> None:
    address_buttons = ["Use this address", "Deliver to this address"]
    for label in address_buttons:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.click(timeout=5000)
                await page.wait_for_timeout(2000)
                break
        except Exception:
            continue
    try:
        cont = page.get_by_text("Continue", exact=False)
        if await cont.count():
            await cont.click(timeout=5000)
            await page.wait_for_timeout(2000)
    except Exception:
        pass


async def _amazon_clear_cart(page: Page) -> None:
    await page.goto("https://www.amazon.in/gp/cart/view.html", wait_until="load")
    await page.wait_for_timeout(1500)
    while True:
        deletes = page.get_by_text("Delete", exact=False)
        count = await deletes.count()
        if count == 0:
            break
        for i in range(count):
            try:
                await deletes.nth(i).click(timeout=3000)
                await page.wait_for_timeout(800)
            except Exception:
                continue
        await page.reload(wait_until="load")
        await page.wait_for_timeout(1500)


async def _amazon_bypass_continue_shopping(page: Page) -> None:
    try:
        btn = page.get_by_role("button", name="Continue shopping")
        if await btn.is_visible():
            await btn.click()
            await page.wait_for_timeout(2000)
    except Exception:
        pass


async def _amazon_select_cod(page: Page) -> None:
    try:
        cod_label = page.get_by_text("Pay on Delivery", exact=False)
        if await cod_label.count():
            handle = await cod_label.element_handle()
            if handle:
                await handle.click(timeout=3000)
                await page.wait_for_timeout(1500)
                return
    except Exception:
        pass


async def _amazon_highlight_confirm(page: Page) -> None:
    possible_labels = ["Place your order", "Proceed to checkout", "Continue", "Proceed to Buy"]
    btn_handle = None
    for label in possible_labels:
        try:
            loc = page.get_by_text(label, exact=False)
            if await loc.count():
                btn_handle = await loc.first.element_handle()
                if btn_handle:
                    break
        except Exception:
            continue
    if not btn_handle:
        return
    await page.evaluate(
        "(el) => { el.style.outline = '4px solid red'; el.style.boxShadow = '0 0 10px 4px red'; "
        "el.scrollIntoView({behavior: 'smooth', block: 'center'}); }",
        btn_handle,
    )


# ---------- FLIPKART ----------

async def _flipkart_dismiss_login_popup(page: Page) -> None:
    """Flipkart often shows a login popup — dismiss it first."""
    try:
        close_btn = page.locator("button._2KpZ6l._2doB4z")  # common Flipkart close icon
        if await close_btn.count():
            await close_btn.first.click(timeout=3000)
            await page.wait_for_timeout(1000)
            return
    except Exception:
        pass
    try:
        # Fallback: look for any ✕ / × close button in a modal
        close_btn = page.locator("._2AkmmA button")
        if await close_btn.count():
            await close_btn.first.click(timeout=3000)
            await page.wait_for_timeout(1000)
    except Exception:
        pass


async def _flipkart_add_to_cart(page: Page) -> None:
    await _flipkart_dismiss_login_popup(page)

    for scroll_attempt in range(3):
        # STRATEGY 1: Dedicated Add To Cart text buttons / standard role buttons
        try:
            # Check by generic button names usually mapped to aria-labels
            btn = page.get_by_role("button", name=re.compile("add to cart", re.IGNORECASE))
            if await btn.count():
                for i in range(await btn.count()):
                    b = btn.nth(i)
                    if await b.is_visible():
                        await b.scroll_into_view_if_needed()
                        await b.click(timeout=3000)
                        await page.wait_for_timeout(2000)
                        return
        except Exception:
            pass
            
        try:
            # Check by specific exact text matching
            btn = page.locator("button, a").filter(has_text=re.compile("^add to cart$", re.IGNORECASE)).first
            if await btn.is_visible(timeout=1000):
                await btn.click(timeout=3000)
                await page.wait_for_timeout(2000)
                return
        except Exception:
            pass

        # STRATEGY 2: Visual alignment (Find the Cart SVG left of the Buy button!)
        try:
            # Find the bottom-most "Buy" button using pure text matching to avoid failing on arbitrary div/span tags
            buy_btn = page.get_by_text(re.compile("buy now|buy with emi", re.IGNORECASE)).last
            if await buy_btn.is_visible(timeout=1000):
                await buy_btn.scroll_into_view_if_needed()
                box = await buy_btn.bounding_box()
                if box:
                    # Search all SVGs and find the one that shares the same horizontal row (Y coordinate)
                    # and sits strictly to the left of the Buy button
                    svgs = page.locator("svg")
                    count = await svgs.count()
                    
                    # We will collect SVG candidates that match our visual rules
                    candidates = []
                    for i in range(count):
                        try:
                            svg = svgs.nth(i)
                            if await svg.is_visible():
                                s_box = await svg.bounding_box()
                                if s_box:
                                    # Compare vertical centers to ensure they are on the same horizontal block
                                    y_deviation = abs((s_box["y"] + s_box["height"]/2) - (box["y"] + box["height"]/2))
                                    dist_left = box["x"] - s_box["x"]
                                    
                                    # Must be in the same row, and sitting to the left!
                                    if y_deviation < 50 and 10 < dist_left < 800:
                                        candidates.append((dist_left, svg))
                        except Exception:
                            continue
                            
                    if candidates:
                        # Sort by distance (ascending). We want the SVG CLOSEST to the "Buy" button!
                        # The previous code sorted DESCENDING which falsely clicked the Flipkart Logo / Menu far left!
                        candidates.sort(key=lambda x: x[0])
                        
                        target_svg = candidates[0][1]
                        
                        # Use JS native click to completely bypass Playwright's restrictive intercept checks
                        await target_svg.evaluate("""el => {
                            let clickable = el.closest('button, a, li, div[role="button"]');
                            if (clickable) {
                                clickable.click();
                            } else {
                                el.click();
                            }
                        }""")
                        
                        await page.wait_for_timeout(2000)
                        return
        except Exception:
            pass

        # Scroll down to ensure sticky lazy-loaded footer appears
        await page.mouse.wheel(0, 800)
        await page.wait_for_timeout(1000)

    # Screenshot for debugging if nothing worked
    await page.screenshot(path=str(SCREENSHOTS_DIR / "flipkart_before_atc.png"), full_page=True)


async def _flipkart_go_to_checkout(page: Page) -> None:
    await _flipkart_dismiss_login_popup(page)

    # 1) Cart page "Place Order" button
    for label in ["Place Order", "PLACE ORDER"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=10000)
                await page.wait_for_timeout(2000)
                return
        except Exception:
            continue

    # 2) If a side sheet appeared with "Go to Cart / View Cart"
    for label in ["Go to Cart", "View Cart", "View Bag"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.click(timeout=5000)
                await page.wait_for_timeout(2000)
                # Now try Place Order again
                try:
                    await page.get_by_text("Place Order", exact=False).first.click(timeout=8000)
                    await page.wait_for_timeout(2000)
                    return
                except Exception:
                    pass
                return
        except Exception:
            continue

    await page.screenshot(path=str(SCREENSHOTS_DIR / "flipkart_before_checkout.png"), full_page=True)


async def _flipkart_select_address_and_delivery(page: Page) -> None:
    await _flipkart_dismiss_login_popup(page)

    # Try address delivery buttons
    for label in ["Deliver here", "DELIVER HERE", "Deliver Here"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=10000)
                await page.wait_for_timeout(2000)
                break
        except Exception:
            continue

    # Continue / next step button
    for label in ["CONTINUE", "Continue", "NEXT"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=5000)
                await page.wait_for_timeout(2000)
                break
        except Exception:
            continue


async def _flipkart_select_cod(page: Page) -> None:
    # 1) Try clicking the COD tab in the modern modal layout (as seen in screenshot)
    try:
        # Look for the COD tab/icon specifically
        # The screenshot shows "COD" with a Rupee symbol icon
        cod_modal_btn = page.locator("div:has-text('Payment Options')").get_by_text("COD", exact=True).first
        if await cod_modal_btn.is_visible(timeout=3000):
            await cod_modal_btn.click()
            await page.wait_for_timeout(1000)
            return
    except Exception:
        pass

    # 2) Standard selectors for COD
    for label in ["Cash on Delivery", "Cash On Delivery", "COD", "Pay on delivery"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=10000)
                await page.wait_for_timeout(1500)
                return
        except Exception:
            continue
    # If COD not found, just continue (online payment may be only option)


async def _flipkart_highlight_confirm(page: Page) -> None:
    possible_labels = ["CONFIRM ORDER", "Confirm Order", "PAY", "Pay Now", "PLACE ORDER", "Place Order"]
    btn_handle = None
    for label in possible_labels:
        try:
            loc = page.get_by_text(label, exact=False)
            if await loc.count():
                btn_handle = await loc.first.element_handle()
                if btn_handle:
                    break
        except Exception:
            continue

    if not btn_handle:
        await page.screenshot(path=str(SCREENSHOTS_DIR / "flipkart_confirm_not_found.png"), full_page=True)
        return

    try:
        await page.evaluate(
            "(el) => { el.style.outline = '4px solid red'; el.style.boxShadow = '0 0 10px 4px red'; "
            "el.scrollIntoView({behavior: 'smooth', block: 'center'}); }",
            btn_handle,
        )
    except Exception:
        pass


# ---------- CROMA ----------

async def _croma_add_to_cart(page: Page) -> None:
    # Scroll to make button visible
    await page.mouse.wheel(0, 300)
    await page.wait_for_timeout(500)

    # 1) CSS selector for Croma's ATC button
    for sel in [
        "button.add-to-cart",
        "button[data-testid='add-to-cart']",
        ".add-to-cart-btn",
    ]:
        try:
            loc = page.locator(sel)
            if await loc.count():
                await loc.first.scroll_into_view_if_needed(timeout=4000)
                await loc.first.click(timeout=8000)
                await page.wait_for_timeout(2000)
                return
        except Exception:
            pass

    # 2) Text fallbacks
    for label in ["Add to Cart", "ADD TO CART", "Add To Cart", "Add to Bag"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=8000)
                await page.wait_for_timeout(2000)
                return
        except Exception:
            continue

    # 3) Role-based fallback
    try:
        await page.get_by_role("button", name="Add to Cart").click(timeout=8000)
        await page.wait_for_timeout(2000)
        return
    except Exception:
        pass

    await page.screenshot(path=str(SCREENSHOTS_DIR / "croma_before_atc.png"), full_page=True)


async def _croma_go_to_checkout(page: Page) -> None:
    # First check for a "Go to Cart" / "View Cart" side panel that may appear
    for label in ["Go to Cart", "View Cart", "VIEW CART"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.click(timeout=5000)
                await page.wait_for_timeout(2000)
                break
        except Exception:
            continue

    # Now click Proceed to Checkout
    for label in ["Proceed to Checkout", "PROCEED TO CHECKOUT", "Checkout", "Place Order"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=10000)
                await page.wait_for_timeout(2000)
                return
        except Exception:
            continue

    await page.screenshot(path=str(SCREENSHOTS_DIR / "croma_before_checkout.png"), full_page=True)


async def _croma_select_address_and_delivery(page: Page) -> None:
    for label in ["Deliver Here", "DELIVER HERE", "Deliver here", "Use this address"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=12000)
                await page.wait_for_timeout(2000)
                break
        except Exception:
            continue

    for label in ["Continue", "CONTINUE", "Proceed"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=5000)
                await page.wait_for_timeout(2000)
                break
        except Exception:
            continue


async def _croma_select_cod(page: Page) -> None:
    for label in ["Cash on Delivery", "Cash On Delivery", "Pay on Delivery", "COD"]:
        try:
            btn = page.get_by_text(label, exact=False)
            if await btn.count():
                await btn.first.scroll_into_view_if_needed(timeout=4000)
                await btn.first.click(timeout=12000)
                await page.wait_for_timeout(1500)
                return
        except Exception:
            continue
    # COD might not be available on Croma for all products — silently continue


async def _croma_highlight_confirm(page: Page) -> None:
    possible_labels = ["Place Order", "PLACE ORDER", "Confirm Order", "Proceed to Pay", "Pay Now"]
    btn_handle = None
    for label in possible_labels:
        try:
            loc = page.get_by_text(label, exact=False)
            if await loc.count():
                btn_handle = await loc.first.element_handle()
                if btn_handle:
                    break
        except Exception:
            continue

    if not btn_handle:
        await page.screenshot(path=str(SCREENSHOTS_DIR / "croma_confirm_not_found.png"), full_page=True)
        return

    try:
        await page.evaluate(
            "(el) => { el.style.outline = '4px solid red'; el.style.boxShadow = '0 0 10px 4px red'; "
            "el.scrollIntoView({behavior: 'smooth', block: 'center'}); }",
            btn_handle,
        )
    except Exception:
        pass



# ---------- MAIN ENTRY ----------

async def run_checkout_demo(*, vendor: VendorType, product_url: str) -> str:
    """
    Opens a real browser (visible), adds the product to cart, walks through
    checkout until the final confirm button (highlights it in red but does NOT click).
    Returns the screenshot path.
    """
    screenshot_path = SCREENSHOTS_DIR / f"checkout_demo_{vendor}.png"
    USER_DATA_DIR = BASE_DIR / "browser_data"
    USER_DATA_DIR.mkdir(exist_ok=True)

    async with async_playwright() as p:
        try:
            context = await p.chromium.launch_persistent_context(
                user_data_dir=str(USER_DATA_DIR),
                headless=False,
                viewport={"width": 1280, "height": 720},
                slow_mo=50,
                record_video_dir=str(SCREENSHOTS_DIR),
                args=["--disable-blink-features=AutomationControlled"],
                ignore_default_args=["--enable-automation"]
            )
        except Exception as exc:
            raise RuntimeError(
                f"Could not launch persistent Chromium browser. "
                f"Did you run 'playwright install chromium'? Details: {exc}"
            ) from exc
            
        await _load_cookies_if_exist(context, vendor)
        page = context.pages[0] if context.pages else await context.new_page()
        await _navigate_to_product(page, product_url)

        if await _is_out_of_stock(page):
            await context.close()
            raise RuntimeError(f"Product is out of stock on {vendor}")

        if vendor == "amazon":
            await _amazon_bypass_continue_shopping(page)
            await _amazon_clear_cart(page)
            await _navigate_to_product(page, product_url)
            await _amazon_add_to_cart(page)

        elif vendor == "flipkart":
            await _flipkart_add_to_cart(page)

        elif vendor == "croma":
            await _croma_add_to_cart(page)

        # Wait a bit so the user can see the cart page (if it navigated)
        await page.wait_for_timeout(3000)
        await page.screenshot(path=str(screenshot_path), full_page=True)
        await page.wait_for_timeout(5000)  # let user see it
        await context.close()

    return str(screenshot_path)
