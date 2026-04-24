"""
Price Comparison - Client-Facing API (FastAPI)

This app does ZERO scraping. It only queries PostgreSQL and returns results in milliseconds.
Scraping runs in background workers (Celery + Redis).
"""
import sys
import asyncio

# Must be set before uvicorn / anyio creates a loop — required for Playwright on Windows
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from api.search import router as search_router
from api.refresh import router as refresh_router
from api.cart import router as cart_router

app = FastAPI(title="Price Comparison - Electronics")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(search_router)
app.include_router(refresh_router)
app.include_router(cart_router)


@app.get("/")
async def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/api/scrub")
async def scrub_db():
    from database.connection import SessionLocal
    from database.models import MasterProduct
    db = SessionLocal()
    count = 0
    try:
        products = db.query(MasterProduct).all()
        for p in products:
            if not p.canonical_name or len(p.canonical_name.strip()) < 8:
                db.delete(p)
                count += 1
            else:
                import re
                if re.match(r"(?i)^(add|apple|add to compare|to compare|currently|unavailable|\d+\.)$", p.canonical_name.strip()):
                    db.delete(p)
                    count += 1
        db.commit()
    finally:
        db.close()
    return {"deleted": count}
