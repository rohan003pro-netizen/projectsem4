import asyncio
import os
import sys

# Ensure event loop policy for Windows
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from workers.automation import run_checkout_demo

async def main():
    try:
        path = await run_checkout_demo(vendor="amazon", product_url="https://amazon.in/")
        print("SUCCESS:", path)
    except Exception as e:
        import traceback
        print("EXCEPTION TYPE:", type(e))
        print("EXCEPTION TRACEBACK:")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
