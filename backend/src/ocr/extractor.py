"""
src/ocr/extractor.py
---------------------
Tesseract OCR wrapper with Telugu + English language support,
confidence scoring, and an automatic retry queue for low-quality results.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import pytesseract
from PIL import Image
import numpy as np

from .preprocessor import preprocess_image

logger = logging.getLogger(__name__)

# Tesseract language string: Telugu + English
_TESS_LANG = "tel+eng"
# Page segmentation mode 6: assume a single uniform block of text
_TESS_CONFIG = "--psm 6 --oem 1"
# Minimum mean confidence score (0-100) to accept OCR output without retry
CONFIDENCE_THRESHOLD = 60


@dataclass
class OCRResult:
    text: str
    confidence: float          # Mean word-level confidence (0–100)
    retried: bool = False
    warnings: List[str] = field(default_factory=list)


def extract_text(image_path: str) -> str:
    """
    Public API consumed by `backend.ocr`.
    Returns the best extracted text string or raises on unrecoverable failure.
    """
    result = _run_ocr(image_path)
    if result.warnings:
        for w in result.warnings:
            logger.warning("[OCR] %s", w)
    return result.text


# ---------------------------------------------------------------------------
# Internal implementation
# ---------------------------------------------------------------------------

def _run_ocr(image_path: str, attempt: int = 1) -> OCRResult:
    """
    Run Tesseract on the pre-processed image.
    If confidence is below threshold on the first attempt, apply a stronger
    pre-processing pass (higher contrast, larger kernel) and retry once.
    """
    preprocessed = preprocess_image(image_path)
    pil_img = Image.fromarray(preprocessed)

    data = pytesseract.image_to_data(
        pil_img,
        lang=_TESS_LANG,
        config=_TESS_CONFIG,
        output_type=pytesseract.Output.DICT,
    )

    confidences = [int(c) for c in data["conf"] if str(c).lstrip("-").isdigit() and int(c) >= 0]
    mean_conf = sum(confidences) / len(confidences) if confidences else 0.0

    words = [
        data["text"][i]
        for i in range(len(data["text"]))
        if str(data["conf"][i]).lstrip("-").isdigit() and int(data["conf"][i]) >= 0 and data["text"][i].strip()
    ]
    text = " ".join(words).strip()

    warnings: list[str] = []
    retried = attempt > 1

    if mean_conf < CONFIDENCE_THRESHOLD and attempt == 1:
        logger.info("[OCR] Low confidence (%.1f), retrying with enhanced pre-processing.", mean_conf)
        return _run_ocr(_enhance_for_retry(image_path, preprocessed), attempt=2)

    if mean_conf < CONFIDENCE_THRESHOLD:
        warnings.append(
            f"OCR confidence is low ({mean_conf:.1f}/100). "
            "Consider re-scanning in better lighting."
        )

    if not text:
        warnings.append("No text could be extracted from this image.")

    return OCRResult(text=text, confidence=mean_conf, retried=retried, warnings=warnings)


def _enhance_for_retry(original_path: str, preprocessed: np.ndarray) -> str:
    """
    Save a contrast-enhanced version to a temp file and return its path.
    Used for the retry queue when initial confidence is too low.
    """
    import cv2, tempfile

    # CLAHE (Contrast Limited Adaptive Histogram Equalization) for retry
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(preprocessed)

    tmp = tempfile.NamedTemporaryFile(suffix="_enhanced.png", delete=False)
    cv2.imwrite(tmp.name, enhanced)
    return tmp.name
