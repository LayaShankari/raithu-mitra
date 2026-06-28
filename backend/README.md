# Raithu Mitra — Backend

> Owner: **Laya** — AI inference, data processing, database, and all offline-first logic.

Fully **CPU-only** and **air-gapped**. Zero outbound network calls at runtime.

---

## Folder structure

```
backend/
├── src/
│   ├── ocr/
│   │   ├── __init__.py          # Public: extract_text(image_path) -> str
│   │   ├── preprocessor.py      # OpenCV: grayscale → denoise → binarize → deskew
│   │   └── extractor.py         # Tesseract (tel+eng) + confidence scoring + retry
│   ├── audio/
│   │   ├── __init__.py          # Public: transcribe(audio_path, lang) -> str
│   │   └── transcriber.py       # Whisper.cpp via pywhispercpp (te/hi/en)
│   ├── llm/
│   │   ├── __init__.py          # Public: extract_structured(text) -> dict
│   │   ├── prompts.py           # System + user prompt templates
│   │   └── extractor.py         # Phi-3 Mini GGUF via llama-cpp + Pydantic validation
│   └── db/
│       ├── __init__.py          # Public: save_record(record) -> int, get_all_records() -> list
│       ├── schema.py            # SQLite DDL (Farmer, Farm, Crop, Activity, Expense, Yield, Queue)
│       └── store.py             # Query helpers + SHA-256 dedup cache
├── scripts/
│   └── download_models.py       # One-time: downloads Phi-3 Mini GGUF + Whisper ggml-small
├── setup_db.py                  # One-time: creates SQLite schema
├── requirements.txt
└── tests/
    ├── test_ocr.py
    ├── test_audio.py
    ├── test_llm.py
    └── test_db.py
```

---

## First-time setup

```bash
cd backend

# 1. Install Python deps
pip install -r requirements.txt

# 2. Download AI models (~2.7 GB total, one-time)
python scripts/download_models.py

# 3. Initialise the SQLite database
python setup_db.py
```

### Tesseract (OCR)

Tesseract must be installed separately with the Telugu language pack:

```bash
# Ubuntu / Debian
sudo apt install tesseract-ocr tesseract-ocr-tel

# macOS
brew install tesseract
# Then download the Telugu traineddata to /usr/local/share/tessdata/
```

### ffmpeg (audio conversion, optional)

Required only if farmers upload MP3 or M4A files. WAV files work without it.

```bash
sudo apt install ffmpeg   # Ubuntu
brew install ffmpeg       # macOS
```

---

## Run tests

```bash
cd backend
pytest tests/ -v
```

Tests mock all heavy dependencies (Tesseract, Whisper, Phi-3, SQLite path) —
no model files or GPU needed in CI.

---

## Public API surface (consumed by `frontend/src/pipeline.py`)

| Module | Function | Signature |
|--------|----------|-----------|
| `backend.ocr` | `extract_text` | `(image_path: str) -> str` |
| `backend.audio` | `transcribe` | `(audio_path: str, lang: str) -> str` |
| `backend.llm` | `extract_structured` | `(text: str) -> dict` |
| `backend.db` | `save_record` | `(record: dict) -> int` |
| `backend.db` | `get_all_records` | `() -> list[dict]` |

The frontend auto-detects these when the `backend/` package is present alongside `frontend/`.
