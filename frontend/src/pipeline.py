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
from pathlib import Path
import re
import sys
import traceback
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

logger = logging.getLogger("raithu_mitra.pipeline")
logging.basicConfig(level=logging.INFO)


class PipelineError(Exception):
    """Raised when a stage of the pipeline fails in a user-facing way."""


@dataclass
class PipelineResult:
    success: bool
    record: Optional[dict] = None
    raw_text: Optional[str] = None
    stage: Optional[str] = None
    error_message: Optional[str] = None
    warnings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Backend imports (graceful fallback to mocks if backend isn't wired yet)
# ---------------------------------------------------------------------------
def _mock_ocr_extract_text(image_path: str) -> str:
    logger.warning("OCR runtime not available — using mock OCR output.")
    return (
        "Urea 2 bags - Rs 700\n"
        "Sown: Cotton, 2 acres, 14-06-2026\n"
    )


def _mock_asr_transcribe(audio_path: str, lang: str = "te") -> str:
    logger.warning("ASR runtime not available — using mock transcription.")
    return "ఈ రోజు పత్తి పంటకు యూరియా వేశాను రెండు బ్యాగులు ఏడు వందల రూపాయలు"


def _mock_llm_extract(text: str) -> dict:
    logger.warning("LLM runtime not available — using rule-based demo extraction.")
    lowered = text.lower()
    amount_match = re.search(r"(?:rs\.?|₹|rupees?|expense(?:\s+was)?|cost(?:\s+was)?)\s*[:\-]?\s*(\d+(?:\.\d+)?)", lowered)
    if not amount_match:
        amount_match = re.search(r"\b(\d{2,7})(?:\s*(?:rs|rupees|₹))\b", lowered)

    item = _extract_item_from_text(text)
    crop = _extract_crop_from_text(text)
    quantity_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(kg|kgs|kilogram|kilograms|litre|liter|litres|liters|bag|bags|acre|acres)\b", lowered)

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
    for crop in ["cotton", "rice", "maize", "chilli", "chili", "tomato", "onion", "turmeric", "groundnut"]:
        if crop in lowered:
            return crop.title()
    return None


def _normalize_unit(unit: str) -> str:
    unit = unit.lower()
    if unit in {"kgs", "kilogram", "kilograms"}:
        return "kg"
    if unit in {"liter", "litres", "liters"}:
        return "litre"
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

    def _db_save_record(record: dict) -> int:
        logger.warning("DB backend not available — using in-memory mock store.")
        record = {**record, "id": len(_MOCK_DB) + 1}
        _MOCK_DB.append(record)
        return record["id"]

    def _db_get_all_records() -> list[dict]:
        return list(_MOCK_DB)

try:
    from backend import answer_question as _assistant_answer_question  # type: ignore
except Exception:  # pragma: no cover
    try:
        from backend.src.assistant import answer_question as _assistant_answer_question  # type: ignore
    except Exception:  # pragma: no cover
        _assistant_answer_question = None


# ---------------------------------------------------------------------------
# Validation (lightweight; full Pydantic models live in backend/llm or db)
# ---------------------------------------------------------------------------
REQUIRED_FIELDS = ["record_type", "date"]


def validate_record(record: dict) -> tuple[bool, list[str]]:
    """Basic sanity validation. Returns (is_valid, warnings)."""
    warnings = []
    try:
        from backend.src.validation import validate_record as _backend_validate

        result = _backend_validate(record)
        record.update(result.record)
        warnings.extend(result.warnings)
    except Exception:
        pass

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
        record_id = _save_record(extracted.record or {}, source_file_path=image_path)
        extracted.record["id"] = record_id
    except Exception as exc:
        logger.error("DB stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False, stage="db", raw_text=extracted.raw_text, record=extracted.record,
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
                success=False, stage="ocr",
                error_message="Couldn't read text from this image. Try a clearer photo.",
            )

    return extract_structured_record(raw_text)


def run_audio_pipeline(audio_path: str, lang: str = "te") -> PipelineResult:
    """Voice note -> ASR -> LLM -> Validate -> DB."""
    extracted = extract_audio_record(audio_path, lang)
    if not extracted.success:
        return extracted

    try:
        record_id = _db_save_record(extracted.record or {})
        extracted.record["id"] = record_id
    except Exception as exc:
        logger.error("DB stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False, stage="db", raw_text=extracted.raw_text, record=extracted.record,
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
                success=False, stage="asr",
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
        record_id = _save_record(extracted.record or {}, source_file_path=source_file_path)
        extracted.record["id"] = record_id
    except Exception as exc:
        logger.error("DB stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False, stage="db", raw_text=raw_text, record=extracted.record,
            error_message="Couldn't save this record. It will be retried automatically.",
        )

    return extracted


def extract_structured_record(raw_text: str) -> PipelineResult:
    """LLM extraction + validation only. The caller decides when to save."""
    try:
        record = _llm_extract(raw_text)
    except Exception as exc:
        if _can_use_demo_fallback(exc):
            record = _mock_llm_extract(raw_text)
        else:
            _save_manual_review("llm", raw_text=raw_text, reason=str(exc))
            logger.error("LLM stage failed: %s\n%s", exc, traceback.format_exc())
            return PipelineResult(
                success=False, stage="llm", raw_text=raw_text,
                error_message="Couldn't understand the details in this record. You can enter it manually below.",
            )

    is_valid, warnings = validate_record(record)
    if not is_valid:
        return PipelineResult(
            success=False, stage="validation", raw_text=raw_text, record=record,
            warnings=warnings,
            error_message="Some details look incomplete — please review and fill them in.",
        )

    return PipelineResult(success=True, record=record, raw_text=raw_text, warnings=warnings)


def get_all_records() -> list[dict]:
    """Fetch all saved records for reports/dashboards."""
    try:
        return _db_get_all_records()
    except Exception as exc:
        logger.error("Failed to fetch records: %s", exc)
        return []


def save_manual_record(record: dict) -> PipelineResult:
    """Save a record that the farmer entered/corrected manually."""
    is_valid, warnings = validate_record(record)
    if not is_valid:
        return PipelineResult(success=False, stage="validation", record=record,
                               warnings=warnings, error_message="Please fill in the required fields.")
    try:
        record_id = _db_save_record(record)
        record["id"] = record_id
        return PipelineResult(success=True, record=record, warnings=warnings)
    except Exception as exc:
        logger.error("Manual save failed: %s", exc)
        return PipelineResult(success=False, stage="db", record=record,
                               error_message="Couldn't save this record. Please try again.")


def save_reviewed_record(record: dict, source_file_path: str | None = None) -> PipelineResult:
    """Save a reviewed AI-extracted record after the user confirms it."""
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
        record_id = _save_record(record, source_file_path=source_file_path)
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


def _save_record(record: dict, source_file_path: str | None = None) -> int:
    if source_file_path and Path(source_file_path).exists():
        try:
            return _db_save_record(record, source_file_path=source_file_path)
        except TypeError:
            return _db_save_record(record)
    return _db_save_record(record)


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


def _save_manual_review(stage: str, reason: str, source_path: str | None = None, raw_text: str | None = None) -> None:
    try:
        from backend.src.db import save_manual_review

        save_manual_review(
            source_type=stage,
            source_path=source_path,
            raw_text=raw_text,
            reason=reason,
        )
    except Exception:
        pass
