"""
src/db/store.py
----------------
SQLite ORM helpers for Raithu Mitra.
Provides save_record() and get_all_records() consumed by backend.db,
plus a SHA-256 dedup cache for bill images.
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, List

from .schema import DDL

logger = logging.getLogger(__name__)

_DEFAULT_DB_PATH = Path(__file__).parent.parent.parent / "data" / "raithu_mitra.db"


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------

def _get_db_path() -> Path:
    db_path = _DEFAULT_DB_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path


@contextmanager
def _connect() -> Generator[sqlite3.Connection, None, None]:
    conn = sqlite3.connect(str(_get_db_path()))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ensure_schema() -> None:
    """Create all tables if they don't exist (idempotent)."""
    with _connect() as conn:
        conn.executescript(DDL)
    logger.info("[DB] Schema initialised at %s", _get_db_path())


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def save_record(record: dict, source_file_path: str | None = None) -> int:
    """
    Persist a structured farm record.
    Returns the new row id.

    Parameters
    ----------
    record : dict
        Validated FarmRecord dict (keys: record_type, crop, item, amount,
        quantity, unit, date, notes).
    source_file_path : str | None
        If provided, computes SHA-256 hash of the file for bill deduplication.
        Raises DuplicateBillError if the bill was already saved.
    """
    ensure_schema()

    bill_hash: str | None = None
    if source_file_path:
        bill_hash = _sha256(source_file_path)
        if _bill_exists(bill_hash):
            raise DuplicateBillError(f"Bill already saved (hash {bill_hash[:8]}…)")

    record_type = record.get("record_type", "expense")

    with _connect() as conn:
        # Insert into activities
        cur = conn.execute(
            """
            INSERT INTO activities (record_type, item, quantity, unit, activity_date, notes)
            VALUES (:record_type, :item, :quantity, :unit, :date, :notes)
            """,
            {
                "record_type": record_type,
                "item": record.get("item"),
                "quantity": record.get("quantity"),
                "unit": record.get("unit"),
                "date": record.get("date"),
                "notes": record.get("notes"),
            },
        )
        activity_id = cur.lastrowid

        if record_type == "expense":
            conn.execute(
                """
                INSERT INTO expenses (activity_id, crop, item, amount, expense_date, bill_hash)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    activity_id,
                    record.get("crop"),
                    record.get("item"),
                    float(record.get("amount", 0)),
                    record.get("date"),
                    bill_hash,
                ),
            )
            return activity_id

        if record_type == "yield":
            conn.execute(
                """
                INSERT INTO yields (activity_id, crop, quantity_kg, price_per_kg, total_income, yield_date)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    activity_id,
                    record.get("crop"),
                    record.get("quantity"),
                    record.get("price_per_kg"),
                    float(record.get("amount", 0)),
                    record.get("date"),
                ),
            )
            return activity_id

        # sowing / irrigation / other — activity row is enough
        return activity_id


def get_all_records() -> List[dict]:
    """
    Return all records as a flat list of dicts — the shape expected by the
    frontend's `src/pipeline.py`.
    """
    ensure_schema()

    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT
                a.id,
                a.record_type,
                a.item,
                a.quantity,
                a.unit,
                a.activity_date  AS date,
                a.notes,
                COALESCE(e.crop, y.crop)   AS crop,
                COALESCE(e.amount, y.total_income, 0) AS amount
            FROM activities a
            LEFT JOIN expenses e ON e.activity_id = a.id
            LEFT JOIN yields   y ON y.activity_id = a.id
            ORDER BY a.activity_date DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sha256(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _bill_exists(bill_hash: str) -> bool:
    with _connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM expenses WHERE bill_hash = ? LIMIT 1", (bill_hash,)
        ).fetchone()
    return row is not None


class DuplicateBillError(Exception):
    """Raised when a bill image has already been processed and saved."""
