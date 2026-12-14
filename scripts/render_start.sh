#!/usr/bin/env bash
set -o errexit

cd backend
export PYTHONPATH="$(pwd)"
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-10000}"
