import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        # Load a typical flipkart product
        await page.goto("https://www.flipkart.com/motorola-g34-5g-ocean-green-128-gb/p/itm6b1a33b9d9191", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        
        # Scroll to ensure sticky footer is loaded
        await page.mouse.wheel(0, 1000)
        await page.wait_for_timeout(2000)
        
        # Evaluate to find 'buy now' and dump its parent's HTML
        html = await page.evaluate('''() => {
            const els = Array.from(document.querySelectorAll('button, a, div'));
            const buyNow = els.find(b => b.innerText && b.innerText.toLowerCase().includes('buy now'));
            if (!buyNow) return "BUY NOW NOT FOUND";
            let c = buyNow;
            for(let i=0; i<3; i++) {
                if (c.parentElement && c.parentElement.querySelectorAll('button, a, svg').length > 2) {
                    return c.parentElement.outerHTML;
                }
                c = c.parentElement;
            }
            return buyNow.parentElement.outerHTML;
        }''')
        
        with open("flipkart_dump.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("Dump complete")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
