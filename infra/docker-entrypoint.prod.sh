#!/bin/sh
set -e

echo "[entrypoint] Running Alembic migrations..."
alembic upgrade head

echo "[entrypoint] Running seed scripts..."
python -m apps.api.seed.policies

echo "[entrypoint] Starting Uvicorn (production)..."
exec uvicorn apps.api.main:app \
  --host 0.0.0.0 \
  --port "${API_PORT:-8000}" \
  --workers "${UVICORN_WORKERS:-1}"
