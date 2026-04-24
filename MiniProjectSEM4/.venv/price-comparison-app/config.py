"""Configuration - use environment variables or .env file."""
import os
from pathlib import Path


def _get(key: str, default: str) -> str:
    return os.getenv(key, default)


def _get_list(key: str, default: list[str]) -> list[str]:
    val = os.getenv(key)
    if val:
        return [x.strip() for x in val.split(",") if x.strip()]
    return default


class Settings:
    # PostgreSQL
    DATABASE_URL: str = _get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/price_compare")

    # Redis (Celery broker + result backend)
    REDIS_URL: str = _get("REDIS_URL", "redis://localhost:6379/0")
    CELERY_BROKER_URL: str = _get("CELERY_BROKER_URL", "redis://localhost:6379/1")
    CELERY_RESULT_BACKEND: str = _get("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")

    # Staging area for raw scrape output (before pipeline)
    STAGING_DIR: str = _get("STAGING_DIR", str(Path(__file__).resolve().parent / "staging"))
    DEDUPE_MODEL_PATH: str = _get("DEDUPE_MODEL_PATH", str(Path(__file__).resolve().parent / "models" / "dedupe_model"))

    # Proxies - set PROXY_URL for rotating residential proxy (e.g. http://user:pass@proxy:port)
    PROXY_URL: str | None = _get("PROXY_URL", None) or None
    USE_PROXY: bool = _get("USE_PROXY", "false").lower() in ("1", "true", "yes")

    # Top N products to scrape (cron job uses these queries)
    TOP_SEARCH_QUERIES: list[str] = _get_list(
        "TOP_SEARCH_QUERIES",
        [
            "iPhone 15", "iPhone 16", "Samsung Galaxy S24",
            "MacBook Air", "Sony headphones", "AirPods",
            "Samsung TV", "iPad", "OnePlus", "JBL speaker",
        ],
    )


settings = Settings()
