# Raithu Mitra — Frontend

> Owner: **Sowjanya** — Streamlit UI, data visualization, reports, alerts, and pipeline wiring.

This folder is **self-contained** for frontend development. It expects a sibling
`backend/` package (built separately) exposing:

```
backend/
├── ocr/      -> extract_text(image_path: str) -> str
├── audio/    -> transcribe(audio_path: str, lang: str) -> str
├── llm/      -> extract_structured(text: str) -> dict
└── db/       -> save_record(record: dict) -> int
              -> get_all_records() -> list[dict]
```

Until the backend is ready, `src/pipeline.py` automatically falls back to
realistic mock data — so the UI is fully runnable and demoable on its own.

## Run locally

```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

## Run tests

```bash
cd frontend
pytest tests/ -v
```

`tests/test_offline.py` actively blocks socket connections to prove the
frontend pipeline makes zero outbound network calls.

## Folder structure

```
frontend/
├── app.py                    # Streamlit entry point (Home, Add Record, Reports, Alerts)
├── requirements.txt
├── .streamlit/config.toml    # Theme
├── src/
│   ├── pipeline.py           # OCR/ASR -> LLM -> Validation -> DB orchestrator
│   ├── reports/
│   │   ├── expense_report.py # Crop-wise expense breakdown + PDF export
│   │   ├── yield_report.py   # Yield, income, net profit summary
│   │   └── timeline.py       # Farm activity timeline
│   └── alerts/
│       └── rule_engine.py    # Offline rule engine (irrigation/harvest/inactivity)
└── tests/
    ├── test_pipeline.py      # End-to-end image -> JSON -> SQLite
    └── test_offline.py       # Network-disabled smoke test
```

## Connecting to the real backend

Once your teammate's `backend/` package exists alongside this `frontend/`
folder (i.e. both under the same project root), `src/pipeline.py` will
automatically detect and import the real `backend.ocr`, `backend.audio`,
`backend.llm`, and `backend.db` modules — no code changes needed here.
