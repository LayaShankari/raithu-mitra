# 📖 Raithu Mitra — User Manual

> **భాష:** This manual is written in English. A Telugu version (`user_manual_te.md`) is planned for a future release.

---

## Welcome to Raithu Mitra 🌾

Raithu Mitra is your **offline farming assistant**. It helps you:

- Digitize bills, receipts, and handwritten farm notebooks using your phone or laptop camera
- Record farm activities by simply speaking in Telugu or Hindi
- Search your records anytime — even without internet
- Generate expense and yield reports for your crops

**You do not need the internet. Everything works on your device.**

---

## 📋 Table of Contents

1. [Installation](#1-installation)
2. [First-Time Setup](#2-first-time-setup)
3. [Home Screen Overview](#3-home-screen-overview)
4. [Scanning a Bill or Receipt](#4-scanning-a-bill-or-receipt)
5. [Scanning a Handwritten Notebook](#5-scanning-a-handwritten-notebook)
6. [Recording a Voice Note](#6-recording-a-voice-note)
7. [Uploading a PDF Document](#7-uploading-a-pdf-document)
8. [Viewing and Searching Records](#8-viewing-and-searching-records)
9. [Expense Report](#9-expense-report)
10. [Yield Report](#10-yield-report)
11. [Farm Timeline](#11-farm-timeline)
12. [Alerts](#12-alerts)
13. [Editing a Record](#13-editing-a-record)
14. [Backing Up Your Data](#14-backing-up-your-data)
15. [Troubleshooting](#15-troubleshooting)
16. [FAQs](#16-faqs)

---

## 1. Installation

### System Requirements

| Item | Minimum | Recommended |
|---|---|---|
| Operating System | Windows 10 / Ubuntu 20.04 / macOS 12 | Ubuntu 22.04 |
| RAM | 4 GB | 8 GB |
| Storage | 5 GB free | 10 GB free |
| Processor | Intel Core i3 / AMD Ryzen 3 | Intel Core i5 or better |
| Internet | Not required after setup | — |

### Step 1: Install Python

If Python is not installed:
- Download from: https://www.python.org/downloads/
- Choose Python 3.10 or later
- During installation, check **"Add Python to PATH"**

### Step 2: Install Tesseract OCR

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-tel tesseract-ocr-hin
```

**Windows:**
- Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
- Install and note the installation path (e.g., `C:\Program Files\Tesseract-OCR\`)

**macOS:**
```bash
brew install tesseract tesseract-lang
```

### Step 3: Install Raithu Mitra

```bash
# Download the project
git clone https://github.com/your-org/raithu-mitra.git
cd raithu-mitra

# Install required packages
pip install -r requirements.txt
```

### Step 4: Download the AI Model

The LLM (language model) needs to be downloaded once. After that, it works offline.

```bash
python scripts/download_models.py
```

This downloads approximately **2.5 GB** of model files. Do this while you have internet access — you won't need it again.

### Step 5: Set Up the Database

```bash
python setup_db.py
```

This creates the local SQLite database (`data/raithu_mitra.db`) where all your farm records will be stored.

### Step 6: Launch the App

```bash
streamlit run app.py
```

The app will open in your web browser at `http://localhost:8501`. **You don't need the internet for this — it's a local web page on your computer.**

---

## 2. First-Time Setup

When you open Raithu Mitra for the first time, you'll be asked to set up your farmer profile.

### Add Your Profile

Fill in:
- **Your Name** (e.g., Ramaiah Reddy)
- **Village Name** (e.g., Nalgonda)
- **Number of fields/plots** you want to track

### Add Your Fields

For each field/plot, enter:
- **Field Name** (e.g., "Field 1" or "Back Field" or "Gunta near tank")
- **Area in Acres** (e.g., 2.5)
- **Soil Type** (select from: Red, Black, Sandy, Loamy, Clay)

You can add more fields later from the Settings page.

---

## 3. Home Screen Overview

```
┌─────────────────────────────────────────┐
│  🌾 Raithu Mitra           [⚙️ Settings] │
├─────────────────────────────────────────┤
│                                         │
│  ┌──────────┐  ┌──────────┐            │
│  │ 📷 Scan  │  │ 🎤 Voice │            │
│  │  Image   │  │   Note   │            │
│  └──────────┘  └──────────┘            │
│                                         │
│  ┌──────────┐  ┌──────────┐            │
│  │ 📄 Upload│  │ 🔍 Search│            │
│  │   PDF    │  │ Records  │            │
│  └──────────┘  └──────────┘            │
│                                         │
├─────────────────────────────────────────┤
│  📊 Recent Activity                     │
│  June 28 — Fertilizer: Cotton, Field 2  │
│  June 25 — Sowing: Rice, Field 1       │
│                                         │
│  ⚠️ Alerts (1)                          │
│  Field 3 — No irrigation for 14 days   │
└─────────────────────────────────────────┘
```

---

## 4. Scanning a Bill or Receipt

Use this when you have a fertilizer bill, seed receipt, pesticide invoice, or any printed document.

### Steps

1. Click **📷 Scan Image** on the home screen.
2. Click **Upload Image** and select the photo from your device.
   - Or: if your device has a camera, click **Take Photo**.
3. Make sure the image is:
   - **Well-lit** (no shadows over the text)
   - **Flat** (the paper should not be bent or crumpled)
   - **Fully visible** (all edges of the bill should be in the frame)
4. Click **Process**.
5. The app will read the bill and show you the extracted information:
   - Item name (fertilizer/seed/pesticide)
   - Quantity
   - Amount paid (₹)
   - Date
6. **Review the details.** If anything is wrong, you can correct it.
7. Select the **Field** and **Crop** this expense belongs to.
8. Click **Save Record**.

### Tips for Better Scanning

| Do This ✅ | Avoid This ❌ |
|---|---|
| Photograph in natural daylight | Photographing in dim light |
| Keep the paper flat on a surface | Holding the paper in the air |
| Take the photo straight above | Taking at an angle |
| Make sure text is fully visible | Cutting off the edges |

---

## 5. Scanning a Handwritten Notebook

This works for handwritten records in notebooks or diaries.

### Steps

1. Click **📷 Scan Image**.
2. Upload a clear photo of the notebook page.
3. Click **Process**.
4. The app extracts:
   - Field name
   - Crop name
   - Date
   - Activity (sowing, fertilizer, irrigation, etc.)
   - Expense amount
5. Review, correct if needed, and click **Save Record**.

### ⚠️ Important Notes on Handwriting

- The AI reads printed/neat handwriting better than cursive writing.
- Very faint pencil writing may not be read correctly.
- If the text is in Telugu script, make sure the image is clear and high-resolution.
- You can always correct any mistakes before saving.

---

## 6. Recording a Voice Note

Use this when you want to quickly log an activity by speaking — no need to type or photograph anything.

### Steps

1. Click **🎤 Voice Note** on the home screen.
2. Select your language: **Telugu**, **Hindi**, or **English**.
3. Click **Start Recording**.
4. Speak clearly and describe what happened. Examples:

   > *"నేను నిన్న నా పత్తి పొలంలో 40 కిలోల యూరియా వేశాను."*
   > *(Yesterday I applied 40 kg of urea in my cotton field.)*

   > *"Aaj maine tamatar ke khet mein keetnashak confidor ka chhidkav kiya."*
   > *(Today I sprayed pesticide Confidor on my tomato field.)*

   > *"Field 1 mein aaj irrigation ki."*

5. Click **Stop Recording**.
6. The app transcribes your voice and shows what it understood.
7. Review the extracted record details.
8. Select the **Field** if not auto-detected.
9. Click **Save Record**.

### Tips for Voice Notes

- Speak slowly and clearly.
- Mention the **field name**, **crop**, **activity**, and **quantity** in your note.
- Avoid background noise (wind, machinery) when recording.
- Recording length: 5 seconds to 2 minutes.

---

## 7. Uploading a PDF Document

Use this for PDF copies of bills, government forms, or crop insurance documents.

### Steps

1. Click **📄 Upload PDF**.
2. Select the PDF file from your device.
3. Click **Process**.
4. The app reads each page and extracts relevant farm record data.
5. Review and save each extracted record.

> PDFs with clear typed text work best. Scanned PDFs (photos saved as PDF) may have lower accuracy.

---

## 8. Viewing and Searching Records

### View All Records

Click **🔍 Search Records** → Select **View All** to see every record saved.

### Search by Category

Use the filters to narrow down:

| Filter | Example |
|---|---|
| Crop | Show only Cotton records |
| Field | Show only Field 2 records |
| Activity | Show all Fertilizer applications |
| Date Range | Show records from June 1 – June 30 |
| Item | Search for "Urea" |

### Example Searches

- *Show all fertilizer purchases for Cotton*
- *Show all expenses for Field 1 this season*
- *Show when I last sprayed pesticide on Rice*
- *Total spent on seeds this year*

---

## 9. Expense Report

The Expense Report shows a breakdown of all money spent per crop.

### How to Generate

1. Go to **📊 Reports** → **Expense Report**.
2. Select:
   - **Crop** (e.g., Cotton)
   - **Season / Date Range** (e.g., Kharif 2026)
3. Click **Generate Report**.

### Sample Report

```
Cotton — Kharif 2026 (Field 2, 3 Acres)

Category        Amount
─────────────────────
Seeds           ₹3,500
Fertilizer      ₹2,200
Pesticide       ₹1,800
Irrigation      ₹500
Labour          ₹2,000
─────────────────────
TOTAL           ₹10,000
```

You can export this report as a **PDF** to share with a bank or government office.

---

## 10. Yield Report

The Yield Report shows how much you harvested and what you earned.

### How to Generate

1. Go to **📊 Reports** → **Yield Report**.
2. Select the crop and season.
3. Click **Generate Report**.

### Sample Report

```
Cotton — Kharif 2026

Area:           3 Acres
Yield:          18 Quintals (6 Q/acre)
Selling Price:  ₹6,000/Quintal
─────────────────────────────────────
Total Income:   ₹1,08,000
Total Expense:  ₹10,000
Net Profit:     ₹98,000
```

---

## 11. Farm Timeline

The Farm Timeline shows all activities for a crop in chronological order — from sowing to harvest.

### How to View

Go to **📅 Timeline** → Select **Crop** and **Field**.

### Example Timeline

```
June 1    🌱 Seed Purchased — Bunny Bt Cotton (₹3,500)
June 5    🌾 Sowing — 3 Acres, Field 2
June 20   💧 Irrigation — 2 hours
June 25   🧪 Fertilizer — Urea 50 kg (₹1,850)
July 10   🧴 Pesticide — Confidor 200 ml (₹600)
July 20   💧 Irrigation — 2 hours
October   🌾 Harvest — 18 Quintals
```

---

## 12. Alerts

Raithu Mitra monitors your records and notifies you when something needs attention.

### How Alerts Work

Alerts appear on the **Home Screen** and in the **🔔 Alerts** tab. They are generated by simple rules — no internet needed.

### Alert Examples

| Alert | What It Means |
|---|---|
| ⚠️ No irrigation logged for 14 days | Your Field 3 Cotton may need water |
| ℹ️ Cotton harvest window approaching | Sowing was 120 days ago; harvest expected |
| ⚠️ No activity in Field 1 for 60 days | Is this field currently active? |

Alerts are informational — they do not make any changes to your records automatically. You decide what to do.

---

## 13. Editing a Record

If a scanned record has a mistake, you can correct it.

### Steps

1. Go to **🔍 Search Records**.
2. Find the record you want to edit.
3. Click **✏️ Edit** next to the record.
4. Make your corrections.
5. Click **Update Record**.

All changes are saved locally and logged with a timestamp.

---

## 14. Backing Up Your Data

All your data is stored in a single file: `data/raithu_mitra.db`

### Manual Backup

```bash
cp data/raithu_mitra.db backup/raithu_mitra_backup_$(date +%Y%m%d).db
```

Or copy this file to a USB drive or external hard disk to keep a backup.

### Restore from Backup

```bash
cp backup/raithu_mitra_backup_20260628.db data/raithu_mitra.db
```

> ⚠️ Restoring will replace all current data with the backup. Only do this if you're sure.

---

## 15. Troubleshooting

### App does not start

- Make sure Python is installed: `python --version`
- Make sure dependencies are installed: `pip install -r requirements.txt`
- Run again: `streamlit run app.py`

### OCR result is incorrect or empty

- Check that Tesseract is installed: `tesseract --version`
- For Telugu text, verify Telugu language pack: `tesseract --list-langs | grep tel`
- Improve image quality: better lighting, flat surface, no blur

### Voice recording does not work

- Make sure your microphone is connected and allowed in browser settings.
- Check that Whisper model is downloaded: `ls models/whisper/`
- Try speaking louder and closer to the microphone.

### LLM extraction gives wrong JSON

- The Phi-3 Mini model gives best results. Check it is downloaded: `ls models/llm/`
- Very short inputs (1-2 words) may not extract correctly. Provide full sentences.
- Manually correct and save the record — the correction helps future quality evaluation.

### Database error

- Check the database exists: `ls data/raithu_mitra.db`
- If missing, re-run: `python setup_db.py`

---

## 16. FAQs

**Q: Do I need the internet to use this app?**
A: No. After the one-time model download during installation, the app works fully offline.

**Q: Can multiple farmers use the same device?**
A: Yes. Each farmer can have a separate profile in the app, and records are kept separate.

**Q: What languages are supported for voice notes?**
A: Telugu, Hindi, and English. More languages can be added in future updates.

**Q: How secure is my data?**
A: All data stays on your local device in a SQLite database file. Nothing is sent to any server.

**Q: What if I take a blurry photo?**
A: The app will show a low-confidence warning and allow you to re-upload a clearer image. The record will not be auto-saved until you confirm the extracted data.

**Q: Can I use this on a mobile phone?**
A: The current version runs on laptops and desktops. A mobile version is planned for a future release.

**Q: How do I share a report with a bank or government officer?**
A: From any report page, click **Export as PDF**. You can then print or share the PDF file.

**Q: What if the LLM extracts a wrong crop name?**
A: You can correct any field before saving. The app also suggests the nearest match from a known crops list.

---

## 📞 Support

If you face issues not covered here, please raise a GitHub issue at:
`https://github.com/your-org/raithu-mitra/issues`

Include:
- What you were doing
- What went wrong (screenshot if possible)
- Your operating system and Python version

---

*Raithu Mitra — Built for the farmer, by the community. 🌾*