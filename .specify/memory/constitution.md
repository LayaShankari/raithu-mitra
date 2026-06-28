# 📜 Constitution — Raithu Mitra

## Project Identity

**Name:** Raithu Mitra (రైతు మిత్ర — "Farmer's Friend")
**Hackathon:** CPU-First Hackathon — Local AI
**Track:** Offline-First · CPU-Optimized · Unstructured → Structured Data
**Submission Phase:** Phase 1 — Plan & Spec

---

## Mission Statement

Raithu Mitra converts unstructured farmer records — handwritten notebooks, printed bills, voice notes in Telugu/Hindi — into clean, structured farm data. Everything runs locally on CPU. No internet. No cloud. No GPU required.

---

## Core Principles

1. **Offline is not a feature — it is a requirement.** The app must work in a fully air-gapped environment.
2. **CPU-first always.** All inference via llama.cpp / Whisper.cpp / Tesseract. No CUDA. No GPU.
3. **Farmer-first UX.** Every UI decision must consider low-literacy, low-tech users in rural Telangana.
4. **Structured output is the product.** Raw OCR/audio is a means; clean JSON in SQLite is the goal.
5. **Graceful failure over crashes.** Queue, cache, retry — never lose a farmer's data.

---

## Tech Stack (Locked)

| Layer | Technology |
|---|---|
| OCR | Tesseract OCR + OpenCV |
| ASR | Whisper.cpp (ggml-small) |
| LLM | Phi-3 Mini 4K Instruct Q4_K_M via llama.cpp |
| DB | SQLite |
| Backend | FastAPI |
| Frontend | Streamlit |
| PDF | PyMuPDF |
| Charts | Plotly |

---

## Non-Negotiables

- No calls to OpenAI, Anthropic, Google, or any external inference API
- All model files stored locally in `models/`
- LICENSE must be strong copyleft (GPL-3.0)
- Demo must run with Wi-Fi turned off

---

## Team

| Handle | Domain |
|---|---|
| @member1 | AI + Data — OCR · ASR · LLM inference · SQLite |
| @member2 | UI + Insights — Streamlit · Reports · Alerts · Pipeline |

---

## Glossary

| Term | Meaning |
|---|---|
| GGUF | Quantized model format used by llama.cpp |
| SLM | Small Language Model (< 4B parameters) |
| OCR | Optical Character Recognition |
| ASR | Automatic Speech Recognition |
| Raithu | Telugu word for "Farmer" |