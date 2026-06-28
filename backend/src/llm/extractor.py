"""
src/llm/extractor.py
---------------------
Phi-3 Mini GGUF inference via llama-cpp-python.
Extracts structured farm records from raw OCR / transcription text.
Includes Pydantic validation and automatic retry on malformed JSON.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import date
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field, field_validator, ValidationError

from .prompts import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)

_DEFAULT_MODEL_PATH = (
    Path(__file__).parent.parent.parent
    / "models"
    / "llm"
    / "phi-3-mini-4k-instruct.Q4_K_M.gguf"
)

_VALID_RECORD_TYPES = {"expense", "sowing", "irrigation", "yield"}
_MAX_RETRIES = 2


# ---------------------------------------------------------------------------
# Pydantic schema
# ---------------------------------------------------------------------------

class FarmRecord(BaseModel):
    record_type: str = Field(..., description="expense | sowing | irrigation | yield")
    crop: Optional[str] = None
    item: Optional[str] = None
    amount: float = 0.0
    quantity: Optional[float] = None
    unit: Optional[str] = None
    date: str = Field(default_factory=lambda: str(date.today()))
    notes: Optional[str] = None

    @field_validator("record_type")
    @classmethod
    def validate_record_type(cls, v: str) -> str:
        v = v.lower().strip()
        if v not in _VALID_RECORD_TYPES:
            raise ValueError(f"record_type must be one of {_VALID_RECORD_TYPES}, got '{v}'")
        return v

    @field_validator("amount", mode="before")
    @classmethod
    def coerce_amount(cls, v) -> float:
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0.0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_structured(text: str) -> dict:
    """
    Public API consumed by `backend.llm`.
    Returns a validated dict matching the FarmRecord schema.
    Raises ValueError if all retries are exhausted.
    """
    llm = _load_model()
    for attempt in range(1, _MAX_RETRIES + 2):
        raw_output = _infer(llm, text)
        parsed = _parse_json(raw_output)
        if parsed is None:
            logger.warning("[LLM] Attempt %d: could not parse JSON from output.", attempt)
            continue
        try:
            record = FarmRecord(**parsed)
            return record.model_dump()
        except ValidationError as exc:
            logger.warning("[LLM] Attempt %d: Pydantic validation failed: %s", attempt, exc)

    raise ValueError(
        "LLM extraction failed after all retries. "
        "Check that the model is downloaded and the input text is readable."
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_llm_instance = None  # Module-level singleton to avoid reloading the model


def _load_model():
    global _llm_instance
    if _llm_instance is not None:
        return _llm_instance

    model_path = str(_DEFAULT_MODEL_PATH)
    if not Path(model_path).exists():
        raise FileNotFoundError(
            f"Phi-3 model not found at {model_path}. "
            "Run `python scripts/download_models.py` first."
        )

    try:
        from llama_cpp import Llama  # type: ignore
    except ImportError as exc:
        raise ImportError(
            "llama-cpp-python is not installed. "
            "Run: pip install llama-cpp-python"
        ) from exc

    logger.info("[LLM] Loading Phi-3 Mini model from %s ...", model_path)
    _llm_instance = Llama(
        model_path=model_path,
        n_ctx=2048,        # Context window
        n_threads=4,       # CPU threads; tune per machine
        verbose=False,
    )
    logger.info("[LLM] Model loaded.")
    return _llm_instance


def _infer(llm, text: str) -> str:
    """Run inference using the Phi-3 chat template."""
    prompt = (
        f"<|system|>\n{SYSTEM_PROMPT}<|end|>\n"
        f"<|user|>\n{build_user_prompt(text)}<|end|>\n"
        f"<|assistant|>\n"
    )
    output = llm(
        prompt,
        max_tokens=512,
        temperature=0.0,   # Deterministic — we want structured output
        stop=["<|end|>", "<|user|>"],
    )
    return output["choices"][0]["text"].strip()


def _parse_json(text: str) -> dict | None:
    """
    Robustly extract a JSON object from model output.
    Handles markdown code fences and leading/trailing noise.
    """
    # Strip ```json ... ``` fences
    text = re.sub(r"```json\s*", "", text)
    text = re.sub(r"```", "", text)

    # Find first { ... } block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None

    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return None
