#!/usr/bin/env bash
set -o errexit

echo "=== [1/2] Building Frontend React + 3D GLB SPA ==="
cd frontend
npm install --no-audit --no-fund
npm run build
cd ..

echo "=== [2/2] Installing FastAPI + OpenCV + Neural TTS Backend ==="
pip install --upgrade pip
pip install -r backend/requirements.txt
