import asyncio
import sys
from pathlib import Path

# Ensure correct event loop policy for Windows
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from playwright.async_api import async_playwright

BASE_DIR = Path(__file__).parent.parent
USER_DATA_DIR = BASE_DIR / "browser_data"

async def main():
    USER_DATA_DIR.mkdir(exist_ok=True)
    print(f"Opening persistent browser profile at: {USER_DATA_DIR}")
    print("Launching Chromium...\n")
    
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(USER_DATA_DIR),
            headless=False,
            viewport={"width": 1280, "height": 720},
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--enable-automation"]
        )
        
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.amazon.in", wait_until="domcontentloaded")
        
        page2 = await context.new_page()
        await page2.goto("https://www.flipkart.com", wait_until="domcontentloaded")
        
        page3 = await context.new_page()
        await page3.goto("https://www.croma.com", wait_until="domcontentloaded")
        
        print("*" * 65)
        print("  THE SECURE LOGIN BROWSER IS OPEN! ")
        print("*" * 65)
        print("Please switch to the Chromium browser window that just opened.")
        print("Log in to your actual Amazon, Flipkart, and Croma accounts.")
        print("When you are completely finished, click the X to naturally close the entire browser.")
        print("Waiting for browser to be closed...")
        
        # Wait infinitely for the context/browser to be manually closed
        try:
            await context.wait_for_event("close", timeout=0)
        except Exception:
            pass
            
        print("\nSession securely saved! The extension will now automatically use your real accounts for all 'Add to Cart' actions.")

if __name__ == "__main__":
    asyncio.run(main())
