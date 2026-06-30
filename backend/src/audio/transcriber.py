"""
src/audio/transcriber.py
-------------------------
Whisper.cpp (via pywhispercpp) offline audio transcription.
Supports Telugu (te), Hindi (hi), and English (en).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

logger = logging.getLogger(__name__)

try:  # Kept at module scope so tests and offline packaging can patch it.
    from pywhispercpp.model import Model  # type: ignore
except Exception:  # pragma: no cover - handled with a clear runtime error below
    Model = None  # type: ignore[assignment]

# Path to the Whisper GGML model downloaded by scripts/download_models.py
_DEFAULT_MODEL_PATH = Path(__file__).parent.parent.parent / "models" / "whisper" / "ggml-small.bin"

# Supported language codes
SUPPORTED_LANGS = {"te", "hi", "en"}

# Minimum audio duration in seconds to attempt transcription
MIN_AUDIO_SECONDS = 0.5


@dataclass
class TranscriptionResult:
    text: str
    language: str
    warnings: List[str] = field(default_factory=list)


def transcribe(audio_path: str, lang: str = "te") -> str:
    """
    Public API consumed by `backend.audio`.
    Returns the transcribed text string.

    Parameters
    ----------
    audio_path : str
        Path to a WAV/MP3/M4A audio file.
    lang : str
        BCP-47 language code: 'te' (Telugu), 'hi' (Hindi), 'en' (English).
    """
    try:
        result = _transcribe_internal(audio_path, lang)
    except Exception as exc:
        _queue_retry(audio_path, lang, str(exc))
        raise
    for w in result.warnings:
        logger.warning("[Audio] %s", w)
    return result.text


# ---------------------------------------------------------------------------
# Internal implementation
# ---------------------------------------------------------------------------


def _transcribe_internal(audio_path: str, lang: str) -> TranscriptionResult:
    _validate_input(audio_path, lang)

    model_path = str(_DEFAULT_MODEL_PATH)
    if not Path(model_path).exists():
        raise FileNotFoundError(
            f"Whisper model not found at {model_path}. "
            "Run `python scripts/download_models.py` first."
        )

    if Model is None:
        raise ImportError(
            "pywhispercpp is not installed. Run `pip install pywhispercpp` (CPU build)."
        )

    model = Model(model_path, print_realtime=False, print_progress=False)

    # pywhispercpp accepts WAV natively; convert if needed
    wav_path = _ensure_wav(audio_path)

    segments = model.transcribe(wav_path, language=lang)
    text = " ".join(seg.text.strip() for seg in segments).strip()

    warnings: list[str] = []
    if not text:
        warnings.append("No speech detected in the audio file.")

    return TranscriptionResult(text=text, language=lang, warnings=warnings)


def _validate_input(audio_path: str, lang: str) -> None:
    if not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    if lang not in SUPPORTED_LANGS:
        raise ValueError(f"Unsupported language '{lang}'. Choose from {SUPPORTED_LANGS}.")
    size = os.path.getsize(audio_path)
    if size == 0:
        raise ValueError("Audio file is empty.")


def _ensure_wav(audio_path: str) -> str:
    """
    Convert MP3/M4A to WAV using ffmpeg if available.
    If the file is already WAV, return it unchanged.
    Falls back gracefully if ffmpeg is absent.
    """
    path = Path(audio_path)
    if path.suffix.lower() == ".wav":
        return audio_path

    import tempfile
    import subprocess  # nosec B404
    import shutil

    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        logger.warning(
            "ffmpeg not found — passing %s directly to Whisper. "
            "Install ffmpeg for best results with MP3/M4A files.",
            path.suffix,
        )
        return audio_path

    out_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    subprocess.run(  # nosec B603
        [
            ffmpeg_path,
            "-y",
            "-i",
            audio_path,
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "wav",
            out_wav.name,
        ],
        check=True,
        capture_output=True,
    )
    return out_wav.name


def _queue_retry(audio_path: str, lang: str, reason: str) -> None:
    try:
        from backend.src.db import add_processing_job

        add_processing_job(audio_path, media_type="audio", lang=lang, last_error=reason)
    except Exception as exc:
        logger.debug("[Audio] Retry queue skipped: %s", exc)
