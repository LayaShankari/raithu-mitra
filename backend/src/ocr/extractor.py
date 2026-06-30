"""
src/ocr/extractor.py
---------------------
Tesseract OCR wrapper with Telugu + English language support,
confidence scoring, and an automatic retry queue for low-quality results.
"""

from __future__ import annotations

import logging
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import pytesseract
from PIL import Image
import numpy as np

from .preprocessor import preprocess_image

logger = logging.getLogger(__name__)

# Tesseract language string: Telugu + Hindi + English
_TESS_LANG = "tel+hin+eng"
# Page segmentation mode 6: assume a single uniform block of text
_TESS_CONFIG = "--psm 6 --oem 1"
_TESS_CONFIGS = (
    "--psm 6 --oem 1",   # uniform block, good for normal forms
    "--psm 4 --oem 1",   # columns/variable text sizes
    "--psm 11 --oem 1",  # sparse text, useful for photographed bills
    "--psm 12 --oem 1",  # sparse text with orientation/script detection
)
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
    cached = _get_cached_text(image_path)
    if cached is not None:
        if _looks_like_incomplete_bill_ocr(cached):
            logger.info("[OCR] Ignoring incomplete cached bill OCR for %s", image_path)
        else:
            logger.info("[OCR] Cache hit for %s", image_path)
            return cached

    if Path(image_path).suffix.lower() == ".pdf":
        result = _run_pdf_ocr(image_path)
    else:
        result = _run_ocr(image_path)

    if result.warnings:
        for w in result.warnings:
            logger.warning("[OCR] %s", w)
        _queue_retry(image_path, result.warnings[0])

    _save_cached_text(image_path, result.text, result.confidence)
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
    candidates: list[OCRResult] = []
    for image in _ocr_image_variants(image_path):
        for config in _TESS_CONFIGS:
            data = pytesseract.image_to_data(
                image,
                lang=_TESS_LANG,
                config=config,
                output_type=pytesseract.Output.DICT,
            )
            candidates.append(_result_from_tesseract_data(data))

    result = _merge_ocr_candidates(candidates)
    mean_conf = result.confidence
    text = result.text

    warnings: list[str] = []
    retried = attempt > 1

    if mean_conf < CONFIDENCE_THRESHOLD and attempt == 1:
        logger.info("[OCR] Low confidence (%.1f), retrying with enhanced pre-processing.", mean_conf)
        preprocessed = preprocess_image(image_path)
        return _run_ocr(_enhance_for_retry(image_path, preprocessed), attempt=2)

    if mean_conf < CONFIDENCE_THRESHOLD:
        warnings.append(
            f"OCR confidence is low ({mean_conf:.1f}/100). "
            "Consider re-scanning in better lighting."
        )

    if not text:
        warnings.append("No text could be extracted from this image.")

    return OCRResult(text=text, confidence=mean_conf, retried=retried, warnings=warnings)


def _ocr_image_variants(image_path: str) -> list[Image.Image]:
    """Create OCR variants so one bad pre-processing pass does not lose table rows."""
    preprocessed = preprocess_image(image_path)
    variants = [Image.fromarray(preprocessed)]

    try:
        original = Image.open(image_path).convert("L")
    except Exception:
        return variants

    variants.append(original)

    width, height = original.size
    if width < 1800:
        scale = 1800 / max(width, 1)
        variants.append(original.resize((int(width * scale), int(height * scale))))

    return variants


def _result_from_tesseract_data(data: dict) -> OCRResult:
    confidences = [int(c) for c in data["conf"] if str(c).lstrip("-").isdigit() and int(c) >= 0]
    mean_conf = sum(confidences) / len(confidences) if confidences else 0.0
    return OCRResult(text=_data_to_text(data), confidence=mean_conf)


def _merge_ocr_candidates(candidates: list[OCRResult]) -> OCRResult:
    """Merge complementary OCR passes and keep the most bill-like lines."""
    if not candidates:
        return OCRResult(text="", confidence=0.0)

    best = max(candidates, key=lambda result: (_ocr_bill_score(result.text), result.confidence))
    seen: set[str] = set()
    merged_lines: list[str] = []

    for result in sorted(candidates, key=lambda item: _ocr_bill_score(item.text), reverse=True):
        for line in result.text.splitlines():
            normalized = re.sub(r"\W+", "", line).lower()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            merged_lines.append(line)

    merged_text = "\n".join(merged_lines).strip() or best.text
    confidence = max(result.confidence for result in candidates)
    return OCRResult(text=merged_text, confidence=confidence)


def _ocr_bill_score(text: str) -> int:
    lowered = text.lower()
    score = len(re.findall(r"\w+", text))
    score += 20 * len(re.findall(r"\b\d+\s*(?:kg|kgs|bag|bags)\b", lowered))
    score += 15 * sum(
        1
        for marker in (
            "paddy",
            "rice",
            "urea",
            "dap",
            "mop",
            "potash",
            "zinc",
            "sulphate",
            "particular",
            "amount",
        )
        if marker in lowered
    )
    return score


def _looks_like_incomplete_bill_ocr(text: str) -> bool:
    lowered = text.lower()
    bill_marker_count = sum(
        marker in lowered
        for marker in (
            "bill",
            "gst",
            "gstin",
            "sstin",
            "agro",
            "groc",
            "centre",
            "center",
            "door no",
            "main road",
            "cell",
            "fertilizer",
            "seed",
            "amount",
            "grand total",
        )
    )
    product_count = sum(
        marker in lowered
        for marker in ("paddy", "rice", "urea", "dap", "mop", "potash", "zinc", "sulphate")
    )
    return bill_marker_count >= 1 and product_count < 3


def _data_to_text(data: dict) -> str:
    """Rebuild OCR text with line breaks so bill/table rows remain parseable."""
    lines: dict[tuple[int, int, int], list[tuple[int, str]]] = {}

    def value_at(name: str, index: int, default: int = 0) -> int:
        values = data.get(name) or []
        if index >= len(values):
            return default
        return int(values[index])

    for i, word in enumerate(data["text"]):
        if not word.strip():
            continue
        conf = data["conf"][i]
        if not str(conf).lstrip("-").isdigit() or int(conf) < 0:
            continue
        key = (
            value_at("block_num", i),
            value_at("par_num", i),
            value_at("line_num", i),
        )
        lines.setdefault(key, []).append((value_at("left", i), word.strip()))

    rebuilt = []
    for key in sorted(lines):
        words = [word for _, word in sorted(lines[key], key=lambda item: item[0])]
        rebuilt.append(" ".join(words))
    return "\n".join(rebuilt).strip()


def _run_pdf_ocr(pdf_path: str) -> OCRResult:
    """Render each PDF page locally with PyMuPDF and OCR the generated images."""
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise ImportError("PyMuPDF is required for PDF OCR. Install `pymupdf`.") from exc

    doc = fitz.open(pdf_path)
    page_results: list[OCRResult] = []
    try:
        for page_index in range(doc.page_count):
            page = doc.load_page(page_index)
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            tmp = tempfile.NamedTemporaryFile(suffix=f"_page_{page_index + 1}.png", delete=False)
            tmp.close()
            pix.save(tmp.name)
            page_results.append(_run_ocr(tmp.name))
    finally:
        doc.close()

    if not page_results:
        return OCRResult(text="", confidence=0.0, warnings=["PDF has no pages."])

    text = "\n".join(result.text for result in page_results if result.text).strip()
    confidence = sum(result.confidence for result in page_results) / len(page_results)
    warnings = [warning for result in page_results for warning in result.warnings]
    if not text:
        warnings.append("No text could be extracted from this PDF.")
    return OCRResult(text=text, confidence=confidence, warnings=warnings)


def _enhance_for_retry(original_path: str, preprocessed: np.ndarray) -> str:
    """
    Save a contrast-enhanced version to a temp file and return its path.
    Used for the retry queue when initial confidence is too low.
    """
    import cv2
    import tempfile

    # CLAHE (Contrast Limited Adaptive Histogram Equalization) for retry
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(preprocessed)

    tmp = tempfile.NamedTemporaryFile(suffix="_enhanced.png", delete=False)
    cv2.imwrite(tmp.name, enhanced)
    return tmp.name


def _get_cached_text(file_path: str) -> str | None:
    try:
        from backend.src.db import get_cached_ocr, sha256_file

        return get_cached_ocr(sha256_file(file_path))
    except Exception as exc:
        logger.debug("[OCR] Cache lookup skipped: %s", exc)
        return None


def _save_cached_text(file_path: str, text: str, confidence: float) -> None:
    if not text:
        return
    try:
        from backend.src.db import save_cached_ocr, sha256_file

        save_cached_ocr(sha256_file(file_path), text, confidence)
    except Exception as exc:
        logger.debug("[OCR] Cache save skipped: %s", exc)


def _queue_retry(file_path: str, reason: str) -> None:
    try:
        from backend.src.db import add_processing_job

        media_type = "pdf" if Path(file_path).suffix.lower() == ".pdf" else "image"
        add_processing_job(file_path, media_type=media_type, last_error=reason)
    except Exception as exc:
        logger.debug("[OCR] Retry queue skipped: %s", exc)
