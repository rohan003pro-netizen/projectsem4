import asyncio
import re
from playwright.async_api import async_playwright

async def run_test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        print("Navigating...")
        await page.goto("https://www.flipkart.com/lava-blaze-duo-celestial-blue-128-gb/p/itmd4e477e38202b")
        await page.wait_for_timeout(5000)
        
        print("Testing re.IGNORECASE...")
        buy_btn = page.locator("button, a, li").filter(has_text=re.compile("buy now|buy with emi", re.IGNORECASE)).last
        try:
            if await buy_btn.is_visible(timeout=5000):
                print("FOUND BUY BUTTON!", await buy_btn.inner_text())
            else:
                print("Not found.")
        except Exception as e:
            print("Error:", e)
                
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_test())
