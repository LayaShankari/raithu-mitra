"""Tests for the offline farmer-facing assistant."""

from __future__ import annotations

from backend.src.assistant import answer_question, detect_language, identify_product


def test_detects_supported_languages():
    assert detect_language("What is urea fertilizer?") == "en"
    assert detect_language("యూరియా ఎరువు ఏమిటి?") == "te"
    assert detect_language("यूरिया खाद क्या है?") == "hi"


def test_english_product_answer_uses_required_structure():
    answer = answer_question("What is urea fertilizer?")

    assert "1. Product Name: Urea" in answer
    assert "2. What is it?:" in answer
    assert "7. Safety Precautions:" in answer
    assert "8. Important Notes:" in answer
    assert "local recommendations" in answer


def test_telugu_question_returns_telugu_scope_response():
    answer = answer_question("నాకు సినిమా టికెట్ ధర చెప్పు")

    assert answer == "నేను రైతు మిత్ర AI. నేను వ్యవసాయానికి సంబంధించిన ప్రశ్నలకు మాత్రమే సమాధానం ఇవ్వగలను."


def test_hindi_product_answer_does_not_mix_english_labels():
    answer = answer_question("डीएपी खाद क्या है?")

    assert "1. उत्पाद का नाम: डीएपी" in answer
    assert "Product Name" not in answer
    assert "लेबल" in answer


def test_unknown_product_is_not_invented():
    answer = answer_question("What are the uses of SuperMagic-999 pesticide?")

    assert "do not have reliable offline information" in answer
    assert "product label" in answer


def test_unrelated_english_question_is_refused():
    answer = answer_question("Who won the cricket match today?")

    assert answer == "I am RaithuMitra AI. I can only answer agriculture-related questions."


def test_identifies_local_product_aliases():
    assert identify_product("వేప నూనె ఎలా వాడాలి?") == "neem_oil"
    assert identify_product("एमामेक्टिन कीटनाशक") == "emamectin_benzoate"
