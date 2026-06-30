"""
tests/test_db.py
-----------------
Unit tests for SQLite store: schema creation, save/get, and SHA-256 dedup.
Uses a temporary in-memory-style DB path so tests never touch production data.
"""

from __future__ import annotations

import hashlib
import pytest
from pathlib import Path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Redirect all DB operations to a temp directory for each test."""
    import src.db.store as store
    monkeypatch.setattr(store, "_DEFAULT_DB_PATH", tmp_path / "test.db")
    yield


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

class TestSchema:
    def test_ensure_schema_creates_db_file(self, tmp_path):
        import src.db.store as store
        store.ensure_schema()
        assert store._DEFAULT_DB_PATH.exists()

    def test_ensure_schema_is_idempotent(self):
        from src.db.store import ensure_schema
        ensure_schema()
        ensure_schema()  # Second call must not raise


# ---------------------------------------------------------------------------
# save_record
# ---------------------------------------------------------------------------

EXPENSE_RECORD = {
    "record_type": "expense",
    "crop": "rice",
    "item": "Urea fertilizer",
    "amount": 1500.0,
    "quantity": 50,
    "unit": "kg",
    "date": "2024-06-01",
    "notes": None,
}

YIELD_RECORD = {
    "record_type": "yield",
    "crop": "cotton",
    "item": None,
    "amount": 48000.0,
    "quantity": 800,
    "unit": "kg",
    "date": "2024-11-15",
    "notes": "Good season",
}

SOWING_RECORD = {
    "record_type": "sowing",
    "crop": "groundnut",
    "item": "Sowing completed",
    "amount": 0,
    "quantity": None,
    "unit": None,
    "date": "2024-07-01",
    "notes": None,
}


class TestSaveRecord:
    def test_save_expense_returns_id(self):
        from src.db.store import save_record
        row_id = save_record(EXPENSE_RECORD)
        assert isinstance(row_id, int)
        assert row_id > 0

    def test_save_yield_returns_id(self):
        from src.db.store import save_record
        row_id = save_record(YIELD_RECORD)
        assert row_id > 0

    def test_save_sowing_returns_id(self):
        from src.db.store import save_record
        row_id = save_record(SOWING_RECORD)
        assert row_id > 0

    def test_multiple_records_get_unique_ids(self):
        from src.db.store import save_record
        id1 = save_record(EXPENSE_RECORD)
        id2 = save_record({**EXPENSE_RECORD, "amount": 2000})
        assert id1 != id2

    def test_save_extracted_bill_aliases_as_expense(self):
        from src.db.store import save_record, get_all_records

        save_record(
            {
                "activity": "Fertilizer",
                "crop": "Cotton",
                "fertilizer": "Urea",
                "expense": 700,
                "date": "2026-06-25",
            }
        )

        rec = get_all_records()[0]
        assert rec["record_type"] == "expense"
        assert rec["item"] == "Urea"
        assert rec["amount"] == 700


class TestSaveFarmer:
    def test_save_farmer_stores_name_phone_and_email(self):
        from src.db.store import save_farmer, _connect

        farmer_id = save_farmer("Laya", "9876543210", "laya@example.com")

        with _connect() as conn:
            row = conn.execute(
                "SELECT name, phone, email FROM farmers WHERE id = ?",
                (farmer_id,),
            ).fetchone()

        assert dict(row) == {
            "name": "Laya",
            "phone": "9876543210",
            "email": "laya@example.com",
        }

    def test_save_farmer_updates_existing_phone(self):
        from src.db.store import save_farmer, _connect

        farmer_id = save_farmer("Old Name", "9876543210", "old@example.com")
        same_farmer_id = save_farmer("New Name", "9876543210", "new@example.com")

        with _connect() as conn:
            row = conn.execute(
                "SELECT name, phone, email FROM farmers WHERE id = ?",
                (farmer_id,),
            ).fetchone()

        assert same_farmer_id == farmer_id
        assert dict(row) == {
            "name": "New Name",
            "phone": "9876543210",
            "email": "new@example.com",
        }


# ---------------------------------------------------------------------------
# get_all_records
# ---------------------------------------------------------------------------

class TestGetAllRecords:
    def test_empty_db_returns_empty_list(self):
        from src.db.store import get_all_records
        assert get_all_records() == []

    def test_saved_records_appear_in_results(self):
        from src.db.store import save_record, get_all_records
        save_record(EXPENSE_RECORD)
        save_record(YIELD_RECORD)
        records = get_all_records()
        assert len(records) == 2

    def test_record_fields_present(self):
        from src.db.store import save_record, get_all_records
        save_record(EXPENSE_RECORD)
        rec = get_all_records()[0]
        assert "record_type" in rec
        assert "crop" in rec
        assert "amount" in rec
        assert "date" in rec

    def test_expense_crop_and_amount_correct(self):
        from src.db.store import save_record, get_all_records
        save_record(EXPENSE_RECORD)
        rec = get_all_records()[0]
        assert rec["crop"] == "rice"
        assert rec["amount"] == 1500.0

    def test_records_can_be_filtered_by_user_id(self):
        from src.db.store import save_record, get_all_records
        save_record(EXPENSE_RECORD, user_id="user-a")
        save_record({**YIELD_RECORD, "crop": "maize"}, user_id="user-b")

        user_a_records = get_all_records(user_id="user-a")
        user_b_records = get_all_records(user_id="user-b")

        assert len(user_a_records) == 1
        assert user_a_records[0]["user_id"] == "user-a"
        assert user_a_records[0]["crop"] == "rice"
        assert len(user_b_records) == 1
        assert user_b_records[0]["user_id"] == "user-b"
        assert user_b_records[0]["crop"] == "maize"

    def test_yield_income_is_exposed_for_reports(self):
        from src.db.store import save_record, get_all_records

        save_record(YIELD_RECORD)

        rec = get_all_records()[0]
        assert rec["record_type"] == "yield"
        assert rec["amount"] == 48000.0
        assert rec["income"] == 48000.0


# ---------------------------------------------------------------------------
# SHA-256 deduplication
# ---------------------------------------------------------------------------

class TestDedup:
    def test_duplicate_bill_raises(self, tmp_path):
        from src.db.store import save_record, DuplicateBillError

        bill = tmp_path / "bill.jpg"
        bill.write_bytes(b"fake bill content")

        save_record(EXPENSE_RECORD, source_file_path=str(bill))
        with pytest.raises(DuplicateBillError):
            save_record({**EXPENSE_RECORD, "amount": 999}, source_file_path=str(bill))

    def test_different_files_not_deduplicated(self, tmp_path):
        from src.db.store import save_record

        bill1 = tmp_path / "bill1.jpg"
        bill2 = tmp_path / "bill2.jpg"
        bill1.write_bytes(b"bill one")
        bill2.write_bytes(b"bill two different content")

        id1 = save_record(EXPENSE_RECORD, source_file_path=str(bill1))
        id2 = save_record(EXPENSE_RECORD, source_file_path=str(bill2))
        assert id1 != id2

    def test_no_source_file_no_dedup(self):
        from src.db.store import save_record
        # Same record saved twice without source file → should not raise
        save_record(EXPENSE_RECORD)
        save_record(EXPENSE_RECORD)

    def test_duplicate_bill_is_scoped_to_user(self, tmp_path):
        from src.db.store import save_record, DuplicateBillError

        bill = tmp_path / "shared_bill.jpg"
        bill.write_bytes(b"same bill content")

        save_record(EXPENSE_RECORD, source_file_path=str(bill), user_id="user-a")
        save_record(EXPENSE_RECORD, source_file_path=str(bill), user_id="user-b")
        with pytest.raises(DuplicateBillError):
            save_record(EXPENSE_RECORD, source_file_path=str(bill), user_id="user-a")
