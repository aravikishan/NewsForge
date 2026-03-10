#!/usr/bin/env bash
# NewsForge -- start script
set -euo pipefail

PORT="${NEWSFORGE_PORT:-8014}"
HOST="${NEWSFORGE_HOST:-0.0.0.0}"

echo "========================================"
echo "  NewsForge - Digital Publishing CMS"
echo "  Starting on http://${HOST}:${PORT}"
echo "========================================"

# Create instance directory for SQLite
mkdir -p instance

# Run with uvicorn
exec uvicorn app:app --host "$HOST" --port "$PORT" --reload
