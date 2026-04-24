"""Initialize PostgreSQL tables. Run once: python scripts/init_db.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import init_db

if __name__ == "__main__":
    init_db()
    print("Database tables created.")
