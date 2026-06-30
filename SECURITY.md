# Security Policy

Raithu Mitra is an **offline-first, on-device** application. It does not send
farmer data to any external server at runtime, but it does process
user-supplied files (images, PDFs, audio) through OCR, ASR, and LLM pipelines
running locally, and it stores personal data (names, phone numbers) in
SQLite/JSON — so local file-parsing and storage security still matter.

## Supported Versions

This is an actively developed hackathon / early-stage project. Only the
latest commit on `main` is supported with security fixes.

| Version                | Supported |
| ----------------------- | --------- |
| `main` (latest)         | ✅ |
| Older tags / releases   | ❌ |

## Reporting a Vulnerability

**Please do not open a public GitHub/GitLab issue for security vulnerabilities.**

If you discover a security issue — for example:

- A path traversal or arbitrary file write via uploaded images/PDFs/audio
  (`backend/src/ocr/`, `backend/src/audio/`)
- SQL injection or unsafe queries in the SQLite layer (`backend/src/db/`)
- Unsafe handling of LLM output before Pydantic validation (`backend/src/llm/`)
- Exposure of farmer PII stored in `frontend/users.json` or the SQLite DB
- A way to trigger outbound network calls, breaking the offline guarantee
- A vulnerable pinned dependency in `backend/requirements.txt` or
  `frontend/requirements.txt`
- Issues in the optional local FastAPI server (`backend/run_api.py`),
  e.g. it binding to a non-loopback address or missing auth

please report it privately by emailing:

**security@raithu-mitra-project.example** *(replace with your team's real contact)*

Include:
1. A description of the vulnerability and its potential impact
2. Steps to reproduce (sample file, input, or PoC script if possible)
3. The affected component and file path
4. Your suggested severity (low / medium / high / critical), if you have one

## Response Process

- We aim to acknowledge reports within **5 business days**.
- We will investigate, confirm or refute the issue, and aim to provide a
  fix or mitigation timeline within **14 days** of confirmation.
- Once a fix is released, we will credit the reporter (unless you prefer
  to remain anonymous) in `CHANGELOG.md`.

## Scope Notes

- **In scope:** `frontend/`, `backend/` (including `run_api.py`), and the
  data stored under `data/`.
- **Out of scope:** vulnerabilities in third-party dependencies themselves
  (Tesseract, Whisper.cpp, llama.cpp, Streamlit, FastAPI) — please report
  those directly upstream. We will track and patch our usage of them here.
- Because the app is offline-by-design, please flag with **high priority**
  any finding that causes an unexpected outbound network call, or that
  exposes farmer personal data (names, phone numbers, location) stored
  locally.

## Disclosure Policy

We follow coordinated disclosure: please give us a reasonable window to fix
the issue before any public disclosure. We're a small team — we ask for
your patience and will keep you updated throughout the process.