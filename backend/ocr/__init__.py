"""Public OCR API for the frontend integration contract.

Imports are lazy so the Streamlit app can launch even before system OCR
dependencies are installed.
"""


def extract_text(image_path: str) -> str:
    from backend.src.ocr import extract_text as _extract_text

    return _extract_text(image_path)


__all__ = ["extract_text"]
