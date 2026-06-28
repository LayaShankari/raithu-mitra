# 🌾 Raithu Mitra — Offline Farmer Crop Record Assistant

> **CPU-First Hackathon Submission** | Offline-First · CPU-Optimized · Unstructured → Structured Data

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Spec-Kit Score](https://img.shields.io/badge/Spec--Kit-100%25-green)](.specify/)
[![Offline First](https://img.shields.io/badge/Offline-First-brightgreen)]()
[![CPU Only](https://img.shields.io/badge/CPU-Only%20%E2%80%94%20No%20GPU-orange)]()

---

## What It Does

Raithu Mitra ("Farmer's Friend" in Telugu) converts unstructured farmer records into clean, structured farm data — entirely on-device, with no internet connection required.

**Input:** Photos of handwritten notebooks, fertilizer bills, seed receipts, voice notes in Telugu/Hindi
**Output:** Structured SQLite records → expense reports, yield summaries, farm timelines, offline alerts

---

## The Problem

Farmers in rural Telangana maintain records in:
- Paper notebooks and handwritten diaries
- Printed fertilizer/seed/pesticide bills
- Voice notes in Telugu or Hindi

These records get lost or damaged. Without structured data, farmers can't track expenses, measure yield, or apply for government subsidies and loans.

**Raithu Mitra digitizes all of it — offline, on CPU.**

---

## Team

| Member | Domain | Folder |
|---|---|---|
| **Sowjanya** | Frontend — Streamlit UI, data visualization, reports, alerts dashboard, pipeline wiring | [`frontend/`](frontend/) |
| **Laya** | Backend — OCR, audio transcription, LLM extraction, database, model setup | [`backend/`](backend/) |

The project is split into two independently runnable folders so each side can build, test, and demo without blocking on the other. The frontend ships with realistic mock data and automatically switches to live backend output once `backend/` is present — no code changes needed on either side.

---

## Processing Pipeline

```
Farmer Input (Image / PDF / Audio)
        │
        ▼
  Tesseract OCR  ──────── for images & PDFs        ┐
  Whisper.cpp    ──────── for audio (Telugu/Hindi/English)  │  backend/
        │                                                    │
        ▼                                                    │
  Phi-3 Mini GGUF (via llama.cpp)                             │
  Extracts structured JSON                                   │
        │                                                    │
        ▼                                                    │
  Pydantic Validation + Rule-based Dedup                      ┘
        │
        ▼
  SQLite Local Database
        │
        ▼
  Expense Reports · Yield Reports · Timeline · Offline Alerts   ┐  frontend/
                                                                  ┘
```

---

## Tech Stack

| Component | Technology | Why | Owner |
|---|---|---|---|
| OCR | Tesseract 5.x + OpenCV | Best CPU OCR; Telugu language pack available | Backend |
| ASR | Whisper.cpp `ggml-small` | Runs on CPU; strong multilingual support | Backend |
| LLM | Phi-3 Mini 4K Q4_K_M | Best accuracy/speed ratio for structured extraction on CPU | Backend |
| Inference | llama.cpp | CPU-optimized GGUF inference | Backend |
| Database | SQLite | Zero-config, no server, ships with Python | Backend |
| Validation | Pydantic | Schema enforcement + retry on malformed JSON | Backend |
| Backend API | FastAPI | Lightweight, async-ready | Backend |
| Frontend | Streamlit | Fast to build; works in browser without internet | Frontend |
| PDF | PyMuPDF | Fast, no Java required; also used for PDF report export | Both |
| Charts | Plotly | Offline-capable visualization | Frontend |

**Model declared:** `Phi-3-mini-4k-instruct-q4.gguf` via `llama.cpp`
**Runtime declared:** `llama.cpp`, `Whisper.cpp`, `Tesseract OCR`

---

## Hackathon Compliance

| Rule | Status | Evidence |
|---|---|---|
| CPU-first — no GPU/CUDA | ✅ | llama.cpp CPU-only config; no `torch.cuda` anywhere |
| Model + runtime declared | ✅ | Phi-3 Mini Q4 + llama.cpp (see above) |
| Offline-first — no cloud calls | ✅ | Demo with Wi-Fi off; `tcpdump` shows 0 outbound connections; `frontend/tests/test_offline.py` blocks sockets in CI |
| FOSS LICENSE — strong copyleft | ✅ | GPL-3.0 (`LICENSE` file in root) |
| Spec-Kit complete | ✅ | `.specify/` + `specs/raithu-mitra/` with spec, plan, tasks |

---

## Quick Start

### Run everything

```bash
# 1. Clone
git clone https://gitlab.com/your-team/raithu-mitra.git
cd raithu-mitra

# 2. Install system deps (Ubuntu)
sudo apt install tesseract-ocr tesseract-ocr-tel tesseract-ocr-hin

# 3. Backend setup
cd backend
pip install -r requirements.txt
python scripts/download_models.py   # one-time, ~3GB, needs internet
python setup_db.py
cd ..

# 4. Frontend setup
cd frontend
pip install -r requirements.txt
streamlit run app.py                # no internet needed from here
```

### Run just the frontend (UI/demo work, no backend needed yet)

```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

The frontend auto-detects whether `backend/` is importable. If it isn't yet, it transparently falls back to realistic mock OCR/ASR/LLM/DB output, so UI work is never blocked.

### Run just the backend (model/pipeline work, no UI needed)

```bash
cd backend
pip install -r requirements.txt
python scripts/download_models.py
python setup_db.py
pytest tests/ -v
```

---

## Project Structure

```
raithu-mitra/
├── LICENSE                          # GPL-3.0
├── README.md
│
├── .specify/                        # Spec-Kit
│   ├── memory/
│   │   └── constitution.md         # Project identity & principles
│   └── templates/
│       ├── spec-template.md
│       ├── plan-template.md
│       └── tasks-template.md
│
├── specs/
│   └── raithu-mitra/
│       ├── spec.md                  # What we build & acceptance criteria
│       ├── plan.md                  # How we build it & work division
│       └── tasks.md                 # GitLab issues tracker
│
├── frontend/                        # Owner: Sowjanya
│   ├── app.py                        # Streamlit entry point
│   ├── requirements.txt
│   ├── .streamlit/config.toml        # Theme + fonts
│   ├── src/
│   │   ├── theme.py                  # Fonts, colors, CSS, chart styling
│   │   ├── pipeline.py               # OCR/ASR → LLM → Validation → DB orchestrator
│   │   ├── reports/
│   │   │   ├── expense_report.py     # Crop-wise expense breakdown + PDF export
│   │   │   ├── yield_report.py       # Yield, income, net profit summary
│   │   │   └── timeline.py           # Farm activity timeline
│   │   └── alerts/
│   │       └── rule_engine.py        # Offline rule engine (irrigation/harvest/inactivity)
│   └── tests/
│       ├── test_pipeline.py          # End-to-end image → JSON → SQLite
│       └── test_offline.py           # Network-disabled smoke test
│
├── backend/                          # Owner: Laya
│   ├── requirements.txt
│   ├── setup_db.py
│   ├── scripts/
│   │   └── download_models.py        # One-time model download (Phi-3 + Whisper)
│   ├── models/                       # GGUF + Whisper models (not in git)
│   │   ├── llm/
│   │   └── whisper/
│   ├── src/
│   │   ├── ocr/                      # OpenCV pre-processing + Tesseract integration
│   │   ├── audio/                    # Whisper.cpp bindings (Telugu/Hindi/English)
│   │   ├── llm/                      # Phi-3 inference, prompts, Pydantic validation
│   │   └── db/                       # SQLite schema, ORM helpers, SHA256 dedup cache
│   └── tests/
│       ├── test_ocr.py
│       ├── test_audio.py
│       ├── test_llm.py
│       └── test_db.py
│
└── data/
    └── test_samples/                 # Sample bills, audio, notebooks
```

---

## Integration Contract

The frontend (`frontend/src/pipeline.py`) calls four functions that the backend must expose. This is the only contract between the two folders:

```python
# backend/ocr
extract_text(image_path: str) -> str

# backend/audio
transcribe(audio_path: str, lang: str) -> str

# backend/llm
extract_structured(text: str) -> dict

# backend/db
save_record(record: dict) -> int          # returns new record id
get_all_records() -> list[dict]
```

As long as these signatures hold, frontend and backend can be developed, tested, and demoed independently.

---

## License

GNU General Public License v3.0 — see [LICENSE](LICENSE).