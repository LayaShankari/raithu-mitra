# ✅ Tasks — Raithu Mitra

## Feature Name

`raithu-mitra`

## Sprint / Hackathon Phase

`Phase 1 — Plan & Spec` → `Phase 2 — Build` → `Phase 3 — Demo`

## Team

| Handle | Domain |
|---|---|
| @member1 | AI + Data (OCR · ASR · LLM · SQLite) |
| @member2 | UI + Insights (Streamlit · Reports · Alerts · Pipeline) |

---

## Phase 1 — Plan & Spec *(Due: 10 AM Day 1)* · Shared

| # | Task | Owner | Estimate | Due | Status |
|---|---|---|---|---|---|
| #1 | Initialize GitLab repo + push GPL-3.0 LICENSE | @member1 | 15m | Day 1 10AM | ✅ Done |
| #2 | Write README (idea, pipeline, tech stack, compliance table) | @member1 | 30m | Day 1 10AM | ✅ Done |
| #3 | Create `.specify/` + `constitution.md` + 3 templates | @member2 | 20m | Day 1 10AM | ✅ Done |
| #4 | Fill `spec.md` (problem, ACs, inputs/outputs, deps) | @member2 | 30m | Day 1 10AM | ✅ Done |
| #5 | Fill `plan.md` (approach, work division, steps, risks) | @member1 | 25m | Day 1 10AM | ✅ Done |
| #6 | Fill `tasks.md` + create all GitLab issues #7–#25 | @member2 | 25m | Day 1 10AM | ✅ Done |

---

## Phase 2 — Build

### Member 1 — AI + Data Backend

| # | Task | Owner | Estimate | Due | Status |
|---|---|---|---|---|---|
| #7 | `src/ocr/preprocess.py` — OpenCV pre-processing pipeline | @member1 | 1.5h | Day 1 EOD | 🔲 Todo |
| #8 | `src/ocr/tesseract_agent.py` — OCR wrapper (eng+tel+hin) + confidence cache | @member1 | 1.5h | Day 1 EOD | 🔲 Todo |
| #9 | `src/audio/whisper_agent.py` — Whisper.cpp bindings + language config | @member1 | 2h | Day 1 EOD | 🔲 Todo |
| #10 | `src/llm/prompts/farm_extraction.py` — Phi-3 prompt template + JSON schema | @member1 | 1.5h | Day 1 EOD | 🔲 Todo |
| #11 | `src/llm/extraction_agent.py` — llama.cpp inference + Pydantic + retry | @member1 | 2h | Day 1 EOD | 🔲 Todo |
| #12 | `setup_db.py` — SQLite schema (all 7 tables) | @member1 | 1h | Day 1 EOD | 🔲 Todo |
| #13 | `src/db/models.py` + `src/db/queue.py` — ORM + SHA256 dedup cache | @member1 | 1.5h | Day 1 EOD | 🔲 Todo |
| #14 | `tests/test_ocr.py`, `test_audio.py`, `test_llm.py`, `test_db.py` | @member1 | 1.5h | Day 1 EOD | 🔲 Todo |

### Member 2 — UI + Reports + Alerts

| # | Task | Owner | Estimate | Due | Status |
|---|---|---|---|---|---|
| #15 | `app.py` — Streamlit home screen, navigation, upload + voice widgets | @member2 | 2h | Day 1 EOD | 🔲 Todo |
| #16 | `src/reports/expense_report.py` — crop-wise breakdown + PDF export | @member2 | 1.5h | Day 1 EOD | 🔲 Todo |
| #17 | `src/reports/yield_report.py` — yield + income + net profit | @member2 | 1h | Day 1 EOD | 🔲 Todo |
| #18 | `src/reports/timeline.py` — farm activity timeline view | @member2 | 1h | Day 1 EOD | 🔲 Todo |
| #19 | `src/alerts/rule_engine.py` — offline rules (irrigation gap, harvest window, inactivity) | @member2 | 1h | Day 1 EOD | 🔲 Todo |
| #20 | `src/pipeline.py` — wire OCR/ASR → LLM → Validation → DB | @member2 | 1.5h | Day 1 EOD | 🔲 Todo |
| #21 | `tests/test_pipeline.py` + `tests/test_offline.py` | @member2 | 1h | Day 1 EOD | 🔲 Todo |

---

## Phase 3 — Integration & Demo *(Due: Demo Time)* · Shared

| # | Task | Owner | Estimate | Due | Status |
|---|---|---|---|---|---|
| #22 | CPU benchmark — latency + RAM per agent, add to README | @member1 | 30m | Demo -2h | 🔲 Todo |
| #23 | Offline smoke test — Wi-Fi off + `tcpdump` confirms 0 outbound | @member1 | 30m | Demo -1.5h | 🔲 Todo |
| #24 | End-to-end demo run — bill photo + voice note → report | @member2 | 45m | Demo -1h | 🔲 Todo |
| #25 | Demo script + 3 sample input files (bill, notebook, audio) | @member2 | 30m | Demo -30m | 🔲 Todo |

---

## Load Summary

| Member | Phase 2 Tasks | Phase 2 Est. Total |
|---|---|---|
| @member1 | #7 – #14 (8 tasks) | ~12h |
| @member2 | #15 – #21 (7 tasks) | ~9h |

> Roughly balanced. If @member1 finishes AI layer early, pick up #20 (pipeline) to unblock @member2.

---

## Blockers

- None currently

## Status Legend

🔲 Todo · 🔄 In Progress · ✅ Done · 🚫 Blocked