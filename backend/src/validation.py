"""Rule-based validation agent for extracted farm records.

This module intentionally uses no model or network dependency. It performs
cheap checks before insertion and returns warnings the UI can show.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from difflib import get_close_matches
from pathlib import Path
from typing import Any


_DEFAULT_CROP_LIST = Path(__file__).resolve().parents[2] / "data" / "crop_list_telangana.json"
_MAX_EXPENSE_INR = 100000
_MAX_RECORD_AGE_DAYS = 365 * 2


@dataclass
class ValidationResult:
    is_valid: bool
    record: dict[str, Any]
    warnings: list[str]


def validate_record(record: dict[str, Any]) -> ValidationResult:
    """Validate and normalize a structured record without using an LLM."""
    normalized = dict(record)
    warnings: list[str] = []

    amount = _as_float(normalized.get("amount", normalized.get("expense")))
    normalized["amount"] = amount
    if amount > _MAX_EXPENSE_INR:
        warnings.append("Expense is above Rs 1,00,000. Please confirm before saving.")

    record_date = _parse_date(normalized.get("date"))
    if record_date is None:
        warnings.append("Date is missing or invalid.")
    else:
        normalized["date"] = record_date.isoformat()
        if (date.today() - record_date).days > _MAX_RECORD_AGE_DAYS:
            warnings.append("Date is more than 2 years old. Please verify.")

    crop = normalized.get("crop")
    if crop:
        suggestion = suggest_crop(str(crop))
        if suggestion and suggestion.lower() != str(crop).strip().lower():
            warnings.append(f"Unknown crop '{crop}'. Did you mean '{suggestion}'?")

    quantity = normalized.get("quantity")
    if quantity not in (None, "") and not normalized.get("unit"):
        warnings.append("Quantity unit is missing. Please confirm kg, litre, bag, or acre.")

    return ValidationResult(is_valid=record_date is not None, record=normalized, warnings=warnings)


def suggest_crop(crop_name: str) -> str | None:
    crops = _load_crop_names()
    if crop_name.strip().lower() in {crop.lower() for crop in crops}:
        return crop_name.strip()
    matches = get_close_matches(
        crop_name.strip().lower(), [c.lower() for c in crops], n=1, cutoff=0.78
    )
    if not matches:
        return None
    lookup = {crop.lower(): crop for crop in crops}
    return lookup[matches[0]]


def _load_crop_names() -> list[str]:
    try:
        data = json.loads(_DEFAULT_CROP_LIST.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ["cotton", "rice", "maize", "groundnut", "turmeric", "chilli"]
    if isinstance(data, list):
        return [str(item) for item in data]
    return [str(item.get("name")) for item in data.get("crops", []) if item.get("name")]


def _as_float(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _parse_date(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None
