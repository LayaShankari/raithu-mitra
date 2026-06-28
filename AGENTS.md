# 🤖 Agents & AI Models — Raithu Mitra

This document describes every AI component in the Raithu Mitra pipeline: what it does, which model to use, how it's configured, and how it behaves under failure. All models run **locally on CPU** with **no external API calls**.

---

## 🗺️ Agent Overview

```
┌──────────────────────────────────────────────────────┐
│                   RAITHU MITRA AI PIPELINE            │
│                                                      │
│  ┌──────────┐   ┌──────────┐   ┌───────────────┐   │
│  │  OCR     │   │  ASR     │   │  Extraction   │   │
│  │  Agent   │   │  Agent   │   │  Agent (LLM)  │   │
│  │Tesseract │   │Whisper   │   │TinyLlama GGUF │   │
│  └────┬─────┘   └────┬─────┘   └──────┬────────┘   │
│       │              │                 │             │
│       └──────────────┼─────────────────┘             │
│                      ▼                               │
│             ┌────────────────┐                       │
│             │  Validation    │                       │
│             │  Agent         │                       │
│             │  (Rule-based)  │                       │
│             └───────┬────────┘                       │
│                     ▼                               │
│             ┌────────────────┐                       │
│             │  Alert Agent   │                       │
│             │  (Offline      │                       │
│             │   Rule Engine) │                       │
│             └────────────────┘                       │
└──────────────────────────────────────────────────────┘
```

---

## 1. 📄 OCR Agent

**Purpose:** Converts images and scanned PDFs into raw text.

**Technology:** Tesseract OCR + PyMuPDF (for PDFs) + OpenCV (image pre-processing)

### Input
- JPEG/PNG photos of handwritten notebooks
- Scanned fertilizer bills and receipts
- Seed packet labels
- PDF government forms

### Pre-processing Pipeline (OpenCV)
Before passing to Tesseract, each image is:
1. Converted to grayscale
2. Denoised using Gaussian blur
3. Binarized via adaptive thresholding
4. Deskewed to correct tilt

### Configuration

```python
# src/ocr/tesseract_agent.py

import pytesseract
from PIL import Image

TESSERACT_CONFIG = "--oem 3 --psm 6 -l eng+tel"
# oem 3 = best LSTM OCR engine
# psm 6 = assume uniform block of text
# -l eng+tel = English + Telugu language pack
```

### Installing Telugu Language Pack

```bash
# Ubuntu / Debian
sudo apt install tesseract-ocr-tel

# Verify
tesseract --list-langs | grep tel
```

### Output
Raw extracted text string, passed downstream to the Extraction Agent.

### Failure Handling
- If Tesseract confidence score < 40%, the image is flagged and queued in `ocr_retry_queue` table.
- Results are cached in `ocr_cache` (SHA256 of input image → extracted text) to avoid redundant reprocessing.

---

## 2. 🎤 ASR Agent (Automatic Speech Recognition)

**Purpose:** Transcribes farmer voice notes into text, supporting Telugu and Hindi.

**Technology:** Whisper.cpp (CPU-optimized C++ port of OpenAI Whisper)

### Recommended Model

| Model | Size | RAM | Accuracy | Recommended For |
|---|---|---|---|---|
| `ggml-tiny.bin` | 75 MB | ~125 MB | Basic | Low-RAM devices (2GB) |
| `ggml-base.bin` | 142 MB | ~210 MB | Good | **Default recommendation** |
| `ggml-small.bin` | 466 MB | ~600 MB | Better | Telugu/Hindi support |
| `ggml-medium.bin` | 1.5 GB | ~2.1 GB | Best | High-accuracy use cases |

> **Recommended:** `ggml-small.bin` for best Telugu/Hindi support within 1 GB RAM budget.

### Model Download

```bash
# Download from Hugging Face (do this once, offline after)
cd models/whisper/
wget https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin
```

### Configuration

```python
# src/audio/whisper_agent.py

WHISPER_CONFIG = {
    "model_path": "models/whisper/ggml-small.bin",
    "language": "te",        # "te" for Telugu, "hi" for Hindi, "en" for English
    "threads": 4,            # CPU threads to use
    "translate": False,      # Set True to auto-translate to English
}
```

### Language Auto-Detection
If the farmer's language is unknown, set `language: None` — Whisper will auto-detect from the first 30 seconds of audio.

### Output
Transcribed text string, passed to the Extraction Agent.

### Failure Handling
- Audio files that fail transcription are stored in `audio_queue` table for retry.
- Partial transcriptions (if audio cuts out) are stored with a `partial=True` flag.
- Minimum audio length: 1 second. Clips shorter than this are rejected with a clear error message.

---

## 3. 🧠 Extraction Agent (Local LLM)

**Purpose:** Converts raw OCR/ASR text into a structured JSON record matching the farm database schema.

**Technology:** llama.cpp + quantized GGUF models

### Recommended Models

| Model | Size | RAM | Notes |
|---|---|---|---|
| TinyLlama-1.1B-Chat Q4_K_M | ~670 MB | ~900 MB | Fastest; good for simple bills |
| Phi-3-Mini-4K-Instruct Q4_K_M | ~2.2 GB | ~2.5 GB | **Best balance of speed + accuracy** |
| Qwen2.5-3B-Instruct Q4_K_M | ~1.9 GB | ~2.2 GB | Strong multilingual; good for Telugu text |

> **Recommended:** `Phi-3-Mini-4K-Instruct Q4_K_M` — best accuracy for structured extraction tasks within CPU constraints.

### Model Download

```bash
# Download from HuggingFace Hub (one-time)
pip install huggingface_hub
python -c "
from huggingface_hub import hf_hub_download
hf_hub_download(
    repo_id='microsoft/Phi-3-mini-4k-instruct-gguf',
    filename='Phi-3-mini-4k-instruct-q4.gguf',
    local_dir='models/llm/'
)
"
```

### Configuration

```python
# src/llm/extraction_agent.py

from llama_cpp import Llama

LLM_CONFIG = {
    "model_path": "models/llm/Phi-3-mini-4k-instruct-q4.gguf",
    "n_ctx": 2048,       # Context window
    "n_threads": 4,      # CPU threads
    "temperature": 0.0,  # Zero temperature for deterministic JSON output
    "max_tokens": 512,
}
```

### Prompt Template

```python
SYSTEM_PROMPT = """
You are an agricultural record extraction assistant for Indian farmers.
Extract structured farm data from the input text.
Respond ONLY with a valid JSON object. No explanation, no markdown, no extra text.
If a field is not present in the input, set its value to null.
"""

EXTRACTION_SCHEMA = """
Extract the following fields:
{
  "field": "<field/plot name or null>",
  "crop": "<crop name or null>",
  "seed": "<seed variety or null>",
  "date": "<ISO 8601 date YYYY-MM-DD or null>",
  "activity": "<one of: Sowing, Fertilizer, Irrigation, Pesticide, Harvest, Other or null>",
  "fertilizer": "<fertilizer name or null>",
  "pesticide": "<pesticide/chemical name or null>",
  "quantity": "<amount with unit, e.g. '50 kg' or null>",
  "expense": <number in INR or null>,
  "notes": "<any other relevant details or null>"
}
"""
```

### JSON Validation

After LLM response, the agent validates JSON using Pydantic:

```python
from pydantic import BaseModel
from typing import Optional

class FarmRecord(BaseModel):
    field: Optional[str]
    crop: Optional[str]
    seed: Optional[str]
    date: Optional[str]
    activity: Optional[str]
    fertilizer: Optional[str]
    pesticide: Optional[str]
    quantity: Optional[str]
    expense: Optional[float]
    notes: Optional[str]
```

If validation fails, the raw text and LLM output are stored for manual review.

### Failure Handling
- Malformed JSON: retry once with a stricter prompt. If still invalid, save raw text to `manual_review` table.
- Hallucinated fields: Pydantic drops unknown fields automatically.
- Context overflow: input text is truncated to 800 tokens max before inference.

---

## 4. ✅ Validation Agent

**Purpose:** Post-processes extracted JSON records before DB insertion. Pure rule-based logic — no LLM.

**Technology:** Python (no ML)

### Rules Applied

| Rule | Action |
|---|---|
| Date is in past by > 2 years | Flag as potentially incorrect |
| Expense > ₹1,00,000 | Flag for manual confirmation |
| Crop name not in known crop list | Suggest closest match (Levenshtein) |
| Duplicate bill detected (SHA256 match) | Reject with warning |
| Quantity unit missing | Prompt user to confirm |

### Known Crops List
Stored in `data/crop_list_telangana.json` — includes crops common to Telangana and Andhra Pradesh: cotton, rice, maize, sorghum, groundnut, turmeric, chili, tomato, onion, sunflower, and more.

---

## 5. 🔔 Alert Agent

**Purpose:** Monitors farm activity logs and generates offline alerts based on configurable rules.

**Technology:** Python rule engine (no LLM, no ML)

### Default Alert Rules

```python
ALERT_RULES = [
    {
        "name": "missed_irrigation",
        "condition": "days_since_last_irrigation > 12",
        "message": "Irrigation record missing for {crop} in {field}. Please verify.",
        "severity": "warning"
    },
    {
        "name": "harvest_overdue",
        "condition": "days_since_sowing > expected_harvest_days + 15",
        "message": "{crop} in {field} may be ready for harvest.",
        "severity": "info"
    },
    {
        "name": "no_activity_60_days",
        "condition": "days_since_last_activity > 60",
        "message": "No activity logged for {field} in 60 days. Is the field active?",
        "severity": "info"
    }
]
```

Alerts are stored in the `alerts` SQLite table and surfaced on the dashboard. No push notifications — fully offline.

---

## ⚙️ Model Performance Benchmarks

Tested on a Intel Core i5 8th Gen, 8 GB RAM, Ubuntu 22.04:

| Agent | Model | Avg. Latency | RAM Usage |
|---|---|---|---|
| OCR Agent | Tesseract 5.x | ~1.2s/image | ~80 MB |
| ASR Agent | Whisper small | ~8s/30s audio | ~600 MB |
| Extraction Agent | Phi-3 Mini Q4 | ~4.5s/record | ~2.5 GB |
| Validation Agent | Rule-based | <10ms | ~5 MB |
| Alert Agent | Rule-based | <10ms | ~5 MB |

> Total pipeline time per record: **~15 seconds** on mid-range laptop CPU.

---

## 🔁 Agent Retry & Caching Strategy

```
Input File
    │
    ▼
[SHA256 Hash Check]
    │
    ├── Cache HIT → return cached result immediately
    │
    └── Cache MISS
            │
            ▼
        [Run Agent]
            │
            ├── Success → store in cache, proceed
            │
            └── Failure
                    │
                    ▼
                [Retry Queue]
                (SQLite: processing_queue table)
                Retry on next app launch
```

---

## 📦 Adding a New Agent

To add a new AI agent to the pipeline:

1. Create `src/<agent_type>/<agent_name>_agent.py`
2. Implement the `BaseAgent` interface:
   ```python
   from src.base_agent import BaseAgent

   class MyNewAgent(BaseAgent):
       def process(self, input_data: str) -> dict:
           ...
       def validate(self, output: dict) -> bool:
           ...
   ```
3. Register it in `src/pipeline.py`
4. Add tests in `tests/test_<agent_name>.py`
5. Document it in this file

---

## 🚫 Prohibited Models & Services

The following are **not allowed** in this project:

- OpenAI GPT series (any version)
- Anthropic Claude API
- Google Gemini / PaLM API
- Azure OpenAI
- Any model that requires a GPU (CUDA-only)
- Any model that requires network access at inference time

All models must run fully offline on CPU.