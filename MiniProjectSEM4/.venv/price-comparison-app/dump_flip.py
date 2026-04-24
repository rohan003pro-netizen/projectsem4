import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page(viewport={"width": 1280, "height": 720})
        await page.goto("https://www.flipkart.com/motorola-edge-50-pro-5g-68w-charger-luxe-lavender-256-gb/p/itm535f29986b680")
        await page.wait_for_timeout(5000)
        btns = await page.evaluate('''() => {
            return Array.from(document.querySelectorAll("button, li, a, div")).filter(b => 
                (b.innerText && b.innerText.includes("ADD TO")) || 
                (b.innerText && b.innerText.includes("Add to")) ||
                (b.innerText && b.innerText.includes("Buy")) ||
                (b.innerText && b.innerText.includes("BUY")) ||
                b.outerHTML.includes("cart")
            ).map(b => ({
                tag: b.tagName,
                text: b.innerText, 
                html: b.outerHTML.substring(0, 500)
            }));
        }''')
        p = Path("flip_dump.json")
        p.write_text(json.dumps(btns, indent=2), encoding="utf-8")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run())
