set -eu
cd "$(dirname "$0")/.."
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir backend/app &
api=$!
frontend/node_modules/.bin/vite frontend &
web=$!
trap 'kill "$api" "$web" 2>/dev/null || true' EXIT
trap 'exit 0' INT TERM
while kill -0 "$web" && kill -0 "$api"; do sleep 1; done
