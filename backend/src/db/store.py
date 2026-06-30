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
        conn.executescript(_ddl_without_migrated_indexes())
        _migrate_schema(conn)
    logger.info("[DB] Schema initialised at %s", _get_db_path())


def _ddl_without_migrated_indexes() -> str:
    """Avoid creating indexes on columns that older DBs may not have yet."""
    return DDL.replace(
        "CREATE INDEX IF NOT EXISTS idx_activities_user_id ON activities(user_id);",
        "",
    )


def _migrate_schema(conn: sqlite3.Connection) -> None:
    farmer_columns = {row["name"] for row in conn.execute("PRAGMA table_info(farmers)").fetchall()}
    if "email" not in farmer_columns:
        conn.execute("ALTER TABLE farmers ADD COLUMN email TEXT")

    activity_columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(activities)").fetchall()
    }
    if "user_id" not in activity_columns:
        conn.execute("ALTER TABLE activities ADD COLUMN user_id TEXT")

    conn.execute("DROP INDEX IF EXISTS idx_expenses_bill_hash")
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_expenses_bill_hash ON expenses(bill_hash)
        WHERE bill_hash IS NOT NULL
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_activities_user_id ON activities(user_id)")
    conn.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_farmers_phone_unique
        ON farmers(phone)
        WHERE phone IS NOT NULL AND phone != ''
        """
    )
    conn.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_farmers_email_unique
        ON farmers(email)
        WHERE email IS NOT NULL AND email != ''
        """
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def save_farmer(name: str, phone: str | None = None, email: str | None = None) -> int:
    """Create or update a farmer profile from the registration form."""
    ensure_schema()
    name = name.strip()
    phone = (phone or "").strip() or None
    email = (email or "").strip() or None

    if not name:
        raise ValueError("Farmer name is required.")

    with _connect() as conn:
        row = None
        if phone:
            row = conn.execute(
                "SELECT id FROM farmers WHERE phone = ? LIMIT 1", (phone,)
            ).fetchone()
        if row is None and email:
            row = conn.execute(
                "SELECT id FROM farmers WHERE email = ? LIMIT 1", (email,)
            ).fetchone()

        if row is not None:
            farmer_id = int(row["id"])
            conn.execute(
                """
                UPDATE farmers
                SET name = ?, phone = COALESCE(?, phone), email = COALESCE(?, email)
                WHERE id = ?
                """,
                (name, phone, email, farmer_id),
            )
            return farmer_id

        cur = conn.execute(
            """
            INSERT INTO farmers (name, phone, email)
            VALUES (?, ?, ?)
            """,
            (name, phone, email),
        )
        return _last_insert_id(cur)


def save_record(
    record: dict,
    source_file_path: str | None = None,
    user_id: str | None = None,
) -> int:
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
        Raises DuplicateBillError if the bill was already saved by this user.
    """
    ensure_schema()
    record = _normalize_record(record)

    bill_hash: str | None = None
    if source_file_path:
        bill_hash = _sha256(source_file_path)
        if _bill_exists(bill_hash, user_id=user_id):
            raise DuplicateBillError(f"Bill already saved (hash {bill_hash[:8]}…)")

    record_type = record.get("record_type", "expense")

    with _connect() as conn:
        # Insert into activities
        cur = conn.execute(
            """
            INSERT INTO activities (user_id, record_type, item, quantity, unit, activity_date, notes)
            VALUES (:user_id, :record_type, :item, :quantity, :unit, :date, :notes)
            """,
            {
                "user_id": user_id,
                "record_type": record_type,
                "item": record.get("item"),
                "quantity": record.get("quantity"),
                "unit": record.get("unit"),
                "date": record.get("date"),
                "notes": record.get("notes"),
            },
        )
        activity_id = _last_insert_id(cur)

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


def get_all_records(user_id: str | None = None) -> List[dict]:
    """
    Return all records as a flat list of dicts — the shape expected by the
    frontend's `src/pipeline.py`.
    """
    ensure_schema()

    with _connect() as conn:
        query = """
            SELECT
                a.id,
                a.user_id,
                a.record_type,
                a.item,
                a.quantity,
                a.unit,
                a.activity_date  AS date,
                a.notes,
                COALESCE(e.crop, y.crop)   AS crop,
                COALESCE(e.amount, y.total_income, 0) AS amount,
                y.total_income AS income
            FROM activities a
            LEFT JOIN expenses e ON e.activity_id = a.id
            LEFT JOIN yields   y ON y.activity_id = a.id
        """
        params: tuple[str, ...] = ()
        if user_id is not None:
            query += " WHERE a.user_id = ?"
            params = (user_id,)
        query += """
            ORDER BY a.activity_date DESC
            """
        rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


def get_cached_ocr(file_hash: str) -> str | None:
    """Return cached OCR text for a SHA-256 file hash, if present."""
    ensure_schema()
    with _connect() as conn:
        row = conn.execute(
            "SELECT text FROM ocr_cache WHERE file_hash = ? LIMIT 1", (file_hash,)
        ).fetchone()
    return str(row["text"]) if row else None


def save_cached_ocr(file_hash: str, text: str, confidence: float | None = None) -> None:
    """Cache OCR output by file hash to avoid reprocessing the same bill."""
    ensure_schema()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO ocr_cache (file_hash, text, confidence)
            VALUES (?, ?, ?)
            ON CONFLICT(file_hash) DO UPDATE SET
                text = excluded.text,
                confidence = excluded.confidence
            """,
            (file_hash, text, confidence),
        )


def add_processing_job(
    file_path: str,
    media_type: str,
    lang: str = "te",
    last_error: str | None = None,
) -> int:
    """Queue a failed image/audio/PDF for retry on a later app launch."""
    ensure_schema()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO processing_queue (file_path, media_type, lang, last_error)
            VALUES (?, ?, ?, ?)
            """,
            (file_path, media_type, lang, last_error),
        )
        return _last_insert_id(cur)


def mark_processing_job(job_id: int, status: str, last_error: str | None = None) -> None:
    """Update retry queue status."""
    ensure_schema()
    with _connect() as conn:
        conn.execute(
            """
            UPDATE processing_queue
            SET status = ?, last_error = ?, attempts = attempts + 1,
                updated_at = DATETIME('now')
            WHERE id = ?
            """,
            (status, last_error, job_id),
        )


def save_manual_review(
    *,
    reason: str,
    source_type: str = "text",
    source_path: str | None = None,
    raw_text: str | None = None,
    model_output: str | None = None,
) -> int:
    """Persist failed extraction details for later human correction."""
    ensure_schema()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO manual_review
                (source_type, source_path, raw_text, model_output, reason)
            VALUES (?, ?, ?, ?, ?)
            """,
            (source_type, source_path, raw_text, model_output, reason),
        )
        return _last_insert_id(cur)


def save_alert(name: str, message: str, severity: str = "info", **metadata) -> int:
    """Persist an offline rule alert for dashboard display."""
    ensure_schema()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO alerts (name, field, crop, message, severity)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                name,
                metadata.get("field"),
                metadata.get("crop"),
                message,
                severity,
            ),
        )
        return _last_insert_id(cur)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _sha256(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _last_insert_id(cursor: sqlite3.Cursor) -> int:
    if cursor.lastrowid is None:
        raise RuntimeError("SQLite insert did not return a row id.")
    return cursor.lastrowid


def sha256_file(file_path: str) -> str:
    """Public helper for cache/dedup callers."""
    return _sha256(file_path)


def _normalize_record(record: dict) -> dict:
    normalized = dict(record)

    if normalized.get("amount") in (None, ""):
        for alias in ("expense", "income", "total_income"):
            if normalized.get(alias) not in (None, ""):
                normalized["amount"] = normalized.get(alias)
                break

    record_type = str(normalized.get("record_type") or "").strip().lower()
    activity = str(normalized.get("activity") or "").strip().lower()
    expense_activities = {"fertilizer", "pesticide", "seed", "spray", "expense"}
    yield_activities = {"harvest", "yield", "sale"}

    if not record_type:
        if activity in expense_activities or normalized.get("expense") not in (None, ""):
            record_type = "expense"
        elif activity in yield_activities or normalized.get("income") not in (None, ""):
            record_type = "yield"
    if record_type in {"fertilizer", "pesticide", "seed", "spray"}:
        record_type = "expense"
    if record_type in {"harvest", "sale"}:
        record_type = "yield"
    normalized["record_type"] = record_type or "expense"

    if not normalized.get("item"):
        normalized["item"] = (
            normalized.get("fertilizer") or normalized.get("pesticide") or normalized.get("seed")
        )

    return normalized


def _bill_exists(bill_hash: str, user_id: str | None = None) -> bool:
    with _connect() as conn:
        if user_id is None:
            row = conn.execute(
                "SELECT 1 FROM expenses WHERE bill_hash = ? LIMIT 1", (bill_hash,)
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT 1
                FROM expenses e
                JOIN activities a ON a.id = e.activity_id
                WHERE e.bill_hash = ? AND a.user_id = ?
                LIMIT 1
                """,
                (bill_hash, user_id),
            ).fetchone()
    return row is not None


class DuplicateBillError(Exception):
    """Raised when a bill image has already been processed and saved."""
