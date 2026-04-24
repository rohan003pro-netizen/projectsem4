"""Cart endpoint — triggers Playwright automation to add a product to cart."""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api", tags=["cart"])

PLATFORM_TO_VENDOR = {
    "Amazon": "amazon",
    "Flipkart": "flipkart",
    "Croma": "croma",
}


class AddToCartRequest(BaseModel):
    platform: str
    product_url: str
    product_name: str = ""


class AddToCartResponse(BaseModel):
    success: bool
    message: str
    vendor: Optional[str] = None
    screenshot_path: Optional[str] = None


@router.post("/cart/add", response_model=AddToCartResponse)
async def add_to_cart(req: AddToCartRequest):
    """
    Triggers a visible Playwright browser session that:
      1. Navigates to the product URL on the given platform
      2. Adds the item to cart
      3. Walks through checkout (address → COD selection)
      4. Highlights the final "Place Order / Confirm" button in red
         but does NOT click it — user confirms manually.
    """
    vendor = PLATFORM_TO_VENDOR.get(req.platform)
    if not vendor:
        return AddToCartResponse(
            success=False,
            message=f"Platform '{req.platform}' is not supported for Add to Cart. "
                    f"Supported: Amazon, Flipkart, Croma.",
        )

    try:
        from workers.automation import run_checkout_demo

        screenshot_path = await run_checkout_demo(
            vendor=vendor,
            product_url=req.product_url,
        )
        return AddToCartResponse(
            success=True,
            message=(
                f"✅ Product added to cart on {req.platform}! "
                "The browser window opened, added the item, and showed you the result."
            ),
            vendor=vendor,
            screenshot_path=screenshot_path,
        )
    except Exception as e:
        import traceback
        import logging
        logging.error(f"ATC Automation failed: {traceback.format_exc()}")
        
        err_msg = str(e)
        if "TargetClosedError" in err_msg or "has been closed" in err_msg:
            err_msg = "The browser window was closed manually before checkout completed."
            
        return AddToCartResponse(
            success=False,
            message=f"Automation error: {err_msg}",
        )
