# syntax=docker/dockerfile:1
# -----------------------------------------------------------------------
# Raithu Mitra — Dockerfile
#
# CPU-only, offline-first container. Runs the Streamlit frontend by
# default; the backend (OCR/ASR/LLM/DB) is bundled in and imported
# directly by frontend/src/pipeline.py.
#
# NOTE: AI models (Phi-3 Mini GGUF + Whisper ggml) are NOT baked into
# this image to keep it lean. Download them once into a mounted volume:
#   docker compose run --rm app python backend/scripts/download_models.py
# or bake them in yourself if you need a fully self-contained image.
# -----------------------------------------------------------------------

FROM python:3.11-slim AS base

# Prevent Python from writing .pyc files / buffering stdout
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    DEBIAN_FRONTEND=noninteractive

# -----------------------------------------------------------------------
# System dependencies
#   - tesseract-ocr + Telugu/Hindi language packs (OCR)
#   - ffmpeg (audio format conversion for Whisper)
#   - build-essential + cmake (llama-cpp-python compiles from source)
# -----------------------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-tel \
    tesseract-ocr-hin \
    ffmpeg \
    build-essential \
    cmake \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# -----------------------------------------------------------------------
# Python dependencies (separate layer for better cache reuse)
# -----------------------------------------------------------------------
COPY backend/requirements.txt ./backend/requirements.txt
COPY frontend/requirements.txt ./frontend/requirements.txt

# Force llama-cpp-python to build CPU-only (no CUDA)
ENV CMAKE_ARGS="-DLLAMA_CUBLAS=off -DGGML_CUDA=off"

RUN pip install --no-cache-dir -r backend/requirements.txt \
    && pip install --no-cache-dir -r frontend/requirements.txt

# -----------------------------------------------------------------------
# Application code
# -----------------------------------------------------------------------
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY data/ ./data/

# Non-root user for security
RUN useradd --create-home --uid 1000 raithu \
    && mkdir -p /app/backend/data /app/backend/models /app/uploads \
    && chown -R raithu:raithu /app
USER raithu

# Streamlit (frontend) port
EXPOSE 8501
# Optional FastAPI (backend) port — only used if you run run_api.py
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Default command: run the Streamlit frontend.
# (frontend/app.py auto-detects backend/ and falls back to mock data
#  if models haven't been downloaded yet.)
CMD ["streamlit", "run", "frontend/app.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true"]