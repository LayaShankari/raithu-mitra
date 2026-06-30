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
    extract_structured_record,
    get_all_records,
    run_image_pipeline,
    save_manual_record,
    save_reviewed_records,
    validate_record,
)
from src.reports.expense_report import total_expense  # noqa: E402
from src.reports.yield_report import net_profit_summary  # noqa: E402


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


def test_extract_structured_record_splits_agro_bill_items():
    raw_text = """
    SRI DURGA AGRO CENTRE
    Bill No. 1765 Date: 27/06/2026
    S.No. PARTICULARS QTY. RATE AMOUNT
    1. Paddy (Rice) Seed
    MTU 1010
    25 Kg 72.00 1800.00
    2. Urea Fertilizer
    (45 Kg)
    2 Bags 295.00 590.00
    3. DAP Fertilizer
    (50 Kg)
    1 Bag 1450.00 1450.00
    4. MOP (Muriate of Potash)
    (50 Kg)
    1 Bag 900.00 900.00
    5. Zinc Sulphate
    (10 Kg)
    10 Kg 95.00 950.00
    Sub Total 5690.00
    Grand Total 6044.84
    """

    result = extract_structured_record(raw_text)

    assert result.success is True
    assert result.records is not None
    assert [record["item"] for record in result.records] == [
        "Paddy (Rice) Seed MTU 1010",
        "Urea Fertilizer",
        "DAP Fertilizer",
        "MOP (Muriate of Potash)",
        "Zinc Sulphate",
    ]
    assert [record["amount"] for record in result.records] == [1800.0, 590.0, 1450.0, 900.0, 950.0]
    assert [(record["quantity"], record["unit"]) for record in result.records] == [
        (25.0, "kg"),
        (2.0, "bag"),
        (1.0, "bag"),
        (1.0, "bag"),
        (10.0, "kg"),
    ]
    assert all(record["date"] == "2026-06-27" for record in result.records)
    assert result.records[1]["notes"] == "Pack size: 45 Kg"


def test_extract_structured_record_recovers_unstructured_agro_bill_items():
    raw_text = """
    SRI DURGA AGRO CENTRE Date 27/06/2026 Amount
    Paddy Rice Seed MTU 1010 25 Kg 72.00 1800.00
    Urea Fertilizer (45 Kg) 2 Bags 295.00 590.00
    DAP Fertilizer (50 Kg) 1 Bag 1450.00 1450.00
    MOP Muriate of Potash (50 Kg) 1 Bag 900.00 900.00
    Zinc Sulphate (10 Kg) 10 Kg 95.00 950.00
    Grand Total 6044.84
    """

    result = extract_structured_record(raw_text)

    assert result.success is True
    assert result.records is not None
    assert len(result.records) == 5
    assert [record["item"] for record in result.records] == [
        "Paddy (Rice) Seed MTU 1010",
        "Urea Fertilizer",
        "DAP Fertilizer",
        "MOP (Muriate of Potash)",
        "Zinc Sulphate",
    ]
    assert [record["amount"] for record in result.records] == [1800.0, 590.0, 1450.0, 900.0, 950.0]


def test_extract_structured_record_keeps_unknown_bill_items_with_known_products():
    raw_text = """
    SRI LAKSHMI AGRO AGENCIES Date 29/06/2026 Amount
    Urea Fertilizer (45 Kg) 2 Bags 295.00 590.00
    Super Magic 999 Plant Tonic 1 L 450.00 450.00
    Hybrid Bhendi Seed 250 g 320.00 320.00
    Grand Total 1360.00
    """

    result = extract_structured_record(raw_text)

    assert result.success is True
    assert result.records is not None
    assert [record["item"] for record in result.records] == [
        "Urea Fertilizer",
        "Super Magic 999 Plant Tonic",
        "Hybrid Bhendi Seed",
    ]
    assert [record["amount"] for record in result.records] == [590.0, 450.0, 320.0]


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


def test_reviewed_bill_items_are_saved_as_expenses(monkeypatch):
    saved_records = []

    def fake_save_record(record, source_file_path=None, user_id=None):
        saved_records.append(dict(record))
        return len(saved_records)

    monkeypatch.setattr("src.pipeline._db_save_record", fake_save_record)

    result = save_reviewed_records(
        [
            {
                "activity": "Fertilizer",
                "crop": "Cotton",
                "fertilizer": "Urea",
                "expense": 700,
                "date": "2026-06-25",
            }
        ]
    )

    assert result.success is True
    assert saved_records[0]["record_type"] == "expense"
    assert saved_records[0]["item"] == "Urea"
    assert saved_records[0]["amount"] == 700
    assert total_expense(saved_records) == 700


def test_net_profit_uses_saved_yield_amount_and_expenses():
    records = [
        {"record_type": "yield", "crop": "Cotton", "quantity": 800, "amount": 48000},
        {"record_type": "expense", "crop": "Cotton", "item": "DAP", "amount": 1500},
    ]

    summary = net_profit_summary(records)

    assert summary.iloc[0]["Income (Rs)"] == 48000
    assert summary.iloc[0]["Expense (Rs)"] == 1500
    assert summary.iloc[0]["Net Profit (Rs)"] == 46500


def test_save_manual_record_rejects_missing_required_fields():
    result = save_manual_record({"record_type": "", "date": ""})
    assert result.success is False
    assert result.warnings


def test_ask_ai_assistant_answers_agriculture_question():
    answer = ask_ai_assistant("What is urea fertilizer?")
    assert "Product Name: Urea" in answer
