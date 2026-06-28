"""
tests/test_audio.py
--------------------
Unit tests for audio transcription pipeline.
Whisper model loading is mocked — no GPU / model files needed in CI.
"""

from __future__ import annotations

import os
import wave
import struct
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


def _make_wav(path: Path, duration_s: float = 1.0, sample_rate: int = 16000) -> str:
    """Create a minimal valid WAV file for testing."""
    n_samples = int(duration_s * sample_rate)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack(f"<{n_samples}h", *([0] * n_samples)))
    return str(path)


# ---------------------------------------------------------------------------
# Input validation tests
# ---------------------------------------------------------------------------

class TestValidation:
    def test_missing_file_raises(self):
        from src.audio.transcriber import transcribe

        with pytest.raises(FileNotFoundError):
            transcribe("/no/such/file.wav", lang="te")

    def test_unsupported_lang_raises(self, tmp_path):
        from src.audio.transcriber import transcribe

        wav = _make_wav(tmp_path / "audio.wav")
        with pytest.raises(ValueError, match="Unsupported language"):
            transcribe(wav, lang="fr")

    def test_empty_file_raises(self, tmp_path):
        from src.audio.transcriber import _validate_input

        empty = tmp_path / "empty.wav"
        empty.write_bytes(b"")
        with pytest.raises(ValueError, match="empty"):
            _validate_input(str(empty), "te")


# ---------------------------------------------------------------------------
# Transcription tests (Whisper mocked)
# ---------------------------------------------------------------------------

class MockSegment:
    def __init__(self, text: str):
        self.text = text


class TestTranscription:
    @patch("src.audio.transcriber._DEFAULT_MODEL_PATH", new_callable=lambda: property(lambda self: Path("/fake/model.bin")))
    def test_model_not_found_raises(self, tmp_path):
        from src.audio.transcriber import transcribe

        wav = _make_wav(tmp_path / "audio.wav")
        with patch("src.audio.transcriber.Path.exists", return_value=False):
            with pytest.raises(FileNotFoundError, match="Whisper model not found"):
                transcribe(wav, lang="te")

    def test_transcribe_returns_text(self, tmp_path):
        from src.audio import transcribe

        wav = _make_wav(tmp_path / "audio.wav")
        mock_model = MagicMock()
        mock_model.transcribe.return_value = [
            MockSegment("పొలంలో DAP ఎరువు వేశాను"),
            MockSegment("ఐదు బస్తాలు"),
        ]

        with patch("src.audio.transcriber.Path.exists", return_value=True), \
             patch("src.audio.transcriber.Model", return_value=mock_model):
            result = transcribe(wav, lang="te")

        assert "DAP" in result
        assert isinstance(result, str)

    def test_empty_transcription_produces_warning(self, tmp_path):
        from src.audio.transcriber import _transcribe_internal

        wav = _make_wav(tmp_path / "silent.wav")
        mock_model = MagicMock()
        mock_model.transcribe.return_value = []

        with patch("src.audio.transcriber.Path.exists", return_value=True), \
             patch("src.audio.transcriber.Model", return_value=mock_model):
            result = _transcribe_internal(wav, "te")

        assert any("No speech" in w for w in result.warnings)
        assert result.text == ""

    def test_all_supported_languages(self, tmp_path):
        from src.audio.transcriber import SUPPORTED_LANGS, _validate_input

        wav = _make_wav(tmp_path / "audio.wav")
        for lang in SUPPORTED_LANGS:
            _validate_input(wav, lang)  # Should not raise
