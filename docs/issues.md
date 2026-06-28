# 🗂️ GitLab Issues — Raithu Mitra

> Copy each issue below into GitLab → Issues → New Issue.
> Set the **Assignee**, **Due Date**, and add a **/estimate** comment after creating.

---

## Phase 1 — Plan & Spec

---

### Issue #1
**Title:** Initialize GitLab repo + push GPL-3.0 LICENSE
**Assignee:** Laya
**Label:** `phase-1` `setup`
**Estimate:** 15m
**Due Date:** Day 1 — 10:00 AM
**Description:**
- Create GitLab repo named `raithu-mitra`
- Add `LICENSE` file (GPL-3.0)
- Push initial empty commit

---

### Issue #2
**Title:** Write README.md with idea, pipeline, tech stack and compliance table
**Assignee:** Laya
**Label:** `phase-1` `docs`
**Estimate:** 30m
**Due Date:** Day 1 — 10:00 AM
**Description:**
- Project overview and problem statement
- Processing pipeline diagram
- Tech stack table
- Hackathon compliance table (CPU-first, offline-first, license)

---

### Issue #3
**Title:** Create `.specify/` Spec-Kit structure + constitution.md + 3 templates
**Assignee:** Sowjanya
**Label:** `phase-1` `spec-kit`
**Estimate:** 20m
**Due Date:** Day 1 — 10:00 AM
**Description:**
- `.specify/memory/constitution.md`
- `.specify/templates/spec-template.md`
- `.specify/templates/plan-template.md`
- `.specify/templates/tasks-template.md`

---

### Issue #4
**Title:** Write `specs/raithu-mitra/spec.md`
**Assignee:** Sowjanya
**Label:** `phase-1` `spec-kit`
**Estimate:** 30m
**Due Date:** Day 1 — 10:00 AM
**Description:**
- Problem statement
- Inputs / Outputs table
- 7 Acceptance Criteria
- Dependencies list
- Open Questions

---

### Issue #5
**Title:** Write `specs/raithu-mitra/plan.md`
**Assignee:** Laya
**Label:** `phase-1` `spec-kit`
**Estimate:** 25m
**Due Date:** Day 1 — 10:00 AM
**Description:**
- Approach summary
- Work division (Laya = backend, Sowjanya = frontend)
- All implementation steps across 3 phases
- Risk table + Definition of Done

---

### Issue #6
**Title:** Write `specs/raithu-mitra/tasks.md` + create all GitLab issues
**Assignee:** Sowjanya
**Label:** `phase-1` `spec-kit`
**Estimate:** 25m
**Due Date:** Day 1 — 10:00 AM
**Description:**
- Fill tasks.md with all issues, owners, estimates, due dates
- Create issues #7–#25 in GitLab

---

### Issue #7
**Title:** Write `docs/work-division.md`
**Assignee:** Laya
**Label:** `phase-1` `docs`
**Estimate:** 15m
**Due Date:** Day 1 — 10:00 AM
**Description:**
- Laya = Backend (OCR, ASR, LLM, DB)
- Sowjanya = Frontend (UI, Reports, Alerts, Pipeline)
- Shared tasks + communication protocol

---

## Phase 2 — Build · Laya (Backend)

---

### Issue #8
**Title:** `src/ocr/preprocess.py` — OpenCV image pre-processing pipeline
**Assignee:** Laya
**Label:** `phase-2` `backend` `ocr`
**Estimate:** 1h 30m
**Due Date:** Day 1 — EOD
**Description:**
- Grayscale conversion
- Gaussian denoise
- Adaptive binarization
- Deskew / tilt correction

---

### Issue #9
**Title:** `src/ocr/tesseract_agent.py` — Tesseract OCR wrapper
**Assignee:** Laya
**Label:** `phase-2` `backend` `ocr`
**Estimate:** 1h 30m
**Due Date:** Day 1 — EOD
**Description:**
- Config: `--oem 3 --psm 6 -l eng+tel`
- Confidence score check (< 40% → flag for retry)
- SHA256 cache to avoid re-processing same image

---

### Issue #10
**Title:** `src/audio/whisper_agent.py` — Whisper.cpp bindings + language config
**Assignee:** Laya
**Label:** `phase-2` `backend` `audio`
**Estimate:** 2h
**Due Date:** Day 1 — EOD
**Description:**
- Whisper.cpp Python bindings (`ggml-small.bin`)
- Language selector: Telugu / Hindi / English
- Audio validation (min 1s), failure queue

---

### Issue #11
**Title:** `src/llm/prompts/farm_extraction.py` — Phi-3 Mini prompt + JSON schema
**Assignee:** Laya
**Label:** `phase-2` `backend` `llm`
**Estimate:** 1h 30m
**Due Date:** Day 1 — EOD
**Description:**
- System prompt: JSON-only response, no preamble
- Schema: field, crop, seed, date, activity, fertilizer, pesticide, quantity, expense, notes
- Test with 3 sample inputs

---

### Issue #12
**Title:** `src/llm/extraction_agent.py` — llama.cpp inference + Pydantic validation
**Assignee:** Laya
**Label:** `phase-2` `backend` `llm`
**Estimate:** 2h
**Due Date:** Day 1 — EOD
**Description:**
- llama.cpp Python bindings (`llama-cpp-python`)
- Temperature = 0.0 for deterministic output
- Pydantic model for JSON validation
- Retry once on malformed JSON; on second failure → save to `manual_review` table

---

### Issue #13
**Title:** `setup_db.py` — SQLite schema (all 7 tables)
**Assignee:** Laya
**Label:** `phase-2` `backend` `database`
**Estimate:** 1h
**Due Date:** Day 1 — EOD
**Description:**
- Tables: Farmer, Farm, Crop, Activity, Expense, Yield, Queue
- Share column list with Sowjanya immediately after completion

---

### Issue #14
**Title:** `src/db/models.py` + `src/db/queue.py` — ORM + retry queue + dedup cache
**Assignee:** Laya
**Label:** `phase-2` `backend` `database`
**Estimate:** 1h 30m
**Due Date:** Day 1 — EOD
**Description:**
- Query helpers for all tables
- SHA256-based duplicate bill detection
- Retry queue for failed OCR / LLM jobs

---

### Issue #15
**Title:** Backend unit tests — `test_ocr.py`, `test_audio.py`, `test_llm.py`, `test_db.py`
**Assignee:** Laya
**Label:** `phase-2` `backend` `testing`
**Estimate:** 1h 30m
**Due Date:** Day 1 — EOD
**Description:**
- OCR: ≥ 85% field accuracy on sample bill images
- Audio: Telugu transcription ≥ 80% word accuracy
- LLM: valid JSON for 10 sample inputs
- DB: all tables insert + query correctly

---

## Phase 2 — Build · Sowjanya (Frontend)

---

### Issue #16
**Title:** `app.py` — Streamlit home screen + upload + voice widgets
**Assignee:** Sowjanya
**Label:** `phase-2` `frontend` `ui`
**Estimate:** 2h
**Due Date:** Day 1 — EOD
**Description:**
- Home screen with 4 action buttons (Scan Image, Voice Note, Upload PDF, Search)
- Image upload + camera capture
- Voice recorder with language selector (Telugu/Hindi/English)
- PDF upload
- Recent activity feed + alert banner

---

### Issue #17
**Title:** `src/reports/expense_report.py` — crop-wise expense breakdown + PDF export
**Assignee:** Sowjanya
**Label:** `phase-2` `frontend` `reports`
**Estimate:** 1h 30m
**Due Date:** Day 1 — EOD
**Description:**
- Filter by crop + date range
- Category breakdown: Seeds, Fertilizer, Pesticide, Irrigation, Labour
- Total expense calculation
- Export as PDF

---

### Issue #18
**Title:** `src/reports/yield_report.py` — yield + income + net profit
**Assignee:** Sowjanya
**Label:** `phase-2` `frontend` `reports`
**Estimate:** 1h
**Due Date:** Day 1 — EOD
**Description:**
- Area, yield (quintals), selling price input
- Total income + net profit (income − expense) calculation
- Display per crop per season

---

### Issue #19
**Title:** `src/reports/timeline.py` — farm activity timeline
**Assignee:** Sowjanya
**Label:** `phase-2` `frontend` `reports`
**Estimate:** 1h
**Due Date:** Day 1 — EOD
**Description:**
- Chronological activity log per crop per field
- Events: Sowing → Fertilizer → Irrigation → Pesticide → Harvest
- Displayed as vertical timeline in Streamlit

---

### Issue #20
**Title:** `src/alerts/rule_engine.py` — offline alert rules
**Assignee:** Sowjanya
**Label:** `phase-2` `frontend` `alerts`
**Estimate:** 1h
**Due Date:** Day 1 — EOD
**Description:**
- Rule 1: No irrigation logged > 12 days → warning
- Rule 2: Days since sowing > expected harvest days + 15 → harvest alert
- Rule 3: No activity in field > 60 days → info alert
- Alerts stored in SQLite `alerts` table; shown on home screen

---

### Issue #21
**Title:** `src/pipeline.py` — wire OCR/ASR → LLM → Validation → DB
**Assignee:** Sowjanya
**Label:** `phase-2` `frontend` `integration`
**Estimate:** 1h 30m
**Due Date:** Day 1 — EOD
**Description:**
- Single `process(input)` function for image / audio / PDF
- Graceful failure: queue on error, show user-friendly message, never crash
- Coordinate with Laya on DB schema contract before starting

---

### Issue #22
**Title:** Integration + offline tests — `test_pipeline.py` + `test_offline.py`
**Assignee:** Sowjanya
**Label:** `phase-2` `frontend` `testing`
**Estimate:** 1h
**Due Date:** Day 1 — EOD
**Description:**
- `test_pipeline.py`: image → JSON → SQLite in < 20s on Core i5
- `test_offline.py`: full pipeline with network disabled, 0 outbound calls

---

## Phase 3 — Integration & Demo · Shared

---

### Issue #23
**Title:** CPU benchmark — log latency + RAM per agent, update README
**Assignee:** Laya
**Label:** `phase-3` `demo`
**Estimate:** 30m
**Due Date:** Demo − 2h
**Description:**
- Time each agent: OCR, Whisper, Phi-3 Mini, DB write
- Record peak RAM usage
- Add benchmark table to `README.md`

---

### Issue #24
**Title:** Offline smoke test — Wi-Fi off + verify 0 outbound network calls
**Assignee:** Laya
**Label:** `phase-3` `demo` `testing`
**Estimate:** 30m
**Due Date:** Demo − 1h 30m
**Description:**
- Disable Wi-Fi + mobile data
- Run full pipeline (image → report)
- Confirm no network errors in logs

---

### Issue #25
**Title:** End-to-end demo run — bill photo + voice note → expense report
**Assignee:** Sowjanya
**Label:** `phase-3` `demo`
**Estimate:** 45m
**Due Date:** Demo − 1h
**Description:**
- Scan a sample fertilizer bill image
- Record a voice note in Telugu
- Show resulting SQLite record + expense report
- Rehearse full demo flow

---

### Issue #26
**Title:** Demo script + 3 sample input files (bill image, notebook photo, audio clip)
**Assignee:** Sowjanya
**Label:** `phase-3` `demo`
**Estimate:** 30m
**Due Date:** Demo − 30m
**Description:**
- Write step-by-step demo script (max 5 minutes)
- Prepare and commit sample files to `data/test_samples/`
- Dry-run once with Laya before presentation

---

## Summary

| Phase | Issues | Laya | Sowjanya |
|---|---|---|---|
| Phase 1 — Spec | #1 – #7 | #1, #2, #5, #7 | #3, #4, #6 |
| Phase 2 — Backend | #8 – #15 | #8 – #15 | — |
| Phase 2 — Frontend | #16 – #22 | — | #16 – #22 |
| Phase 3 — Demo | #23 – #26 | #23, #24 | #25, #26 |
| **Total** | **26 issues** | **12** | **14** |