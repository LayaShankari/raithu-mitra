"""
setup_db.py
-----------
One-time database setup script.
Creates the SQLite file and all tables if they don't already exist.

Usage:
    python setup_db.py
    python setup_db.py --db-path /custom/path/raithu.db
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger(__name__)


def main(db_path: str | None = None) -> None:
    # Allow overriding the DB path before importing store
    if db_path:
        from src.db import store as _store
        _store._DEFAULT_DB_PATH = Path(db_path)

    from src.db.store import ensure_schema

    logger.info("Initialising Raithu Mitra database …")
    ensure_schema()
    logger.info("Done. Database is ready.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Set up Raithu Mitra SQLite database.")
    parser.add_argument("--db-path", default=None, help="Custom path for the SQLite file.")
    args = parser.parse_args()
    main(db_path=args.db_path)
