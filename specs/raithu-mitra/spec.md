# 📋 Spec — Raithu Mitra: Offline Farm Record Digitization

## Feature Name

`raithu-mitra`

## Status

`[x] Approved`

---

## Problem

Farmers in rural Telangana maintain records in paper notebooks, printed bills (fertilizer, seeds, pesticides), and voice notes in Telugu/Hindi. These records get lost or damaged, making it impossible to track expenses, yields, or apply for government subsidies and loans. There is no centralized, offline-capable tool to digitize and structure this data.

---

## Goal

Build a fully offline, CPU-only desktop/web app that ingests farmer records (images, PDFs, audio) and transforms them into structured SQLite data — enabling expense tracking, yield reports, and farm timelines with zero internet dependency.

---

## Inputs

| Input | Type | Example |
|---|---|---|
| Photo of handwritten notebook | JPEG/PNG | Field 2 · Cotton · Urea 50kg · ₹1850 |
| Fertilizer / seed / pesticide bill | JPEG/PNG/PDF | Printed invoice with item, qty, price |
| Farmer voice note | WAV/MP3 | "నేను నిన్న 40 కిలోల యూరియా వేశాను" |
| Government form / crop insurance PDF | PDF | Structured multi-page form |

---

## Outputs

| Output | Format | Example |
|---|---|---|
| Structured farm record | JSON → SQLite | `{"crop":"Cotton","fertilizer":"Urea","quantity":"50kg","expense":1850}` |
| Expense report | PDF / on-screen | Crop-wise breakdown: Seeds ₹3500, Fertilizer ₹2200 |
| Yield report | PDF / on-screen | Cotton: 18Q harvested, ₹1,08,000 income |
| Farm timeline | On-screen | Sowing → Fertilizer → Pesticide → Harvest |
| Offline alerts | On-screen notification | "No irrigation logged for 14 days in Field 3" |

---

## Acceptance Criteria

- [ ] AC1: App launches and runs with Wi-Fi and mobile data turned OFF
- [ ] AC2: OCR agent extracts correct field, crop, fertilizer, quantity, and expense from a sample bill image with ≥ 85% field accuracy
- [ ] AC3: ASR agent transcribes a Telugu voice note and the LLM produces valid JSON
- [ ] AC4: All records are stored in local SQLite; no network calls observed in browser DevTools / `tcpdump`
- [ ] AC5: Expense report is generated correctly for a crop with ≥ 3 activity records
- [ ] AC6: Duplicate bill detection rejects a re-scanned identical image
- [ ] AC7: App handles OCR/LLM failure gracefully — queues input, shows user-friendly error, does not crash

---

## Out of Scope

- Mobile (Android/iOS) native app — desktop/web only for this hackathon
- Real-time crop disease detection from field photos (future enhancement)
- Multi-device sync or cloud backup
- Payment / marketplace features

---

## Dependencies

| Dependency | Version / Notes |
|---|---|
| Tesseract OCR | 5.x + `tel` + `hin` language packs |
| Whisper.cpp | `ggml-small.bin` model |
| llama.cpp | Python bindings (`llama-cpp-python`) |
| Phi-3-Mini-4K Q4_K_M | GGUF model, ~2.2 GB |
| SQLite | Built into Python stdlib |
| Streamlit | ≥ 1.35 |
| FastAPI | ≥ 0.111 |
| PyMuPDF | PDF extraction |
| OpenCV | Image pre-processing |
| Pydantic | JSON validation |

---

## Open Questions

- [ ] Q1: Should we support Hindi as a separate UI language, or English-only UI with Hindi audio input?
- [ ] Q2: For the demo, will the judge's machine have 8 GB RAM? (Phi-3 Mini needs ~2.5 GB)
- [ ] Q3: Do we pre-bundle the GGUF model in the repo or provide a `download_models.py` script?