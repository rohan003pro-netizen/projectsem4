"""On-demand refresh - enqueue high-priority task, return immediately. Frontend polls."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.models import MasterProduct
from api.db import get_db

router = APIRouter(prefix="/api", tags=["refresh"])

# Import Celery task (lazy to avoid circular import at app startup)
def _get_refresh_task():
    from workers.tasks import refresh_product_task
    return refresh_product_task


@router.post("/refresh/{master_product_id}")
def request_refresh(master_product_id: int, db: Session = Depends(get_db)):
    """
    Enqueue high-priority refresh. Returns immediately with status.
    Frontend polls GET /api/refresh/status/{id} for result.
    """
    # Verify product exists
    product = db.query(MasterProduct).filter(MasterProduct.id == master_product_id).first()
    if not product:
        return {"status": "not_found", "message": "Product not found"}

    task = _get_refresh_task()
    result = task.delay(master_product_id)

    return {"status": "fetching", "task_id": result.id, "message": "Refresh enqueued"}


@router.get("/refresh/status/{task_id}")
def refresh_status(task_id: str):
    """Poll for refresh completion."""
    from celery.result import AsyncResult
    from workers.celery_app import celery_app

    ar = AsyncResult(task_id, app=celery_app)
    if ar.ready():
        if ar.successful():
            return {"status": "complete", "result": ar.result}
        return {"status": "failed", "error": str(ar.result)}
    return {"status": "fetching"}
