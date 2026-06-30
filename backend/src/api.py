"""Optional local FastAPI wrapper around the offline backend.

The Streamlit app imports Python functions directly, but this API is useful for
local smoke tests and future UI clients. It makes no outbound network calls.
"""

from __future__ import annotations

import tempfile
from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile
from pydantic import BaseModel

from backend.src.audio import transcribe
from backend.src.assistant import answer_question
from backend.src.db import get_all_records, save_record
from backend.src.llm import extract_structured
from backend.src.ocr import extract_text

app = FastAPI(title="Raithu Mitra Offline Backend", version="0.1.0")


class AssistantQuestion(BaseModel):
    question: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "offline-cpu"}


@app.get("/records")
def records() -> list[dict]:
    return get_all_records()


@app.post("/records")
def create_record(record: dict) -> dict[str, int]:
    return {"id": save_record(record)}


@app.post("/assistant/ask")
def ask_assistant(payload: AssistantQuestion) -> dict[str, str]:
    return {"answer": answer_question(payload.question)}


@app.post("/extract/image")
async def extract_image(file: Annotated[UploadFile, File()]) -> dict:
    suffix = "." + (file.filename or "upload.png").rsplit(".", 1)[-1]
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    raw_text = extract_text(tmp_path)
    record = extract_structured(raw_text)
    record["id"] = save_record(record, source_file_path=tmp_path)
    return {"raw_text": raw_text, "record": record}


@app.post("/extract/audio")
async def extract_audio(
    file: Annotated[UploadFile, File()],
    lang: Annotated[str, Form()] = "te",
) -> dict:
    suffix = "." + (file.filename or "upload.wav").rsplit(".", 1)[-1]
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    raw_text = transcribe(tmp_path, lang=lang)
    record = extract_structured(raw_text)
    record["id"] = save_record(record)
    return {"raw_text": raw_text, "record": record}
