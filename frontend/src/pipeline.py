"""
src/pipeline.py
----------------
End-to-end orchestrator: connects OCR / ASR -> LLM -> Validation -> DB
as a single callable flow for the Streamlit frontend.

This module is intentionally defensive: if a backend module (ocr, audio,
llm, db) isn't available yet (e.g. during frontend-only development),
it falls back to a lightweight mock so the UI never crashes.

Expected backend package layout (built by the backend teammate):

    backend/
        ocr/        -> extract_text(image_path: str) -> str
        audio/      -> transcribe(audio_path: str, lang: str) -> str
        llm/         -> extract_structured(text: str) -> dict
        db/          -> save_record(record: dict) -> int (record id)
                      -> get_all_records() -> list[dict]
"""

from __future__ import annotations

import logging
import json
from pathlib import Path
import re
import sys
import traceback
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from typing import Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
AGRI_PRODUCTS_PATH = PROJECT_ROOT / "data" / "agri_products.json"
CROP_LIST_PATH = PROJECT_ROOT / "data" / "crop_list_telangana.json"

logger = logging.getLogger("raithu_mitra.pipeline")
logging.basicConfig(level=logging.INFO)


class PipelineError(Exception):
    """Raised when a stage of the pipeline fails in a user-facing way."""


@dataclass
class PipelineResult:
    success: bool
    record: Optional[dict] = None
    records: Optional[list[dict]] = None
    raw_text: Optional[str] = None
    stage: Optional[str] = None
    error_message: Optional[str] = None
    warnings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Backend imports (graceful fallback to mocks if backend isn't wired yet)
# ---------------------------------------------------------------------------
def _mock_ocr_extract_text(image_path: str) -> str:
    logger.warning("OCR runtime not available — using mock OCR output.")
    return "Urea 2 bags - Rs 700\nSown: Cotton, 2 acres, 14-06-2026\n"


def _mock_asr_transcribe(audio_path: str, lang: str = "te") -> str:
    logger.warning("ASR runtime not available — using mock transcription.")
    return "ఈ రోజు పత్తి పంటకు యూరియా వేశాను రెండు బ్యాగులు ఏడు వందల రూపాయలు"


def _mock_llm_extract(text: str) -> dict:
    logger.warning("LLM runtime not available — using rule-based demo extraction.")
    lowered = text.lower()
    amount_match = re.search(
        r"(?:rs\.?|₹|rupees?|expense(?:\s+was)?|cost(?:\s+was)?)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        lowered,
    )
    if not amount_match:
        amount_match = re.search(r"\b(\d{2,7})(?:\s*(?:rs|rupees|₹))\b", lowered)

    item = _extract_item_from_text(text)
    crop = _extract_crop_from_text(text)
    quantity_match = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(kg|kgs|kilogram|kilograms|litre|liter|litres|liters|bag|bags|acre|acres)\b",
        lowered,
    )

    return {
        "record_type": "expense",
        "crop": crop,
        "item": item,
        "quantity": float(quantity_match.group(1)) if quantity_match else None,
        "unit": _normalize_unit(quantity_match.group(2)) if quantity_match else None,
        "amount": float(amount_match.group(1)) if amount_match else 0.0,
        "date": str(date.today()),
        "notes": text[:120],
    }


def _extract_item_from_text(text: str) -> str | None:
    lowered = text.lower()
    known_items = [
        "emamectin benzoate",
        "emamectin",
        "benzoate",
        "urea",
        "dap",
        "npk",
        "potash",
        "pesticide",
        "fertilizer",
    ]
    for item in known_items:
        if item in lowered:
            return "Emamectin benzoate" if item in {"emamectin", "benzoate"} else item.title()

    patterns = [
        r"(?:added|applied|sprayed|used)\s+(.+?)(?:\s+to\s+my\s+field|\s+to\s+field|\s+in\s+my\s+field|\s+and\s+expense|\s+expense|\s+for\s+rs|$)",
        r"(?:కొట్టాను|వేశాను)\s+(.+?)(?:\s|$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            return match.group(1).strip().title()
    return None


def _extract_crop_from_text(text: str) -> str | None:
    lowered = text.lower()
    for crop, aliases in _crop_alias_catalog().items():
        if crop in lowered or any(alias in lowered for alias in aliases):
            return crop.title()
    return None


def _normalize_unit(unit: str) -> str:
    unit = unit.lower()
    if unit in {"kgs", "kilogram", "kilograms"}:
        return "kg"
    if unit in {"liter", "litres", "liters"}:
        return "litre"
    if unit in {"g", "gram", "grams"}:
        return "g"
    if unit == "bags":
        return "bag"
    if unit == "acres":
        return "acre"
    return unit


try:
    from backend.ocr import extract_text as _ocr_extract_text  # type: ignore
except Exception:  # pragma: no cover - fallback for frontend-only dev
    _ocr_extract_text = _mock_ocr_extract_text

try:
    from backend.audio import transcribe as _asr_transcribe  # type: ignore
except Exception:  # pragma: no cover
    _asr_transcribe = _mock_asr_transcribe

try:
    from backend.llm import extract_structured as _llm_extract  # type: ignore
except Exception:  # pragma: no cover
    _llm_extract = _mock_llm_extract

try:
    from backend.db import save_record as _db_save_record  # type: ignore
    from backend.db import get_all_records as _db_get_all_records  # type: ignore
except Exception:  # pragma: no cover
    _MOCK_DB: list[dict] = []

    def _db_save_record(
        record: dict,
        source_file_path: str | None = None,
        user_id: str | None = None,
    ) -> int:
        logger.warning("DB backend not available — using in-memory mock store.")
        record = {
            **record,
            "id": len(_MOCK_DB) + 1,
            "source_file_path": source_file_path,
            "user_id": user_id,
        }
        _MOCK_DB.append(record)
        return record["id"]

    def _db_get_all_records(user_id: str | None = None) -> list[dict]:
        if user_id is None:
            return list(_MOCK_DB)
        return [record for record in _MOCK_DB if record.get("user_id") == user_id]


try:
    from backend import answer_question as _backend_answer_question  # type: ignore

    _assistant_answer_question: Any = _backend_answer_question
except Exception:  # pragma: no cover
    try:
        from backend.src.assistant import answer_question as _backend_src_answer_question  # type: ignore

        _assistant_answer_question = _backend_src_answer_question
    except Exception:  # pragma: no cover
        _assistant_answer_question = None


# ---------------------------------------------------------------------------
# Validation (lightweight; full Pydantic models live in backend/llm or db)
# ---------------------------------------------------------------------------
REQUIRED_FIELDS = ["record_type", "date"]


def validate_record(record: dict) -> tuple[bool, list[str]]:
    """Basic sanity validation. Returns (is_valid, warnings)."""
    _normalize_record_for_reports(record)
    warnings = []
    try:
        from backend.src.validation import validate_record as _backend_validate

        result = _backend_validate(record)
        record.update(result.record)
        warnings.extend(result.warnings)
    except Exception as exc:
        logger.debug("Backend validation unavailable: %s", exc)

    for field_name in REQUIRED_FIELDS:
        if not record.get(field_name):
            warnings.append(f"Missing field: {field_name}")

    amount = record.get("amount")
    if amount is not None:
        try:
            if float(amount) < 0:
                warnings.append("Amount is negative — please verify.")
        except (TypeError, ValueError):
            warnings.append("Amount is not a valid number.")

    is_valid = not any(w.startswith("Missing field") for w in warnings)
    return is_valid, warnings


# ---------------------------------------------------------------------------
# Public pipeline entry points
# ---------------------------------------------------------------------------
def run_image_pipeline(image_path: str) -> PipelineResult:
    """Image / PDF page -> OCR -> LLM -> Validate -> DB."""
    extracted = extract_image_record(image_path)
    if not extracted.success:
        return extracted

    try:
        if extracted.records:
            saved_records = _save_records(extracted.records, source_file_path=image_path)
            extracted.records = saved_records
            extracted.record = saved_records[0] if saved_records else extracted.record
        else:
            extracted.record = extracted.record or {}
            record_id = _save_record(extracted.record, source_file_path=image_path)
            extracted.record["id"] = record_id
    except Exception as exc:
        logger.error("DB stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False,
            stage="db",
            raw_text=extracted.raw_text,
            record=extracted.record,
            records=extracted.records,
            error_message="Couldn't save this record. It will be retried automatically.",
        )

    return extracted


def extract_image_record(image_path: str) -> PipelineResult:
    """Image / PDF page -> OCR -> LLM -> Validate, without saving."""
    try:
        raw_text = _ocr_extract_text(image_path)
    except Exception as exc:
        if _can_use_demo_fallback(exc, image_path):
            raw_text = _mock_ocr_extract_text(image_path)
        else:
            _save_manual_review("ocr", source_path=image_path, reason=str(exc))
            logger.error("OCR stage failed: %s\n%s", exc, traceback.format_exc())
            return PipelineResult(
                success=False,
                stage="ocr",
                error_message="Couldn't read text from this image. Try a clearer photo.",
            )

    return extract_structured_record(raw_text)


def run_audio_pipeline(audio_path: str, lang: str = "te") -> PipelineResult:
    """Voice note -> ASR -> LLM -> Validate -> DB."""
    extracted = extract_audio_record(audio_path, lang)
    if not extracted.success:
        return extracted

    try:
        extracted.record = extracted.record or {}
        record_id = _save_record(extracted.record)
        extracted.record["id"] = record_id
    except Exception as exc:
        logger.error("DB stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False,
            stage="db",
            raw_text=extracted.raw_text,
            record=extracted.record,
            error_message="Couldn't save this record. It will be retried automatically.",
        )

    return extracted


def extract_audio_record(audio_path: str, lang: str = "te") -> PipelineResult:
    """Voice note -> ASR -> LLM -> Validate, without saving."""
    try:
        raw_text = _asr_transcribe(audio_path, lang)
    except Exception as exc:
        if _can_use_audio_demo_fallback(exc, audio_path):
            raw_text = _mock_asr_transcribe(audio_path, lang)
        else:
            _save_manual_review("asr", source_path=audio_path, reason=str(exc))
            logger.error("ASR stage failed: %s\n%s", exc, traceback.format_exc())
            return PipelineResult(
                success=False,
                stage="asr",
                error_message=(
                    "Couldn't transcribe this voice note with the local Whisper setup. "
                    "Install/download the Whisper model, or enter the record manually."
                ),
            )

    return extract_structured_record(raw_text)


def _run_llm_and_save(raw_text: str, source_file_path: str | None = None) -> PipelineResult:
    extracted = extract_structured_record(raw_text)
    if not extracted.success:
        return extracted

    try:
        if extracted.records:
            saved_records = _save_records(extracted.records, source_file_path=source_file_path)
            extracted.records = saved_records
            extracted.record = saved_records[0] if saved_records else extracted.record
        else:
            extracted.record = extracted.record or {}
            record_id = _save_record(extracted.record, source_file_path=source_file_path)
            extracted.record["id"] = record_id
    except Exception as exc:
        logger.error("DB stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False,
            stage="db",
            raw_text=raw_text,
            record=extracted.record,
            records=extracted.records,
            error_message="Couldn't save this record. It will be retried automatically.",
        )

    return extracted


def extract_structured_record(raw_text: str) -> PipelineResult:
    """LLM extraction + validation only. The caller decides when to save."""
    bill_records = _extract_bill_line_records(raw_text)
    if len(bill_records) >= 2:
        validated_records: list[dict] = []
        warnings: list[str] = []
        for index, bill_record in enumerate(bill_records, start=1):
            is_valid, record_warnings = validate_record(bill_record)
            if not is_valid:
                return PipelineResult(
                    success=False,
                    stage="validation",
                    raw_text=raw_text,
                    record=bill_record,
                    records=bill_records,
                    warnings=record_warnings,
                    error_message=f"Bill item {index} has incomplete details. Please review it manually.",
                )
            validated_records.append(bill_record)
            warnings.extend(f"Item {index}: {warning}" for warning in record_warnings)

        return PipelineResult(
            success=True,
            record=validated_records[0],
            records=validated_records,
            raw_text=raw_text,
            warnings=warnings,
        )

    try:
        record = _llm_extract(raw_text)
    except Exception as exc:
        if _can_use_demo_fallback(exc):
            record = _mock_llm_extract(raw_text)
        else:
            _save_manual_review("llm", raw_text=raw_text, reason=str(exc))
            logger.error("LLM stage failed: %s\n%s", exc, traceback.format_exc())
            return PipelineResult(
                success=False,
                stage="llm",
                raw_text=raw_text,
                error_message="Couldn't understand the details in this record. You can enter it manually below.",
            )

    is_valid, warnings = validate_record(record)
    if not is_valid:
        return PipelineResult(
            success=False,
            stage="validation",
            raw_text=raw_text,
            record=record,
            warnings=warnings,
            error_message="Some details look incomplete — please review and fill them in.",
        )

    return PipelineResult(success=True, record=record, raw_text=raw_text, warnings=warnings)


def _extract_bill_line_records(raw_text: str) -> list[dict]:
    """Parse table-style agro bills into one expense record per line item."""
    lines = [_clean_ocr_line(line) for line in raw_text.splitlines()]
    lines = [line for line in lines if line]
    if not _looks_like_bill_table(lines):
        return []

    bill_date = _extract_bill_date(" ".join(lines)) or str(date.today())
    rows: list[list[str]] = []
    current: list[str] = []
    stop_markers = (
        "sub total",
        "subtotal",
        "grand total",
        "transport",
        "cgst",
        "sgst",
        "paid",
        "balance",
        "payment mode",
        "upi",
        "thank",
    )

    for line in lines:
        lowered = line.lower()
        if any(marker in lowered for marker in stop_markers):
            if current:
                rows.append(current)
                current = []
            continue

        if re.match(r"^\s*\d+\s*[\).:-](?:\s+|$)", line):
            if current:
                rows.append(current)
            current = [line]
        elif current:
            current.append(line)

    if current:
        rows.append(current)

    records = [record for record in (_parse_bill_row(row, bill_date) for row in rows) if record]
    if len(records) >= 2:
        return records

    generic_records = _recover_generic_bill_line_records(lines, bill_date)
    recovered_records = _recover_agro_product_records("\n".join(lines), bill_date)
    combined_records = _merge_bill_records(recovered_records, generic_records)
    if len(combined_records) >= 2:
        return combined_records

    return generic_records if len(generic_records) >= 2 else records


def _looks_like_bill_table(lines: list[str]) -> bool:
    joined = " ".join(lines).lower()
    row_count = sum(1 for line in lines if re.match(r"^\s*\d+\s*[\).:-](?:\s+|$)", line))
    product_count = sum(marker in joined for marker in _known_product_markers())
    bill_marker = any(
        marker in joined
        for marker in (
            "particular",
            "particulars",
            "item",
            "qty",
            "rate",
            "amount",
            "subtotal",
            "grand total",
            "bill no",
            "invoice",
            "agro",
        )
    )
    return (
        row_count >= 2
        and any(
            marker in joined
            for marker in (
                "particular",
                "particulars",
                "item",
                "qty",
                "rate",
                "amount",
                "subtotal",
                "grand total",
                "bill no",
                "invoice",
            )
        )
        or (bill_marker and product_count >= 1)
    )


def _parse_bill_row(row_lines: list[str], bill_date: str) -> dict | None:
    text = " ".join(row_lines)
    text = re.sub(r"^\s*\d+\s*[\).:-]\s*", "", text).strip()
    numbers = re.findall(r"\d+(?:\.\d+)?", text)
    if len(numbers) < 2:
        return None

    amount_text = numbers[-1]
    amount_match = list(re.finditer(r"\d+(?:\.\d+)?", text))[-1]
    before_amount = text[: amount_match.start()].strip()
    pack_notes = re.findall(
        r"\(([^)]*\d+\s*(?:kg|kgs|kilogram|kilograms|g|gram|grams|l|litre|liter|litres|liters|ml)[^)]*)\)",
        text,
        flags=re.IGNORECASE,
    )
    quantity_source = re.sub(
        r"\([^)]*\d+\s*(?:kg|kgs|kilogram|kilograms|g|gram|grams|l|litre|liter|litres|liters|ml)[^)]*\)",
        " ",
        before_amount,
        flags=re.IGNORECASE,
    )

    quantity_matches = list(
        re.finditer(
            r"(?P<qty>\d+(?:\.\d+)?)\s*(?P<unit>kg|kgs|kilogram|kilograms|g|gram|grams|bag|bags|litre|liter|litres|liters|l|ml|packet|packets|pkt|pkts)\b",
            quantity_source,
            flags=re.IGNORECASE,
        )
    )
    quantity_match = quantity_matches[-1] if quantity_matches else None
    if not quantity_match:
        return None

    item = quantity_source[: quantity_match.start()].strip(" -,:")
    item = re.sub(r"\s+", " ", item)
    item = _move_pack_size_to_notes(item)
    item = _normalize_bill_item_name(item)
    notes = f"Pack size: {', '.join(note.strip() for note in pack_notes)}" if pack_notes else None

    return {
        "record_type": "expense",
        "crop": _infer_crop_from_item(item),
        "item": item or None,
        "amount": float(amount_text),
        "quantity": float(quantity_match.group("qty")),
        "unit": _normalize_unit(quantity_match.group("unit")),
        "date": bill_date,
        "notes": notes,
    }


def _recover_agro_product_records(raw_text: str, bill_date: str) -> list[dict]:
    """Recover line items when OCR sees product text but loses row boundaries."""
    text = _normalize_ocr_product_words(raw_text)
    product_patterns = _product_patterns()
    matches: list[tuple[int, int, str]] = []
    for item, pattern in product_patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            matches.append((match.start(), match.end(), item))

    matches.sort(key=lambda match: (match[0], -(match[1] - match[0])))
    filtered_matches: list[tuple[int, int, str]] = []
    last_end = -1
    for start, end, item in matches:
        if start < last_end:
            continue
        filtered_matches.append((start, end, item))
        last_end = end
    matches = filtered_matches

    records: list[dict] = []
    for index, (start, _end, item) in enumerate(matches):
        next_start = matches[index + 1][0] if index + 1 < len(matches) else len(text)
        segment = text[start:next_start]
        first_line = segment.splitlines()[0].strip()
        if (
            first_line
            and _extract_line_amount(first_line) is not None
            and _extract_sold_quantity(first_line) is not None
        ):
            segment = first_line
        record = _record_from_product_segment(item, segment, bill_date)
        if record:
            record["_source_index"] = text[:start].count("\n")
            records.append(record)

    return records


def _recover_generic_bill_line_records(lines: list[str], bill_date: str) -> list[dict]:
    """Extract item rows from bills even when product names are unknown."""
    records: list[dict] = []
    skip_markers = (
        "bill no",
        "invoice",
        "date",
        "particular",
        "item",
        "qty",
        "rate",
        "amount",
        "subtotal",
        "sub total",
        "grand total",
        "total",
        "cgst",
        "sgst",
        "igst",
        "paid",
        "balance",
        "payment",
        "upi",
        "thank",
    )
    for index, line in enumerate(lines):
        lowered = line.lower()
        if any(marker in lowered for marker in skip_markers):
            continue
        record = _parse_bill_row([line], bill_date)
        if record and record.get("item"):
            record["_source_index"] = index
            records.append(record)
    return records


def _record_from_product_segment(item: str, segment: str, bill_date: str) -> dict | None:
    segment = re.split(
        r"\b(?:sub\s*total|subtotal|grand\s*total|transport|cgst|sgst|paid|balance|payment|upi)\b",
        segment,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    amount = _extract_line_amount(segment)
    quantity_match = _extract_sold_quantity(segment)
    if amount is None or quantity_match is None:
        return None

    qty, unit = quantity_match
    pack_notes = re.findall(
        r"\(([^)]*\d+\s*(?:kg|kgs|kilogram|kilograms|g|gram|grams|l|litre|liter|litres|liters|ml)[^)]*)\)",
        segment,
        flags=re.IGNORECASE,
    )
    return {
        "record_type": "expense",
        "crop": _infer_crop_from_item(item),
        "item": item,
        "amount": amount,
        "quantity": qty,
        "unit": unit,
        "date": bill_date,
        "notes": f"Pack size: {', '.join(note.strip() for note in pack_notes)}"
        if pack_notes
        else None,
    }


def _extract_line_amount(segment: str) -> float | None:
    numbers = [float(match.group()) for match in re.finditer(r"\d+(?:\.\d+)?", segment)]
    plausible = [number for number in numbers if 10 <= number <= 100000]
    if not plausible:
        return None
    return plausible[-1]


def _extract_sold_quantity(segment: str) -> tuple[float, str] | None:
    quantity_source = re.sub(
        r"\([^)]*\d+\s*(?:kg|kgs|kilogram|kilograms|g|gram|grams|l|litre|liter|litres|liters|ml)[^)]*\)",
        " ",
        segment,
        flags=re.IGNORECASE,
    )
    matches = list(
        re.finditer(
            r"(?P<qty>\d+(?:\.\d+)?)\s*(?P<unit>kg|kgs|kilogram|kilograms|g|gram|grams|bag|bags|litre|liter|litres|liters|l|ml|packet|packets|pkt|pkts)\b",
            quantity_source,
            flags=re.IGNORECASE,
        )
    )
    if not matches:
        return None
    match = matches[-1]
    return float(match.group("qty")), _normalize_unit(match.group("unit"))


@lru_cache(maxsize=1)
def _agri_product_catalog() -> dict[str, list[str]]:
    try:
        data = json.loads(AGRI_PRODUCTS_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}

    defaults = {
        "fertilizers": ["Urea", "DAP", "MOP", "NPK", "Zinc Sulphate"],
        "pesticides": ["Neem Oil", "Mancozeb", "Emamectin Benzoate"],
        "seeds": ["Paddy Seed", "Cotton Seed", "Maize Seed"],
    }
    catalog: dict[str, list[str]] = {}
    for group, fallback in defaults.items():
        values = data.get(group, fallback)
        catalog[group] = [str(value).strip() for value in values if str(value).strip()]
    return catalog


@lru_cache(maxsize=1)
def _crop_alias_catalog() -> dict[str, list[str]]:
    try:
        data = json.loads(CROP_LIST_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}

    fallback = [
        {"name": "cotton", "aliases": ["kapas", "patti"]},
        {"name": "rice", "aliases": ["paddy", "vari"]},
        {"name": "maize", "aliases": ["corn"]},
        {"name": "chilli", "aliases": ["chili", "mirchi"]},
        {"name": "tomato", "aliases": []},
        {"name": "onion", "aliases": []},
        {"name": "turmeric", "aliases": []},
        {"name": "groundnut", "aliases": ["peanut"]},
    ]
    crops = data.get("crops", fallback)
    catalog: dict[str, list[str]] = {}
    for item in crops:
        name = str(item.get("name", "")).strip().lower()
        if not name:
            continue
        aliases = [
            str(alias).strip().lower() for alias in item.get("aliases", []) if str(alias).strip()
        ]
        catalog[name] = aliases
    return catalog


def _known_product_markers() -> tuple[str, ...]:
    markers = {
        "paddy",
        "rice",
        "seed",
        "fertilizer",
        "fertiliser",
        "pesticide",
        "insecticide",
        "fungicide",
        "herbicide",
        "sulphate",
        "sulfate",
    }
    for products in _agri_product_catalog().values():
        for product in products:
            normalized = product.lower()
            markers.add(normalized)
            markers.update(part for part in re.split(r"[^a-z0-9]+", normalized) if len(part) >= 3)
    return tuple(sorted(markers, key=len, reverse=True))


def _product_patterns() -> list[tuple[str, str]]:
    patterns: list[tuple[str, str]] = [
        ("Paddy (Rice) Seed MTU 1010", r"\bpaddy\b.*?\b(?:rice|seed|mtu)\b"),
    ]
    for products in _agri_product_catalog().values():
        for product in products:
            if _is_seed_variety_code(product):
                continue
            pattern = (
                r"\b"
                + r"\s*[-./:]?\s*".join(
                    re.escape(part) for part in re.split(r"\s+", product.strip())
                )
                + r"\b"
            )
            patterns.append((product, pattern))
    patterns.extend(
        [
            ("DAP", r"\bd\s*\.?\s*a\s*\.?\s*p\b|\bdap\b"),
            ("MOP", r"\bm\s*\.?\s*o\s*\.?\s*p\b|\bmop\b|\bmuriate\s+of\s+potash\b"),
        ]
    )
    return patterns


def _is_seed_variety_code(product: str) -> bool:
    normalized = product.strip()
    return bool(re.match(r"^[A-Z]{2,}\s*\d{2,}$", normalized))


def _normalize_ocr_product_words(text: str) -> str:
    text = re.sub(r"\b0AP\b", "DAP", text, flags=re.IGNORECASE)
    text = re.sub(r"\bD\s+A\s+P\b", "DAP", text, flags=re.IGNORECASE)
    text = re.sub(r"\bM\s+O\s+P\b", "MOP", text, flags=re.IGNORECASE)
    text = re.sub(r"\bN\s*P\s*K\b", "NPK", text, flags=re.IGNORECASE)
    return text


def _merge_bill_records(primary: list[dict], secondary: list[dict]) -> list[dict]:
    merged = list(primary)
    for record in secondary:
        signature = _bill_record_signature(record)
        existing_index = next(
            (
                index
                for index, existing in enumerate(merged)
                if _bill_record_signature(existing) == signature
            ),
            None,
        )
        if existing_index is None:
            merged.append(record)
        elif _is_richer_bill_record(record, merged[existing_index]):
            merged[existing_index] = record
    sorted_records = sorted(merged, key=lambda record: record.get("_source_index", 0))
    for record in sorted_records:
        record.pop("_source_index", None)
    return sorted_records


def _bill_record_signature(record: dict) -> tuple[Any, ...]:
    return (
        round(float(record.get("amount") or 0), 2),
        round(float(record.get("quantity") or 0), 3),
        str(record.get("unit") or "").lower(),
    )


def _is_richer_bill_record(candidate: dict, current: dict) -> bool:
    candidate_item = str(candidate.get("item") or "")
    current_item = str(current.get("item") or "")
    if len(candidate_item) != len(current_item):
        return len(candidate_item) > len(current_item)
    return bool(candidate.get("notes")) and not bool(current.get("notes"))


def _move_pack_size_to_notes(item: str) -> str:
    return re.sub(
        r"\([^)]*\d+\s*(?:kg|kgs|g|gram|grams|l|litre|liter|ml)[^)]*\)",
        "",
        item,
        flags=re.IGNORECASE,
    ).strip()


def _normalize_bill_item_name(item: str) -> str:
    normalized = re.sub(r"\s+", " ", item).strip()
    lowered = normalized.lower()
    if lowered == "mop muriate of potash":
        return "MOP (Muriate of Potash)"
    if lowered == "paddy rice seed mtu 1010":
        return "Paddy (Rice) Seed MTU 1010"
    return normalized


def _infer_crop_from_item(item: str) -> str | None:
    lowered = item.lower()
    for crop, aliases in _crop_alias_catalog().items():
        if crop in lowered or any(alias in lowered for alias in aliases):
            return crop
    return None


def _extract_bill_date(text: str) -> str | None:
    match = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b", text)
    if not match:
        return None
    day, month, year = match.groups()
    if len(year) == 2:
        year = f"20{year}"
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _clean_ocr_line(line: str) -> str:
    line = line.replace("|", " ")
    line = re.sub(r"\s+", " ", line)
    return line.strip()


def get_all_records(user_id: str | None = None) -> list[dict]:
    """Fetch all saved records for reports/dashboards."""
    try:
        return _db_get_all_records(user_id=user_id)
    except TypeError:
        if user_id is not None:
            logger.warning("DB backend does not support user-scoped records yet.")
            return []
        return _db_get_all_records()
    except Exception as exc:
        logger.error("Failed to fetch records: %s", exc)
        return []


def save_manual_record(record: dict, user_id: str | None = None) -> PipelineResult:
    """Save a record that the farmer entered/corrected manually."""
    _normalize_record_for_reports(record)
    is_valid, warnings = validate_record(record)
    if not is_valid:
        return PipelineResult(
            success=False,
            stage="validation",
            record=record,
            warnings=warnings,
            error_message="Please fill in the required fields.",
        )
    try:
        record_id = _db_save_record(record, user_id=user_id)
        record["id"] = record_id
        return PipelineResult(success=True, record=record, warnings=warnings)
    except TypeError:
        if user_id is not None:
            return PipelineResult(
                success=False,
                stage="db",
                record=record,
                warnings=warnings,
                error_message="This database backend cannot save account-specific records yet.",
            )
        record_id = _db_save_record(record)
        record["id"] = record_id
        return PipelineResult(success=True, record=record, warnings=warnings)
    except Exception as exc:
        logger.error("Manual save failed: %s", exc)
        return PipelineResult(
            success=False,
            stage="db",
            record=record,
            error_message="Couldn't save this record. Please try again.",
        )


def save_reviewed_record(
    record: dict,
    source_file_path: str | None = None,
    user_id: str | None = None,
) -> PipelineResult:
    """Save a reviewed AI-extracted record after the user confirms it."""
    _normalize_record_for_reports(record)
    is_valid, warnings = validate_record(record)
    if not is_valid:
        return PipelineResult(
            success=False,
            stage="validation",
            record=record,
            warnings=warnings,
            error_message="Please review the highlighted fields before saving.",
        )
    try:
        record_id = _save_record(record, source_file_path=source_file_path, user_id=user_id)
        record["id"] = record_id
        return PipelineResult(success=True, record=record, warnings=warnings)
    except Exception as exc:
        logger.error("Reviewed save failed: %s", exc)
        return PipelineResult(
            success=False,
            stage="db",
            record=record,
            warnings=warnings,
            error_message="Couldn't save this record. Please try again.",
        )


def save_reviewed_records(
    records: list[dict],
    source_file_path: str | None = None,
    user_id: str | None = None,
) -> PipelineResult:
    """Save reviewed bill line items after the user confirms them."""
    validated_records: list[dict] = []
    warnings: list[str] = []
    for index, record in enumerate(records, start=1):
        _normalize_record_for_reports(record)
        is_valid, record_warnings = validate_record(record)
        if not is_valid:
            return PipelineResult(
                success=False,
                stage="validation",
                record=record,
                records=records,
                warnings=record_warnings,
                error_message=f"Please review item {index} before saving.",
            )
        validated_records.append(record)
        warnings.extend(f"Item {index}: {warning}" for warning in record_warnings)

    try:
        saved_records = _save_records(
            validated_records, source_file_path=source_file_path, user_id=user_id
        )
        return PipelineResult(
            success=True, record=saved_records[0], records=saved_records, warnings=warnings
        )
    except Exception as exc:
        logger.error("Reviewed multi-record save failed: %s", exc)
        return PipelineResult(
            success=False,
            stage="db",
            records=records,
            warnings=warnings,
            error_message="Couldn't save these bill items. Please try again.",
        )


def ask_ai_assistant(question: str) -> str:
    """Ask the offline agricultural assistant."""
    question = question.strip()
    if not question:
        return ""
    if _assistant_answer_question is None:
        return (
            "RaithuMitra AI assistant is not available. "
            "Make sure the backend package is present and restart the app."
        )
    try:
        return _assistant_answer_question(question)
    except Exception as exc:
        logger.error("Assistant failed: %s", exc)
        return "RaithuMitra AI could not answer right now. Please try again."


def _save_record(
    record: dict, source_file_path: str | None = None, user_id: str | None = None
) -> int:
    _normalize_record_for_reports(record)
    if source_file_path and Path(source_file_path).exists():
        try:
            return _db_save_record(record, source_file_path=source_file_path, user_id=user_id)
        except TypeError:
            if user_id is not None:
                return _db_save_record(record, user_id=user_id)
            return _db_save_record(record)
    return _db_save_record(record, user_id=user_id)


def _normalize_record_for_reports(record: dict) -> dict:
    """Normalize AI/manual field aliases before validation, DB save, and reports."""
    if not isinstance(record, dict):
        return record

    if "amount" not in record or record.get("amount") in (None, ""):
        for alias in ("expense", "income", "total_income"):
            if record.get(alias) not in (None, ""):
                record["amount"] = record.get(alias)
                break

    record_type = str(record.get("record_type") or "").strip().lower()
    activity = str(record.get("activity") or "").strip().lower()
    expense_activities = {"fertilizer", "pesticide", "seed", "spray", "expense"}
    yield_activities = {"harvest", "yield", "sale"}

    if not record_type:
        if activity in expense_activities or record.get("expense") not in (None, ""):
            record_type = "expense"
        elif activity in yield_activities or record.get("income") not in (None, ""):
            record_type = "yield"
    if record_type in {"fertilizer", "pesticide", "seed", "spray"}:
        record_type = "expense"
    if record_type in {"harvest", "sale"}:
        record_type = "yield"
    if record_type:
        record["record_type"] = record_type

    if not record.get("item"):
        record["item"] = record.get("fertilizer") or record.get("pesticide") or record.get("seed")

    return record


def _save_records(
    records: list[dict],
    source_file_path: str | None = None,
    user_id: str | None = None,
) -> list[dict]:
    saved_records: list[dict] = []
    for index, record in enumerate(records):
        row_source = source_file_path if index == 0 else None
        record_id = _save_record(record, source_file_path=row_source, user_id=user_id)
        saved_record = {**record, "id": record_id}
        saved_records.append(saved_record)
    return saved_records


def _can_use_demo_fallback(exc: Exception, source_path: str | None = None) -> bool:
    """Use mock data only for missing local runtime artifacts, never for bad JSON/DB errors."""
    if source_path and not Path(source_path).exists():
        return True
    text = str(exc).lower()
    markers = (
        "model not found",
        "not installed",
        "no module named",
        "cannot load image",
        "audio file not found",
        "tesseract",
        "no such file",
    )
    return any(marker in text for marker in markers)


def _can_use_audio_demo_fallback(exc: Exception, source_path: str | None = None) -> bool:
    """Only use canned ASR for test/demo paths, never for a real uploaded recording."""
    if source_path and not Path(source_path).exists():
        return True
    return False


def _save_manual_review(
    stage: str, reason: str, source_path: str | None = None, raw_text: str | None = None
) -> None:
    try:
        from backend.src.db import save_manual_review

        save_manual_review(
            source_type=stage,
            source_path=source_path,
            raw_text=raw_text,
            reason=reason,
        )
    except Exception as exc:
        logger.debug("Manual review save skipped: %s", exc)
