# =============================================================================
# WATER ACTION 360 — Unified Full-Stack Production Dockerfile for Render.com
# Builds React + Three.js 3D Frontend AND serves it with FastAPI + OpenCV + Neural TTS
# on a single Render Web Service ($PORT auto-detected, Free & Paid Tier compatible).
# =============================================================================

# Stage 1: Build React + Vite + Three.js Frontend (includes all 23 .glb 3D models)
FROM node:22-alpine AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Stage 2: FastAPI Backend + OpenCV Colorimetry + Neural Vietnamese/English TTS + SPA Static Host
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    espeak-ng \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend/ /app/backend/
COPY --from=frontend-builder /build/frontend/dist /app/frontend/dist

WORKDIR /app/backend
EXPOSE 10000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
