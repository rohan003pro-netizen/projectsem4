import asyncio
from playwright.async_api import async_playwright

async def run_test():
    async with async_playwright() as p:
        # Launch with a desktop viewport size explicitly
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={'width': 1280, 'height': 800})
        page = await context.new_page()
        print("Navigating to Lava product page...")
        await page.goto("https://www.flipkart.com/lava-blaze-duo-celestial-blue-128-gb/p/itmd4e477e38202b")
        await page.wait_for_timeout(5000)
        
        # Save HTML
        html = await page.content()
        with open("lava.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("Saved lava.html")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_test())
