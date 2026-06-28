"""
tests/test_pipeline.py
------------------------
End-to-end integration test: image -> JSON -> SQLite (using the mock
fallbacks when the real backend package isn't installed yet).
"""

import sys
from pathlib import Path

FRONTEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FRONTEND_ROOT))

from src.pipeline import (  # noqa: E402
    ask_ai_assistant,
    get_all_records,
    run_image_pipeline,
    save_manual_record,
    validate_record,
)


def test_validate_record_flags_missing_fields():
    is_valid, warnings = validate_record({"record_type": "", "date": ""})
    assert not is_valid
    assert any("record_type" in w for w in warnings)


def test_validate_record_passes_for_complete_record():
    is_valid, warnings = validate_record(
        {"record_type": "expense", "date": "2026-06-20", "amount": 500}
    )
    assert is_valid


def test_validate_record_flags_negative_amount():
    is_valid, warnings = validate_record(
        {"record_type": "expense", "date": "2026-06-20", "amount": -50}
    )
    assert any("negative" in w.lower() for w in warnings)


def test_run_image_pipeline_end_to_end():
    """Uses the mock OCR/LLM/DB fallback chain since no real image is needed."""
    result = run_image_pipeline("fake_path_for_mock.png")
    assert result.success is True
    assert result.record is not None
    assert "id" in result.record

    all_records = get_all_records()
    assert any(r.get("id") == result.record["id"] for r in all_records)


def test_save_manual_record_success():
    record = {
        "record_type": "expense",
        "crop": "Cotton",
        "item": "DAP",
        "amount": 850,
        "date": "2026-06-25",
    }
    result = save_manual_record(record)
    assert result.success is True
    assert result.record["amount"] == 850


def test_save_manual_record_rejects_missing_required_fields():
    result = save_manual_record({"record_type": "", "date": ""})
    assert result.success is False
    assert result.warnings


def test_ask_ai_assistant_answers_agriculture_question():
    answer = ask_ai_assistant("What is urea fertilizer?")
    assert "Product Name: Urea" in answer
