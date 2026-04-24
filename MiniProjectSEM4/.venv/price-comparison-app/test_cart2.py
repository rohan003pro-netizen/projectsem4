import asyncio
import re
from playwright.async_api import async_playwright

async def run_test():
    async with async_playwright() as p:
        # Launching with user data dir to emulate user if possible, but headless=False
        # Since I can't see the UI, I'll log all matches and their HTML
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        print("Navigating...")
        await page.goto("https://www.flipkart.com/lava-blaze-duo-celestial-blue-128-gb/p/itmd4e477e38202b")
        await page.wait_for_timeout(5000)
        
        print("\n--- STRATEGY 1 CHECK ---")
        btn = page.get_by_role("button", name=re.compile("(?i)add to cart"))
        count = await btn.count()
        print(f"Role 'button' + name 'add to cart' matched {count} elements")
        for i in range(count):
            try:
                b = btn.nth(i)
                text = await b.inner_text()
                html = await b.evaluate("el => el.outerHTML")
                vis = await b.is_visible()
                print(f"Match {i} | Visible: {vis} | Text: {repr(text)} | HTML: {html[:150]}...")
            except Exception as e:
                print(f"Match {i} error: {e}")
                
        print("\n--- STRATEGY 1b CHECK ---")
        btn2 = page.locator("button, a").filter(has_text=re.compile("(?i)^add to cart$"))
        count2 = await btn2.count()
        print(f"Text-based '^add to cart$' matched {count2} elements")
        for i in range(count2):
            try:
                b = btn2.nth(i)
                vis = await b.is_visible()
                html = await b.evaluate("el => el.outerHTML")
                print(f"Match {i} | Visible: {vis} | HTML: {html[:150]}...")
            except Exception:
                pass
                
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_test())
