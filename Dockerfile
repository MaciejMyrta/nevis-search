# syntax=docker/dockerfile:1
FROM python:3.13.18-slim-bookworm

WORKDIR /app
ENV PYTHONUNBUFFERED=1

RUN python -m pip install --no-cache-dir \
    --index-url https://download.pytorch.org/whl/cpu \
    "torch==2.15.0+cpu"

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

RUN --mount=type=cache,target=/root/.cache/huggingface <<'SH'
python - <<'PY'
from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/multi-qa-MiniLM-L6-cos-v1",
    revision="b207367332321f8e44f96e224ef15bc607f4dbf0",
    device="cpu",
)
model.save_pretrained("/opt/nevis/embedder")
PY
SH

ENV EMBEDDING_MODEL_PATH=/opt/nevis/embedder \
    HF_HUB_OFFLINE=1

COPY . .