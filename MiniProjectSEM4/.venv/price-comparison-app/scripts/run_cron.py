"""Trigger full refresh (cron job). Run every few hours: python scripts/run_cron.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from workers.tasks import full_refresh_task

if __name__ == "__main__":
    result = full_refresh_task.delay()
    print(f"Full refresh enqueued. Task ID: {result.id}")
