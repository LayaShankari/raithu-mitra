"""
scripts/download_models.py
---------------------------
One-time model download for Raithu Mitra.

Downloads:
  1. Phi-3 Mini 4K Instruct — GGUF Q4_K_M quantisation (~2.2 GB)
     Source: Hugging Face — microsoft/Phi-3-mini-4k-instruct-gguf
  2. Whisper ggml-small — multilingual (~466 MB)
     Source: ggerganov/whisper.cpp model repository

Usage:
    python scripts/download_models.py
    python scripts/download_models.py --models-dir /custom/models
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import sys
from pathlib import Path
from typing import TypedDict

import requests
from tqdm import tqdm

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Model registry
# ---------------------------------------------------------------------------


class ModelSpec(TypedDict):
    name: str
    filename: str
    subdir: str
    url: str
    sha256: str | None


MODELS: list[ModelSpec] = [
    {
        "name": "Phi-3 Mini GGUF (Q4_K_M)",
        "filename": "phi-3-mini-4k-instruct.Q4_K_M.gguf",
        "subdir": "llm",
        "url": (
            "https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf"
            "/resolve/main/Phi-3-mini-4k-instruct-q4.gguf"
        ),
        "sha256": None,  # Fill in after first download for integrity checks
    },
    {
        "name": "Whisper ggml-small (multilingual)",
        "filename": "ggml-small.bin",
        "subdir": "whisper",
        "url": ("https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin"),
        "sha256": "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b",  # pragma: allowlist secret
    },
]


# ---------------------------------------------------------------------------
# Download logic
# ---------------------------------------------------------------------------


def download_file(url: str, dest: Path, expected_sha256: str | None = None) -> None:
    if dest.exists():
        logger.info("  ✓ Already exists: %s", dest.name)
        if expected_sha256:
            _verify_sha256(dest, expected_sha256)
        return

    logger.info("  ↓ Downloading %s …", dest.name)
    dest.parent.mkdir(parents=True, exist_ok=True)

    resp = requests.get(url, stream=True, timeout=60)
    resp.raise_for_status()

    total = int(resp.headers.get("content-length", 0))
    with (
        open(dest, "wb") as f,
        tqdm(total=total, unit="B", unit_scale=True, desc=dest.name, ncols=80) as bar,
    ):
        for chunk in resp.iter_content(chunk_size=1 << 16):
            if chunk:
                f.write(chunk)
                bar.update(len(chunk))

    if expected_sha256:
        _verify_sha256(dest, expected_sha256)

    logger.info("  ✓ Saved: %s", dest)


def _verify_sha256(path: Path, expected: str) -> None:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    actual = h.hexdigest()
    if actual != expected:
        raise ValueError(
            f"SHA-256 mismatch for {path.name}!\n"
            f"  Expected: {expected}\n"
            f"  Got:      {actual}\n"
            "The file may be corrupt. Delete it and re-run this script."
        )
    logger.info("  ✓ SHA-256 verified: %s", path.name)


def main(models_dir: Path) -> None:
    logger.info("Downloading models to: %s", models_dir)
    for model in MODELS:
        logger.info("\n[%s]", model["name"])
        dest = models_dir / model["subdir"] / model["filename"]
        try:
            download_file(model["url"], dest, expected_sha256=model["sha256"])
        except Exception as exc:
            logger.error("  ✗ Failed to download %s: %s", model["filename"], exc)
            sys.exit(1)
    logger.info("\nAll models ready. Run `python setup_db.py` next if you haven't already.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download offline AI models for Raithu Mitra.")
    parser.add_argument(
        "--models-dir",
        default=str(Path(__file__).parent.parent / "models"),
        help="Directory to store downloaded model files (default: ../models/)",
    )
    args = parser.parse_args()
    main(Path(args.models_dir))
