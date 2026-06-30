"""
tests/test_llm.py
------------------
Unit tests for LLM-based structured extraction.
All inference calls are mocked — no model files needed.
"""

from __future__ import annotations

import json
import pytest
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# JSON parsing
# ---------------------------------------------------------------------------


class TestParseJson:
    def test_clean_json_parsed(self):
        from src.llm.extractor import _parse_json

        raw = '{"record_type": "expense", "crop": "rice", "amount": 1500, "date": "2024-06-01"}'
        result = _parse_json(raw)
        assert result["record_type"] == "expense"
        assert result["amount"] == 1500

    def test_json_with_markdown_fences(self):
        from src.llm.extractor import _parse_json

        raw = '```json\n{"record_type": "yield", "crop": "cotton", "amount": 0}\n```'
        result = _parse_json(raw)
        assert result is not None
        assert result["record_type"] == "yield"

    def test_json_embedded_in_prose(self):
        from src.llm.extractor import _parse_json

        raw = 'Sure, here is the JSON: {"record_type": "sowing", "crop": "groundnut", "amount": 0}'
        result = _parse_json(raw)
        assert result["record_type"] == "sowing"

    def test_invalid_json_returns_none(self):
        from src.llm.extractor import _parse_json

        assert _parse_json("This is not JSON at all.") is None
        assert _parse_json("{broken json}") is None


# ---------------------------------------------------------------------------
# Pydantic schema validation
# ---------------------------------------------------------------------------


class TestFarmRecord:
    def test_valid_expense_record(self):
        from src.llm.extractor import FarmRecord

        rec = FarmRecord(record_type="expense", crop="rice", amount=1200, date="2024-06-15")
        assert rec.record_type == "expense"
        assert rec.amount == 1200.0

    def test_invalid_record_type_raises(self):
        from src.llm.extractor import FarmRecord
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            FarmRecord(record_type="unknown_type", amount=0, date="2024-01-01")

    def test_amount_coerced_from_string(self):
        from src.llm.extractor import FarmRecord

        rec = FarmRecord(record_type="expense", amount="800", date="2024-01-01")
        assert rec.amount == 800.0

    def test_amount_defaults_to_zero_on_bad_value(self):
        from src.llm.extractor import FarmRecord

        rec = FarmRecord(record_type="expense", amount=None, date="2024-01-01")
        assert rec.amount == 0.0


# ---------------------------------------------------------------------------
# extract_structured integration (model mocked)
# ---------------------------------------------------------------------------

GOOD_RESPONSE = json.dumps(
    {
        "record_type": "expense",
        "crop": "cotton",
        "item": "DAP Fertilizer",
        "amount": 2400,
        "quantity": 2,
        "unit": "bag",
        "date": "2024-06-10",
        "notes": None,
    }
)


class TestExtractStructured:
    def _mock_llm(self, response_text: str):
        llm = MagicMock()
        llm.return_value = {"choices": [{"text": response_text}]}
        return llm

    @patch("src.llm.extractor._load_model")
    def test_successful_extraction(self, mock_load):
        from src.llm.extractor import extract_structured

        mock_load.return_value = self._mock_llm(GOOD_RESPONSE)
        result = extract_structured("DAP fertilizer 2 bags cotton ₹2400")
        assert result["record_type"] == "expense"
        assert result["crop"] == "cotton"
        assert result["amount"] == 2400.0

    @patch("src.llm.extractor._load_model")
    def test_retry_on_bad_json_then_succeed(self, mock_load):
        from src.llm.extractor import extract_structured

        call_count = 0
        self._mock_llm(GOOD_RESPONSE)

        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return {"choices": [{"text": "not json at all"}]}
            return {"choices": [{"text": GOOD_RESPONSE}]}

        mock_load.return_value.__call__ = side_effect
        mock_llm = MagicMock(side_effect=side_effect)
        mock_load.return_value = mock_llm

        result = extract_structured("test input")
        assert result["record_type"] == "expense"

    @patch("src.llm.extractor._load_model")
    def test_all_retries_exhausted_raises(self, mock_load):
        from src.llm.extractor import extract_structured

        mock_llm = self._mock_llm("garbage output no json here")
        mock_load.return_value = mock_llm
        with pytest.raises(ValueError, match="LLM extraction failed"):
            extract_structured("unintelligible text")

    def test_model_not_found_raises(self):
        from src.llm.extractor import extract_structured

        with patch("src.llm.extractor.Path.exists", return_value=False):
            with patch("src.llm.extractor._llm_instance", None):
                with pytest.raises(FileNotFoundError):
                    extract_structured("test")
