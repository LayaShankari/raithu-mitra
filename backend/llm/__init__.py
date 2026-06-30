"""Public structured extraction API for the frontend integration contract."""


def extract_structured(text: str) -> dict:
    from backend.src.llm import extract_structured as _extract_structured

    return _extract_structured(text)


__all__ = ["extract_structured"]
