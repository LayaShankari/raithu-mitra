# 🤝 Contributing to Raithu Mitra

Thank you for your interest in contributing to **Raithu Mitra**! This project is built for rural farmers in India and operates under strict **offline-first, CPU-only** constraints. Please read this guide before submitting any contribution.

---

## 📋 Table of Contents

1. [Code of Conduct](#code-of-conduct)
2. [Hackathon Rules for Contributors](#hackathon-rules-for-contributors)
3. [Getting Started](#getting-started)
4. [Project Architecture](#project-architecture)
5. [Types of Contributions](#types-of-contributions)
6. [Development Workflow](#development-workflow)
7. [Coding Standards](#coding-standards)
8. [Testing Guidelines](#testing-guidelines)
9. [Submitting a Pull Request](#submitting-a-pull-request)
10. [Issue Reporting](#issue-reporting)

---

## 📜 Code of Conduct

This project is built to serve farmers — a community that deserves respect, empathy, and simplicity. All contributors are expected to:

- Be respectful and inclusive in all discussions.
- Keep UX decisions centered on low-literacy, low-tech users.
- Avoid introducing complexity that doesn't serve the farmer's core workflow.

---

## ⚠️ Hackathon Rules for Contributors

> These are **hard rules**. PRs that violate them will not be merged.

1. **No external API calls.** You must not call OpenAI, Anthropic, Google, Azure AI, or any cloud inference service — even optionally or as a fallback.
2. **No cloud storage.** All data must stay in local SQLite. No sync to S3, Firebase, Supabase, or any remote DB.
3. **CPU-only models.** Only quantized GGUF models run via `llama.cpp`, ONNX Runtime (CPU), or TensorFlow Lite are allowed. No GPU-required dependencies.
4. **Graceful failure is mandatory.** Any pipeline stage (OCR, transcription, LLM) must handle failure gracefully by caching intermediate results and queuing for retry — never crashing the app.
5. **Dependency hygiene.** New dependencies must be lightweight, CPU-compatible, and installable offline via pip wheel. Add them to `requirements.txt` and document them in your PR.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- `tesseract` installed locally (`apt install tesseract-ocr`)
- `whisper.cpp` compiled for your platform
- A GGUF model placed in the `models/` directory (see `agents.md`)
- Git

### Fork and Clone

```bash
# Fork on GitHub, then:
git clone https://github.com/YOUR_USERNAME/raithu-mitra.git
cd raithu-mitra

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # dev tools: pytest, black, ruff

# Set up the local database
python setup_db.py

# Run the app
streamlit run app.py
```

---

## 🏗️ Project Architecture

Before contributing, familiarize yourself with the module layout:

```
src/
├── ocr/            # Image & PDF → text (Tesseract, PyMuPDF)
├── audio/          # Audio → text (Whisper.cpp bindings)
├── llm/            # Text → structured JSON (llama.cpp, prompt templates)
├── db/             # SQLite models, queries, migrations
├── reports/        # Expense, yield, timeline report generators
└── alerts/         # Offline rule engine (no LLM, pure logic)
```

Each module is independent. Changes to `llm/` must not import from `reports/` and vice versa. Keep boundaries clean.

---

## 🧩 Types of Contributions

### 🐛 Bug Fixes
- Fix crashes, incorrect JSON parsing, wrong DB writes, UI errors.
- Always include a test that reproduces the bug.

### ✨ New Features
- New input types (e.g., support for `.jpg` crop field images with VLM)
- New report types (e.g., season profit/loss)
- Local language support (Telugu, Hindi, Marathi)
- Better prompt templates for the LLM extraction step

### 🧪 Test Coverage
- Unit tests for the OCR pipeline, JSON extraction accuracy, SQLite schema integrity
- Offline resilience tests (simulate air-gapped environment)

### 📖 Documentation
- Improve `user_manual.md` with screenshots or step-by-step flows
- Translate docs to Telugu or Hindi for local farmer communities
- Add inline docstrings to undocumented functions

### 🎨 UI/UX Improvements
- Improve Streamlit UI for low-literacy users
- Add vernacular language labels
- Improve error message clarity

---

## 🔄 Development Workflow

### Branching Strategy

```
main              ← stable, always deployable
│
├── dev           ← integration branch (PRs merge here first)
│
├── feature/ocr-improvement
├── feature/telugu-voice-support
├── fix/sqlite-duplicate-detection
└── docs/user-manual-update
```

Branch naming convention:
- `feature/<short-description>` for new features
- `fix/<issue-number-or-description>` for bug fixes
- `docs/<what-you-updated>` for documentation

### Commit Message Format

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(ocr): add support for handwritten Telugu text via improved Tesseract config
fix(llm): handle malformed JSON response from TinyLlama prompt
docs(user_manual): add voice logging walkthrough with screenshots
test(db): add unit tests for duplicate bill detection logic
refactor(audio): extract whisper binding into reusable class
```

---

## 🖊️ Coding Standards

- **Formatter:** `black` (line length 100)
- **Linter:** `ruff`
- **Type hints:** Required for all public functions
- **Docstrings:** Required for all modules and public functions (Google style)

Run before every commit:
```bash
black src/ tests/
ruff check src/ tests/
```

### LLM Prompt Templates

Prompts live in `src/llm/prompts/`. Each prompt must:
1. Include a `SYSTEM` block instructing the model to respond only in valid JSON.
2. Include a `USER` block with a clear schema definition.
3. Be tested with at least 3 example inputs in `tests/llm/`.

Example prompt structure:
```python
SYSTEM_PROMPT = """
You are a farm record extraction assistant. 
Extract structured data from the farmer's text.
Respond ONLY with a valid JSON object. No explanation, no markdown, no preamble.
"""
```

---

## 🧪 Testing Guidelines

All contributions must include appropriate tests.

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest --cov=src tests/

# Test a specific module
pytest tests/test_ocr.py -v
```

### Test Categories

| Test File | What It Covers |
|---|---|
| `tests/test_ocr.py` | Tesseract accuracy on sample bill images |
| `tests/test_audio.py` | Whisper.cpp transcription correctness |
| `tests/test_llm.py` | JSON extraction accuracy vs. ground truth |
| `tests/test_db.py` | SQLite insert, query, duplicate detection |
| `tests/test_pipeline.py` | End-to-end: image → JSON → SQLite |
| `tests/test_offline.py` | Graceful failure with simulated network block |

### Accuracy Baseline

The LLM extraction step must achieve at least **85% field-level accuracy** on the test set in `data/test_samples/` before a PR is merged. Run the eval script:

```bash
python eval/run_extraction_eval.py
```

---

## 📬 Submitting a Pull Request

1. Ensure your branch is up to date with `dev`:
   ```bash
   git fetch origin
   git rebase origin/dev
   ```
2. Run all tests and linters — no failures allowed.
3. Open a PR against the `dev` branch (not `main`).
4. Fill out the PR template completely, including:
   - What problem this solves
   - How you tested it (offline test required for pipeline changes)
   - Any new dependencies introduced
   - Screenshots for UI changes

PRs without tests or that call external APIs will be closed without review.

---

## 🐞 Issue Reporting

Use GitHub Issues with the appropriate label:

- `bug` — Something is broken
- `enhancement` — A new feature request
- `accuracy` — LLM or OCR extraction quality issue
- `performance` — CPU usage or latency regression
- `docs` — Documentation gap or error
- `good first issue` — Beginner-friendly task

When reporting a bug, include:
- OS and Python version
- GGUF model used (name + quantization level)
- Input sample that causes the failure (anonymized if needed)
- Full traceback

---

## 🙏 Thank You

Every contribution — however small — helps bring better tools to farmers who need them most. We appreciate your time and effort.

*Jai Kisan. 🌾*