# 👥 Work Division — Raithu Mitra

**Team Size:** 2
**Hackathon:** CPU-First Hackathon — Local AI
**Project:** Raithu Mitra — Offline Farmer Crop Record Assistant

---

## Team Members

| Name | Role |
|---|---|
| **Laya** | Backend — AI Pipeline, Data & Models |
| **Sowjanya** | Frontend — UI, Reports & User Experience |

---

## Laya — Backend

> **Domain:** AI inference, data processing, database, and all offline-first logic.

### Responsibilities

- **OCR Pipeline** — `src/ocr/`
  - Image pre-processing with OpenCV (grayscale, denoise, binarize, deskew)
  - Tesseract OCR integration with Telugu + English language packs
  - Confidence scoring and image retry queue

- **Audio Transcription** — `src/audio/`
  - Whisper.cpp Python bindings
  - Telugu / Hindi / English language configuration
  - Audio input validation and failure queue

- **LLM Extraction** — `src/llm/`
  - Phi-3 Mini GGUF inference via llama.cpp
  - Prompt engineering for structured JSON extraction
  - Pydantic validation + retry on malformed JSON output

- **Database** — `src/db/` + `setup_db.py`
  - SQLite schema design (Farmer, Farm, Crop, Activity, Expense, Yield, Queue)
  - ORM / query helpers
  - SHA256 dedup cache for duplicate bill detection

- **Model Setup** — `scripts/download_models.py`
  - One-time model download script (Phi-3 Mini GGUF + Whisper ggml-small)

- **Unit Tests** — `tests/`
  - `test_ocr.py`, `test_audio.py`, `test_llm.py`, `test_db.py`

---

## Sowjanya — Frontend

> **Domain:** Streamlit UI, data visualization, reports, alerts, and end-to-end pipeline wiring.

### Responsibilities

- **Streamlit App** — `app.py`
  - Home screen layout and navigation
  - Image upload and camera capture widget
  - Voice recording widget (Telugu/Hindi/English selector)
  - PDF upload flow
  - Record review and manual correction form

- **Reports** — `src/reports/`
  - `expense_report.py` — crop-wise expense breakdown + PDF export
  - `yield_report.py` — yield, income, and net profit summary
  - `timeline.py` — farm activity timeline from sowing to harvest

- **Alerts Dashboard** — `src/alerts/`
  - `rule_engine.py` — offline rule engine (irrigation gap, harvest window, inactivity alerts)
  - Alert display on home screen

- **Pipeline Wiring** — `src/pipeline.py`
  - Connect OCR / ASR → LLM → Validation → DB as a single flow
  - Graceful failure handling: user-friendly error messages, no crashes

- **Integration & Offline Tests** — `tests/`
  - `test_pipeline.py` — end-to-end image → JSON → SQLite
  - `test_offline.py` — smoke test with network disabled

---

## Shared Responsibilities

| Task | Both |
|---|---|
| Phase 1 spec files (spec.md, plan.md, tasks.md) | ✅ Done |
| README.md + LICENSE | ✅ Done |
| CPU benchmark (latency + RAM per agent) | Laya runs, Sowjanya adds to README |
| Offline demo smoke test (Wi-Fi off) | Together |
| Demo script + sample input files | Together |

---

## Timeline

| Phase | What | Who | Deadline |
|---|---|---|---|
| Phase 1 | Repo + Spec-Kit + Docs | Both | Day 1 — 10 AM |
| Phase 2 | Backend AI pipeline | Laya | Day 1 — EOD |
| Phase 2 | Frontend UI + Reports | Sowjanya | Day 1 — EOD |
| Phase 3 | Integration + Offline Test | Both | Demo -2h |
| Phase 3 | Demo prep + sample inputs | Both | Demo -30m |

---

## Communication Protocol

- If **Laya** finishes the DB schema (`setup_db.py`) → immediately share the table names and column list with Sowjanya so the reports layer can be built in parallel.
- If **Sowjanya** finishes `pipeline.py` wiring → share the input/output contract with Laya for integration testing.
- If either member is **blocked > 30 minutes** → switch to the other's task list to keep momentum.