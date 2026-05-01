#!/usr/bin/env bash
# Run the full stack locally: api + worker + frontend. Ctrl-C tears everything down.
#
# Usage: ./run_dev.sh [--debug|-d] [--no-auto]
#   --debug    APP_LOG_LEVEL=DEBUG (per-message agent traces in logs/api.log)
#   --no-auto  APP_AUTO_AGENT=false: server runs but does NOT triage messages or fire scheduled
#              skills. Chat endpoint still works. Useful for offline UI work or operating under a
#              tight Anthropic rate-limit budget.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

debug=0
no_auto=0
for arg in "$@"; do
  case "$arg" in
    --debug|-d) debug=1 ;;
    --no-auto) no_auto=1 ;;
    -h|--help)
      sed -n '2,8p' "$0"
      exit 0
      ;;
    *)
      echo "[run_dev] unknown flag: $arg" >&2
      exit 2
      ;;
  esac
done

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . .env
  set +a
fi

if [ "$debug" = "1" ]; then
  export APP_LOG_LEVEL=DEBUG
  echo "[run_dev] debug logging on (APP_LOG_LEVEL=DEBUG)"
fi

if [ "$no_auto" = "1" ]; then
  export APP_AUTO_AGENT=false
  echo "[run_dev] auto-agent OFF (APP_AUTO_AGENT=false): no triage, no scheduled skills"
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

if [ "$debug" = "1" ]; then
  echo "[run_dev] tailing logs/api.log + logs/worker.log (--debug)"
  tail -F logs/api.log logs/worker.log &
  pids+=("$!")
fi

wait
