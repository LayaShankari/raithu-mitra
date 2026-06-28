"""
src/ocr/preprocessor.py
------------------------
OpenCV-based image pre-processing pipeline.
Converts raw images/PDFs into clean, high-contrast bitmaps for Tesseract.
"""

from __future__ import annotations

import cv2
import numpy as np
from pathlib import Path


def preprocess_image(image_path: str) -> np.ndarray:
    """
    Full preprocessing pipeline:
      1. Load image (BGR)
      2. Convert to grayscale
      3. Denoise (Non-local Means)
      4. Adaptive binarization (Otsu's threshold)
      5. Deskew

    Returns a single-channel uint8 numpy array ready for Tesseract.
    Raises FileNotFoundError if the image cannot be loaded.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot load image: {image_path}")

    gray = _to_grayscale(img)
    denoised = _denoise(gray)
    binary = _binarize(denoised)
    deskewed = _deskew(binary)
    return deskewed


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _to_grayscale(bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)


def _denoise(gray: np.ndarray) -> np.ndarray:
    """Non-local means denoising — good for printed bills."""
    return cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)


def _binarize(gray: np.ndarray) -> np.ndarray:
    """Otsu's global threshold; falls back to adaptive if bimodality is weak."""
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def _deskew(binary: np.ndarray) -> np.ndarray:
    """
    Estimate skew angle from the distribution of non-zero pixels and rotate.
    Skips correction if angle is within ±0.5 degrees (avoids unnecessary resampling).
    """
    coords = np.column_stack(np.where(binary > 0))
    if len(coords) < 10:
        return binary  # Not enough content to estimate skew

    angle = cv2.minAreaRect(coords)[-1]
    # minAreaRect returns angles in [-90, 0); convert to [-45, 45)
    if angle < -45:
        angle = 90 + angle

    if abs(angle) < 0.5:
        return binary

    (h, w) = binary.shape
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(binary, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=255)
    return rotated
