import asyncio
import re
from playwright.async_api import async_playwright

async def run_test():
    print("Launching playwright...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        print("Navigating to Flipkart product page...")
        await page.goto("https://www.flipkart.com/lava-blaze-duo-celestial-blue-128-gb/p/itmd4e477e38202b")
        await page.wait_for_timeout(4000)
        
        print("\n--- CHECKING STRATEGY 1 (Role=button) ---")
        try:
            btn = page.get_by_role("button", name=re.compile("add to cart", re.IGNORECASE))
            count = await btn.count()
            print(f"Role 'button' matched {count} elements")
            for i in range(count):
                b = btn.nth(i)
                text = await b.inner_text()
                vis = await b.is_visible()
                print(f"[{i}] Visible: {vis} | Text: {text!r}")
        except Exception as e:
            print(f"Strategy 1 Error: {e}")

        print("\n--- CHECKING STRATEGY 1b (has_text) ---")
        try:
            btn = page.locator("button, a").filter(has_text=re.compile("^add to cart$", re.IGNORECASE))
            count = await btn.count()
            print(f"Text '^add to cart$' matched {count} elements")
            for i in range(count):
                b = btn.nth(i)
                text = await b.inner_text()
                vis = await b.is_visible()
                print(f"[{i}] Visible: {vis} | Text: {text!r}")
        except Exception as e:
            print(f"Strategy 1b Error: {e}")

        print("\n--- CHECKING STRATEGY 2 (Buy button anchor) ---")
        try:
            buy_btn = page.locator("button, a, div[role='button'], li, div").filter(has_text=re.compile("buy now|buy with emi", re.IGNORECASE)).last
            if await buy_btn.is_visible(timeout=2000):
                box = await buy_btn.bounding_box()
                html = await buy_btn.evaluate("el => el.outerHTML")
                print(f"FOUND BUY BUTTON! Box: {box} | HTML snippet: {html[:100]}")
                
                svgs = page.locator("button svg, div svg, li svg, a svg")
                count = await svgs.count()
                print(f"Found {count} svgs inside buttons/divs/lis.")
                
                for i in range(count):
                    svg = svgs.nth(i)
                    s_box = None
                    try:
                        s_box = await svg.bounding_box()
                    except: pass
                    
                    if s_box:
                        y_dev = abs(s_box["y"] - box["y"])
                        dist = box["x"] - s_box["x"]
                        if y_dev < 150: # relaxed
                            print(f"SVG {i} -> y_dev: {y_dev:.1f}, dist_left: {dist:.1f}")
            else:
                print("Buy button NOT VISIBLE.")
        except Exception as e:
            print(f"Strategy 2 Error: {e}")
            
        await page.screenshot(path="flipkart_debug_headless.png", full_page=True)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_test())
