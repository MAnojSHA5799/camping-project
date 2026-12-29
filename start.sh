#!/usr/bin/env bash
set -e

echo "Starting GetHyrd AI Intelligence Agent..."
echo "Backend: http://127.0.0.1:8000"
echo "Frontend: http://127.0.0.1:5173"

(cd backend && .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

(cd frontend && npm run dev) &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true" EXIT
wait

