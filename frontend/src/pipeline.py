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
import traceback
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional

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
try:
    from backend.ocr import extract_text as _ocr_extract_text  # type: ignore
except Exception:  # pragma: no cover - fallback for frontend-only dev
    def _ocr_extract_text(image_path: str) -> str:
        logger.warning("OCR backend not available — using mock OCR output.")
        return (
            "Urea 2 bags - Rs 700\n"
            "Sown: Cotton, 2 acres, 14-06-2026\n"
        )

try:
    from backend.audio import transcribe as _asr_transcribe  # type: ignore
except Exception:  # pragma: no cover
    def _asr_transcribe(audio_path: str, lang: str = "te") -> str:
        logger.warning("ASR backend not available — using mock transcription.")
        return "ఈ రోజు పత్తి పంటకు యూరియా వేశాను రెండు బ్యాగులు ఏడు వందల రూపాయలు"

try:
    from backend.llm import extract_structured as _llm_extract  # type: ignore
except Exception:  # pragma: no cover
    def _llm_extract(text: str) -> dict:
        logger.warning("LLM backend not available — using mock structured extraction.")
        return {
            "record_type": "expense",
            "crop": "Cotton",
            "item": "Urea",
            "quantity": 2,
            "unit": "bags",
            "amount": 700.0,
            "date": str(date.today()),
            "notes": text[:120],
        }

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


# ---------------------------------------------------------------------------
# Validation (lightweight; full Pydantic models live in backend/llm or db)
# ---------------------------------------------------------------------------
REQUIRED_FIELDS = ["record_type", "date"]


def validate_record(record: dict) -> tuple[bool, list[str]]:
    """Basic sanity validation. Returns (is_valid, warnings)."""
    warnings = []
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
    try:
        raw_text = _ocr_extract_text(image_path)
    except Exception as exc:
        logger.error("OCR stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False, stage="ocr",
            error_message="Couldn't read text from this image. Try a clearer photo.",
        )

    return _run_llm_and_save(raw_text)


def run_audio_pipeline(audio_path: str, lang: str = "te") -> PipelineResult:
    """Voice note -> ASR -> LLM -> Validate -> DB."""
    try:
        raw_text = _asr_transcribe(audio_path, lang)
    except Exception as exc:
        logger.error("ASR stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False, stage="asr",
            error_message="Couldn't understand the voice note. Please try recording again.",
        )

    return _run_llm_and_save(raw_text)


def _run_llm_and_save(raw_text: str) -> PipelineResult:
    try:
        record = _llm_extract(raw_text)
    except Exception as exc:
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

    try:
        record_id = _db_save_record(record)
        record["id"] = record_id
    except Exception as exc:
        logger.error("DB stage failed: %s\n%s", exc, traceback.format_exc())
        return PipelineResult(
            success=False, stage="db", raw_text=raw_text, record=record,
            error_message="Couldn't save this record. It will be retried automatically.",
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
