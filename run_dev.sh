#!/usr/bin/env bash
# Run the full stack locally: api + worker + frontend. Ctrl-C tears everything down.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . .env
  set +a
fi

VENV_PY="${VENV_PY:-.venv/bin/python}"
if [ ! -x "$VENV_PY" ]; then
  VENV_PY="$(command -v python3)"
fi

mkdir -p data data/rag data/cache data/ingested/institutional_docs logs

pids=()
cleanup() {
  trap - EXIT INT TERM
  echo "[run_dev] shutting down..."
  for pid in "${pids[@]:-}"; do
    [ -z "$pid" ] && continue
    if kill -0 "$pid" 2>/dev/null; then
      pkill -TERM -P "$pid" 2>/dev/null || true
      kill -TERM "$pid" 2>/dev/null || true
    fi
  done
  # give children ~2s to exit cleanly, then SIGKILL anything still alive
  for _ in 1 2 3 4; do
    alive=0
    for pid in "${pids[@]:-}"; do
      [ -z "$pid" ] && continue
      if kill -0 "$pid" 2>/dev/null; then alive=1; break; fi
    done
    [ "$alive" = "0" ] && break
    sleep 0.5
  done
  for pid in "${pids[@]:-}"; do
    [ -z "$pid" ] && continue
    if kill -0 "$pid" 2>/dev/null; then
      pkill -KILL -P "$pid" 2>/dev/null || true
      kill -KILL "$pid" 2>/dev/null || true
    fi
  done
  exit 0
}
trap cleanup EXIT INT TERM

"$VENV_PY" -m uvicorn app.api.app:app \
  --host "${APP_HOST:-127.0.0.1}" --port "${APP_PORT:-8000}" \
  >"logs/api.log" 2>&1 &
api_pid=$!
pids+=("$api_pid")
echo "[run_dev] api  pid=$api_pid  → logs/api.log"

"$VENV_PY" -m app.worker.worker_main \
  >"logs/worker.log" 2>&1 &
worker_pid=$!
pids+=("$worker_pid")
echo "[run_dev] worker pid=$worker_pid  → logs/worker.log"

if [ -d frontend/node_modules ]; then
  (cd frontend && npm run dev >"../logs/frontend.log" 2>&1) &
  fe_pid=$!
  pids+=("$fe_pid")
  echo "[run_dev] frontend pid=$fe_pid  → logs/frontend.log"
else
  echo "[run_dev] frontend/node_modules missing; skipping. Run: cd frontend && npm install"
fi

wait
