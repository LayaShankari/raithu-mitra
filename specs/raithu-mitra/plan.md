# 🗓️ Plan — Raithu Mitra

## Feature Name

`raithu-mitra`

## Owner

`@member1` + `@member2`

## Estimated Effort

`[x] XL (>2d)` — Hackathon duration

## Due Date

`2026-06-28` (Demo Day)

---

## Approach

We split the system along a clean backend / frontend boundary. Member 1 owns everything that touches AI and data — OCR, ASR, LLM extraction, and SQLite. Member 2 owns everything the farmer sees and everything that surfaces insights — Streamlit UI, reports, alerts, and the end-to-end pipeline wiring. Both members share Phase 1 spec work equally. All models run via llama.cpp / Whisper.cpp / Tesseract — no cloud calls at any point.

---

## Work Division

| Member | Domain | Modules |
|---|---|---|
| **Member 1** | AI + Data | `src/ocr/`, `src/audio/`, `src/llm/`, `src/db/`, `setup_db.py`, `tests/` (AI layer) |
| **Member 2** | UI + Insights | `app.py`, `src/reports/`, `src/alerts/`, `src/pipeline.py`, `tests/` (integration) |

> **Shared:** Phase 1 spec files, `README.md`, `LICENSE`, demo prep

---

## Implementation Steps

### Phase 1 — Repo & Spec Setup (Before 10 AM) · Shared

1. [x] Step 1 — **@member1** — Repo: Initialize GitLab repo, push README + LICENSE (GPL-3.0)
2. [x] Step 2 — **@member1** — Spec-Kit: Create `.specify/` structure with constitution + templates
3. [x] Step 3 — **@member2** — Specs: Fill `specs/raithu-mitra/spec.md`, `plan.md`, `tasks.md`
4. [x] Step 4 — **@member2** — Issues: Create GitLab issues with assignee, estimate, due date

---

### Phase 2 — Build

#### Member 1 — AI + Data Backend

1. [ ] Step 5 — `src/ocr/preprocess.py`: OpenCV grayscale → denoise → binarize → deskew
2. [ ] Step 6 — `src/ocr/tesseract_agent.py`: Tesseract wrapper (eng+tel+hin), confidence scoring, cache
3. [ ] Step 7 — `src/audio/whisper_agent.py`: Whisper.cpp bindings, language config (te/hi/en), audio queue
4. [ ] Step 8 — `src/llm/prompts/farm_extraction.py`: Phi-3 prompt template + JSON schema
5. [ ] Step 9 — `src/llm/extraction_agent.py`: llama.cpp inference + Pydantic validation + retry on bad JSON
6. [ ] Step 10 — `setup_db.py`: SQLite schema (Farmer, Farm, Crop, Activity, Expense, Yield, Queue, Cache)
7. [ ] Step 11 — `src/db/models.py`: ORM / query helpers
8. [ ] Step 12 — `src/db/queue.py`: Retry queue + SHA256 dedup cache
9. [ ] Step 13 — `tests/test_ocr.py`, `tests/test_audio.py`, `tests/test_llm.py`, `tests/test_db.py`

#### Member 2 — UI + Reports + Integration

1. [ ] Step 14 — `app.py`: Streamlit home screen, navigation, upload widgets, voice recorder
2. [ ] Step 15 — `src/reports/expense_report.py`: Crop-wise expense breakdown + PDF export
3. [ ] Step 16 — `src/reports/yield_report.py`: Yield + income + net profit calculation
4. [ ] Step 17 — `src/reports/timeline.py`: Farm activity timeline (sowing → harvest)
5. [ ] Step 18 — `src/alerts/rule_engine.py`: Offline rule engine (irrigation gap, harvest window, inactivity)
6. [ ] Step 19 — `src/pipeline.py`: Wire OCR/ASR → LLM → Validation → DB end-to-end
7. [ ] Step 20 — `tests/test_pipeline.py`: End-to-end test image → JSON → SQLite
8. [ ] Step 21 — `tests/test_offline.py`: Smoke test with network disabled

---

### Phase 3 — Integration & Demo · Shared

1. [ ] Step 22 — **@member1** — CPU benchmark: log latency + RAM per agent on demo machine
2. [ ] Step 23 — **@member2** — End-to-end demo run with real farmer notebook photo + voice note
3. [ ] Step 24 — **@member1** — Offline smoke test: Wi-Fi off, `tcpdump` confirms 0 outbound calls
4. [ ] Step 25 — **@member2** — Prepare demo script + 3 sample input files (bill image, notebook photo, audio)

---

## Testing Plan

| Test | Type | Owner | Expected Result |
|---|---|---|---|
| `test_ocr.py` | Unit | @member1 | ≥ 85% field accuracy on sample bill images |
| `test_llm.py` | Unit | @member1 | Valid JSON for 10 sample OCR outputs |
| `test_audio.py` | Unit | @member1 | Telugu audio transcribed with ≥ 80% word accuracy |
| `test_db.py` | Unit | @member1 | All schema tables insert/query correctly |
| `test_pipeline.py` | Integration | @member2 | Image → JSON → SQLite in < 20s on Core i5 |
| `test_offline.py` | Smoke | @member2 | Full pipeline runs with network disabled |

---

## Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| Phi-3 Mini too slow on demo machine | Medium | Fallback to TinyLlama (faster, smaller) |
| Telugu OCR accuracy low | Medium | OpenCV pre-processing; test with real bill photos before demo |
| Whisper.cpp compile fails | Low | Use pre-compiled `whisper-cpp` pip wheel |
| GGUF model too large to download on-site | Low | Pre-download models; carry on USB stick |
| One member blocked — bottleneck | Medium | Modules are independent; unblocked member picks up queue items |

---

## Definition of Done

- [ ] All 7 acceptance criteria from `spec.md` pass
- [ ] All unit and integration tests green
- [ ] Offline smoke test passes (Wi-Fi physically off)
- [ ] No external API calls (verified via `tcpdump` or DevTools Network tab)
- [ ] CPU benchmark documented in `README.md`
- [ ] Demo runs cleanly in < 5 minutes end-to-end