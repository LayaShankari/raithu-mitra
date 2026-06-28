# 🌾 Raithu Mitra — Offline Farmer Crop Record Assistant

> **AI-Powered Offline Farm Record Digitization & Advisory System**
> Built for the Local AI Hackathon | Offline-First · CPU-Optimized · Edge AI

---

## 📌 Overview

**Raithu Mitra** ("Farmer's Friend" in Telugu) is an offline-first AI application that helps farmers digitize and manage their agricultural records — entirely on-device, without any internet connection.

Farmers across rural India maintain records in paper notebooks, handwritten diaries, printed bills, seed packets, fertilizer receipts, and voice notes. These records get lost, damaged, or become inaccessible when applying for government subsidies and loans. Raithu Mitra solves this by converting all of that unstructured data into structured, searchable farm records stored locally in SQLite.

---

## 🚜 The Problem

| Challenge | Impact |
|---|---|
| Records maintained on paper | Easily lost or damaged |
| Expenses scattered across bills & receipts | No visibility into farm costs |
| Subsidy/loan applications require organized data | Difficult without centralized history |
| Voice notes in local languages (Telugu/Hindi) | No way to structure them digitally |
| Poor internet connectivity in rural areas | Cloud-based solutions don't work |

---

## 🎯 Objectives

- **Read** handwritten crop records via OCR
- **Transcribe** farmer voice notes (in Telugu/Hindi) via local Whisper.cpp
- **Extract** structured data from fertilizer bills, seed receipts, and pesticide invoices
- **Store** everything locally in SQLite — no cloud dependency
- **Generate** expense reports, yield summaries, and farm timelines
- **Alert** farmers based on offline rules (e.g., missed irrigation logs)

---

## 🧩 Supported Input Types

| Input | Examples |
|---|---|
| 📄 Documents | Fertilizer bills, seed receipts, crop invoices, government forms |
| 📷 Images | Photos of handwritten notebooks, seed packets, fertilizer labels |
| 🎤 Audio | Voice notes in Telugu/Hindi describing farm activities |

---

## 🔄 Processing Pipeline

```
Farmer Input (Image / PDF / Audio)
        │
        ▼
  [Tesseract OCR]  ←── for images/documents
  [Whisper.cpp]    ←── for audio
        │
        ▼
  Clean Extracted Text
        │
        ▼
  Local LLM (GGUF: TinyLlama / Phi-3 Mini / Qwen2.5 3B)
        │
        ▼
  Structured JSON Record
        │
        ▼
  SQLite Local Database
        │
        ▼
  Search · Reports · Timeline · Alerts
```

---

## 💡 Example

**Input — Photo of handwritten notebook:**
```
Field 2 | Cotton
Seed: Bunny Bt Cotton
Date: 20 June
Fertilizer: Urea 50 kg
Expense: ₹1850
```

**Output — Structured JSON:**
```json
{
  "field": "Field 2",
  "crop": "Cotton",
  "seed": "Bunny Bt Cotton",
  "date": "2026-06-20",
  "fertilizer": "Urea",
  "quantity": "50 kg",
  "expense": 1850
}
```

**Audio Input:**
> *"Today I sprayed pesticide Confidor on my tomato field."*

**Output:**
```json
{
  "crop": "Tomato",
  "activity": "Pesticide Spraying",
  "chemical": "Confidor",
  "date": "2026-06-28"
}
```

---

## 🗃️ Database Schema

```sql
-- Farmer registration
CREATE TABLE Farmer (FarmerID, Name, Village);

-- Fields owned by a farmer
CREATE TABLE Farm (FarmID, FarmerID, AreaAcres, SoilType);

-- Crops sown per season
CREATE TABLE Crop (CropID, FarmID, Variety, SowingDate, HarvestDate);

-- Activity log (seeding, fertilizer, irrigation, spraying, harvest)
CREATE TABLE Activity (ActivityID, CropID, Date, ActivityType, Quantity, Cost);

-- Expense tracker
CREATE TABLE Expense (ExpenseID, CropID, Date, Item, Cost);

-- Yield records
CREATE TABLE Yield (YieldID, CropID, QuantityQuintals, SellingPrice);
```

---

## ✨ Features

**1. OCR-Based Document Digitization** — Extracts text from bills, notebooks, and receipts using Tesseract.

**2. Voice Logging** — Farmers speak naturally; Whisper.cpp transcribes; LLM structures the record.

**3. Smart Search** — Query records in plain language: *"Show all fertilizer purchases for cotton"*.

**4. Farm Timeline** — Visual activity log from sowing to harvest for each crop season.

**5. Expense Reports** — Auto-generated crop-wise breakdown of seeds, fertilizers, pesticides, and irrigation costs.

**6. Yield Reports** — Crop area, quantity harvested, and total income per season.

**7. Offline Rule-Based Alerts** — Detects anomalies (e.g., no irrigation logged for 12 days) using local rules — no cloud required.

**8. Duplicate Detection** — Prevents double-entry of the same scanned bill or receipt.

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit / React |
| Backend | FastAPI |
| OCR | Tesseract OCR |
| Audio Transcription | Whisper.cpp |
| Local LLM | TinyLlama GGUF / Phi-3 Mini GGUF / Qwen2.5 3B GGUF |
| LLM Inference Engine | llama.cpp |
| Database | SQLite |
| Image Processing | OpenCV |
| PDF Extraction | PyMuPDF |
| Charts & Dashboards | Plotly / Matplotlib |

---

## ✅ Hackathon Compliance

| Requirement | How Raithu Mitra Meets It |
|---|---|
| Offline-First | All inference runs locally; zero external API calls |
| CPU-First AI | Quantized GGUF models optimized for CPU via llama.cpp |
| Multi-modal Input | Images, PDFs, and voice recordings all supported |
| Structured Transformation | OCR/transcripts → validated JSON → SQLite schema |
| Local Storage | SQLite with no cloud sync |
| Graceful Failure & Caching | Input queue + cached OCR/transcription results on failure |
| No External APIs | Tesseract, Whisper.cpp, llama.cpp — fully local stack |

---

## 🚀 Quick Start

```bash
# Clone the repository
git clone https://github.com/your-org/raithu-mitra.git
cd raithu-mitra

# Install dependencies
pip install -r requirements.txt

# Download quantized LLM model (GGUF)
# Place model in models/ directory (see agents.md for recommended models)

# Initialize the database
python setup_db.py

# Launch the app
streamlit run app.py
```

> See `user_manual.md` for detailed usage instructions and `agents.md` for AI model configuration.

---

## 📂 Project Structure

```
raithu-mitra/
├── app.py                  # Main Streamlit entry point
├── setup_db.py             # Database initialization
├── requirements.txt
├── models/                 # GGUF model files (not committed to git)
├── src/
│   ├── ocr/                # Tesseract OCR pipeline
│   ├── audio/              # Whisper.cpp transcription
│   ├── llm/                # Local LLM inference & JSON extraction
│   ├── db/                 # SQLite ORM and queries
│   ├── reports/            # Expense, yield, and timeline generators
│   └── alerts/             # Offline rule engine
├── data/                   # Sample test inputs
├── docs/
│   ├── user_manual.md
│   ├── agents.md
│   └── contributing.md
└── tests/
```

---

## 📜 License

MIT License. See `LICENSE` for details.

---

## 🙏 Acknowledgements

Built with ❤️ for Indian farmers — especially in Telangana and Andhra Pradesh — where *raithu* means everything.