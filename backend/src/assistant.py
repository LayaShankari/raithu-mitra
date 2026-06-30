"""Offline farmer-facing agricultural assistant.

The editable assistant knowledge lives in `data/assistant/`. This module keeps
the behavior rules: language detection, agriculture-only scope, product lookup,
and farmer-safe answer formatting.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any


SUPPORTED_LANGUAGES = {"en", "te", "hi"}
REQUIRED_PRODUCT_FIELDS = (
    "name",
    "what",
    "uses",
    "crops",
    "timing",
    "benefits",
    "safety",
    "notes",
)
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "assistant"


@dataclass(frozen=True)
class AssistantData:
    products: dict[str, dict[str, dict[str, str]]]
    aliases: dict[str, list[str]]
    keywords: dict[str, set[str]]
    responses: dict[str, dict[str, str]]


def answer_question(question: str) -> str:
    """Return a farmer-friendly offline answer in the detected language."""
    data = load_assistant_data()
    language = detect_language(question)
    if not is_agriculture_related(question, language):
        return data.responses["non_agri"][language]

    product_key = identify_product(question)
    product_requested = _looks_like_product_question(question, language)
    if product_key:
        return format_product_answer(data.products[product_key], language)
    if product_requested:
        return data.responses["unknown_product"][language]
    return data.responses["general_advice"][language]


@lru_cache(maxsize=1)
def load_assistant_data() -> AssistantData:
    """Load assistant data from JSON files under `data/assistant/`."""
    products = _read_json("products.json")
    aliases = _read_json("aliases.json")
    raw_keywords = _read_json("keywords.json")
    responses = _read_json("responses.json")

    _validate_products(products)
    _validate_language_map(raw_keywords, "keywords.json")
    for response_key in ("non_agri", "unknown_product", "general_advice"):
        if response_key not in responses:
            raise ValueError(f"responses.json missing '{response_key}'")
        _validate_language_map(responses[response_key], f"responses.json:{response_key}")

    return AssistantData(
        products=products,
        aliases={key: list(value) for key, value in aliases.items()},
        keywords={key: set(value) for key, value in raw_keywords.items()},
        responses=responses,
    )


def detect_language(text: str) -> str:
    """Detect English, Telugu, or Hindi using script ranges."""
    if re.search(r"[\u0C00-\u0C7F]", text):
        return "te"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    return "en"


def is_agriculture_related(text: str, language: str | None = None) -> bool:
    data = load_assistant_data()
    language = language if language in SUPPORTED_LANGUAGES else detect_language(text)
    lowered = text.lower()
    keywords = data.keywords[language] | data.keywords["en"]
    return any(keyword.lower() in lowered for keyword in keywords)


def identify_product(text: str) -> str | None:
    data = load_assistant_data()
    normalized = _normalize_text(text)
    for product_key, aliases in data.aliases.items():
        if any(_normalize_text(alias) in normalized for alias in aliases):
            if product_key in data.products:
                return product_key
    return None


def format_product_answer(product: dict[str, dict[str, str]], language: str) -> str:
    labels = {
        "en": (
            "Product Name",
            "What is it?",
            "Main Uses",
            "Suitable Crops",
            "Best Time to Apply",
            "Benefits",
            "Safety Precautions",
            "Important Notes",
        ),
        "te": (
            "ఉత్పత్తి పేరు",
            "ఇది ఏమిటి?",
            "ప్రధాన ఉపయోగాలు",
            "అనుకూలమైన పంటలు",
            "వాడడానికి ఉత్తమ సమయం",
            "ప్రయోజనాలు",
            "భద్రతా జాగ్రత్తలు",
            "ముఖ్యమైన గమనికలు",
        ),
        "hi": (
            "उत्पाद का नाम",
            "यह क्या है?",
            "मुख्य उपयोग",
            "उपयुक्त फसलें",
            "लगाने का सही समय",
            "लाभ",
            "सुरक्षा सावधानियां",
            "महत्वपूर्ण बातें",
        ),
    }[language]
    values = tuple(product[field][language] for field in REQUIRED_PRODUCT_FIELDS)
    return "\n".join(
        f"{index}. {label}: {value}" for index, (label, value) in enumerate(zip(labels, values), 1)
    )


def _looks_like_product_question(text: str, language: str) -> bool:
    lowered = text.lower()
    markers = {
        "en": (
            "what is",
            "uses",
            "benefits",
            "fertilizer",
            "pesticide",
            "fungicide",
            "herbicide",
            "insecticide",
        ),
        "te": ("ఏమిటి", "ఉపయోగ", "ప్రయోజన", "ఎరువు", "పురుగుమందు", "శిలీంద్ర", "కలుపు"),
        "hi": ("क्या", "उपयोग", "लाभ", "खाद", "उर्वरक", "कीटनाशक", "फफूंदनाशक", "खरपतवार"),
    }
    return any(marker in lowered for marker in markers[language])


def _read_json(filename: str) -> Any:
    path = DATA_DIR / filename
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _validate_products(products: Any) -> None:
    if not isinstance(products, dict) or not products:
        raise ValueError("products.json must contain at least one product")
    for product_key, product in products.items():
        if not isinstance(product, dict):
            raise ValueError(f"Product '{product_key}' must be an object")
        for field in REQUIRED_PRODUCT_FIELDS:
            if field not in product:
                raise ValueError(f"Product '{product_key}' missing '{field}'")
            _validate_language_map(product[field], f"products.json:{product_key}.{field}")


def _validate_language_map(value: Any, label: str) -> None:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    missing = SUPPORTED_LANGUAGES - set(value)
    if missing:
        raise ValueError(f"{label} missing languages: {', '.join(sorted(missing))}")


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip()
