#!/bin/bash
# Start the mock API (fresh temp SQLite DB) + vite preview for E2E.
# Used by playwright.config.js webServer; killed when the run ends.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export DATABASE_URL="sqlite:////tmp/clawhunt-e2e-test.db"
rm -f /tmp/clawhunt-e2e-test.db
"$ROOT/backend/.venv/bin/python" -m uvicorn app.main:app \
  --host 127.0.0.1 --port 8000 --app-dir "$ROOT/backend" &
API_PID=$!
npm --prefix "$ROOT/web" run preview -- --host 127.0.0.1 &
WEB_PID=$!
trap 'kill $API_PID $WEB_PID 2>/dev/null' EXIT
wait
