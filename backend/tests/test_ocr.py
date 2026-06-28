"""
tests/test_ocr.py
------------------
Unit tests for the OCR pipeline (preprocessor + extractor).
Uses mocked pytesseract so no Tesseract installation is required in CI.
"""

from __future__ import annotations

import numpy as np
import pytest
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Preprocessor tests
# ---------------------------------------------------------------------------

class TestPreprocessor:
    def test_grayscale_reduces_channels(self, tmp_path):
        """RGB image should come out as single-channel after preprocessing."""
        import cv2
        from src.ocr.preprocessor import preprocess_image

        img_path = tmp_path / "bill.png"
        # Create a 100x100 white RGB image
        cv2.imwrite(str(img_path), np.ones((100, 100, 3), dtype=np.uint8) * 200)

        result = preprocess_image(str(img_path))
        assert result.ndim == 2, "Expected single-channel (grayscale) output"

    def test_missing_file_raises(self):
        from src.ocr.preprocessor import preprocess_image

        with pytest.raises(FileNotFoundError):
            preprocess_image("/nonexistent/image.png")

    def test_deskew_near_zero_angle_unchanged(self, tmp_path):
        """Images with < 0.5 degree skew should not be rotated."""
        import cv2
        from src.ocr.preprocessor import _deskew

        # Straight horizontal lines → near-zero skew
        img = np.zeros((100, 300), dtype=np.uint8)
        img[20, :] = 255
        img[60, :] = 255

        result = _deskew(img)
        assert result.shape == img.shape


# ---------------------------------------------------------------------------
# Extractor tests
# ---------------------------------------------------------------------------

MOCK_TESS_DATA = {
    "conf": ["90", "85", "78", "-1", "92"],
    "text": ["DAP", "Fertilizer", "50kg", "", "₹1200"],
}


class TestExtractor:
    @patch("src.ocr.extractor.pytesseract.image_to_data", return_value=MOCK_TESS_DATA)
    @patch("src.ocr.extractor.preprocess_image")
    def test_extract_text_returns_string(self, mock_pre, mock_tess, tmp_path):
        from src.ocr.extractor import extract_text

        mock_pre.return_value = np.zeros((100, 100), dtype=np.uint8)
        result = extract_text(str(tmp_path / "fake.png"))
        assert isinstance(result, str)
        assert "DAP" in result

    @patch("src.ocr.extractor.pytesseract.image_to_data", return_value=MOCK_TESS_DATA)
    @patch("src.ocr.extractor.preprocess_image")
    def test_high_confidence_no_retry(self, mock_pre, mock_tess, tmp_path):
        from src.ocr.extractor import _run_ocr

        mock_pre.return_value = np.zeros((100, 100), dtype=np.uint8)
        result = _run_ocr(str(tmp_path / "fake.png"))
        assert result.retried is False

    @patch(
        "src.ocr.extractor.pytesseract.image_to_data",
        return_value={**MOCK_TESS_DATA, "conf": ["20", "15", "18", "-1", "22"]},
    )
    @patch("src.ocr.extractor.preprocess_image")
    @patch("src.ocr.extractor._enhance_for_retry", return_value="/tmp/enhanced.png")
    def test_low_confidence_triggers_retry(self, mock_enhance, mock_pre, mock_tess, tmp_path):
        from src.ocr.extractor import _run_ocr, CONFIDENCE_THRESHOLD

        mock_pre.return_value = np.zeros((100, 100), dtype=np.uint8)
        result = _run_ocr(str(tmp_path / "fake.png"))
        # retry was triggered
        mock_enhance.assert_called_once()

    def test_empty_image_produces_warning(self, tmp_path):
        import cv2
        from src.ocr.extractor import extract_text, _run_ocr

        # Create blank image
        img_path = tmp_path / "blank.png"
        cv2.imwrite(str(img_path), np.ones((50, 50, 3), dtype=np.uint8) * 255)

        with patch("src.ocr.extractor.pytesseract.image_to_data") as mock_tess:
            mock_tess.return_value = {"conf": [], "text": []}
            result = _run_ocr(str(img_path))
        assert any("No text" in w for w in result.warnings)
