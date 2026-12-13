#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$ROOT/.dev-logs"
API_URL="${VITE_API_URL:-http://127.0.0.1:8000}"
UI_URL="http://127.0.0.1:5173"
DOCS_URL="${API_URL}/docs"

PID_API=""
PID_UI=""
PID_CONVEX=""
STARTED_API=0
STARTED_UI=0
STARTED_CONVEX=0

load_env_file() {
  local file="$1"
  if [[ -f "$file" ]]; then
    set -a
    # shellcheck disable=SC1090
    source "$file"
    set +a
  fi
}

cleanup() {
  local code=$?
  trap - EXIT INT TERM
  if [[ "$STARTED_CONVEX" -eq 1 || "$STARTED_UI" -eq 1 || "$STARTED_API" -eq 1 ]]; then
    echo
    echo "dev.sh: stopping processes this script started (Ctrl+C)..."
    [[ -n "$PID_CONVEX" ]] && kill "$PID_CONVEX" 2>/dev/null || true
    [[ -n "$PID_UI" ]] && kill "$PID_UI" 2>/dev/null || true
    [[ -n "$PID_API" ]] && kill "$PID_API" 2>/dev/null || true
    wait 2>/dev/null || true
  fi
  exit "$code"
}

trap cleanup EXIT INT TERM

open_url() {
  local url="$1"
  if command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$url" >/dev/null 2>&1 || true
  elif command -v open >/dev/null 2>&1; then
    open "$url" >/dev/null 2>&1 || true
  else
    echo "dev.sh: open manually: $url"
  fi
}

http_ok() {
  local url="$1"
  curl -fsS --max-time 2 "$url" >/dev/null 2>&1
}

api_is_ours() {
  local body
  body="$(curl -fsS --max-time 2 "${API_URL}/health" 2>/dev/null)" || return 1
  [[ "$body" == *'"status":"ok"'* ]] || [[ "$body" == *'"status": "ok"'* ]]
}

ui_is_up() {
  http_ok "$UI_URL/"
}

port_busy() {
  local port="$1"
  if command -v ss >/dev/null 2>&1; then
    ss -ltn "sport = :$port" 2>/dev/null | grep -q ":$port"
    return $?
  fi
  if command -v lsof >/dev/null 2>&1; then
    lsof -iTCP:"$port" -sTCP:LISTEN -t >/dev/null 2>&1
    return $?
  fi
  return 1
}

wait_for_url() {
  local url="$1"
  local label="$2"
  local i
  for i in $(seq 1 60); do
  if http_ok "$url"; then
      echo "dev.sh: $label ready ($url)"
      return 0
    fi
    sleep 0.5
  done
  echo "dev.sh: timed out waiting for $label ($url). See $LOG_DIR/"
  return 1
}

load_env_file "$ROOT/.env"
load_env_file "$ROOT/.env.local"
export VITE_API_URL="${VITE_API_URL:-http://127.0.0.1:8000}"

mkdir -p "$LOG_DIR"

if ! (cd "$ROOT/frontend" && npm ls --depth=0 --include=dev >/dev/null 2>&1); then
  echo "dev.sh: restoring missing or mismatched frontend dependencies..."
  (cd "$ROOT/frontend" && npm ci --include=dev --no-audit --no-fund)
fi

BACKEND_PY=""
if [[ -x "$ROOT/backend/.venv/bin/python" ]]; then
  BACKEND_PY="$ROOT/backend/.venv/bin/python"
  # Keep editable installs current (e.g. convex added after the venv was first created).
  "$BACKEND_PY" -m pip install -q -e "$ROOT/backend"
  if ! "$BACKEND_PY" -c "import ai_layer" 2>/dev/null; then
    echo "dev.sh: installing AI layer into backend venv..."
    "$BACKEND_PY" -m pip install -q -e "$ROOT/pipeline/ai[live]"
  fi
elif command -v fastapi >/dev/null 2>&1; then
  BACKEND_PY="system"
else
  echo "dev.sh: creating backend venv and installing dependencies..."
  python3 -m venv "$ROOT/backend/.venv"
  "$ROOT/backend/.venv/bin/pip" install -q -e "$ROOT/backend"
  "$ROOT/backend/.venv/bin/pip" install -q -e "$ROOT/pipeline/ai[live]"
  BACKEND_PY="$ROOT/backend/.venv/bin/python"
fi

if port_busy 8000; then
  if api_is_ours; then
    echo "dev.sh: API already running at $API_URL"
  else
    echo "dev.sh: port 8000 is in use by another process (not this API /health)."
    exit 1
  fi
else
  echo "dev.sh: starting FastAPI on $API_URL"
  if [[ "$BACKEND_PY" == "system" ]]; then
    (cd "$ROOT/backend" && fastapi dev app/main.py --host 127.0.0.1 --port 8000) \
      >>"$LOG_DIR/api.log" 2>&1 &
  else
    (cd "$ROOT/backend" && "$BACKEND_PY" -m fastapi dev app/main.py --host 127.0.0.1 --port 8000) \
      >>"$LOG_DIR/api.log" 2>&1 &
  fi
  PID_API=$!
  STARTED_API=1
  wait_for_url "${API_URL}/health" "API"
fi

SCHEMA_FILE="$ROOT/convex/schema.ts"
_worker_secret="${WORKER_SECRET:-}"
if [[ -z "${_worker_secret//[[:space:]]/}" ]]; then
  if command -v openssl >/dev/null 2>&1; then
    _worker_secret="$(openssl rand -hex 24)"
    echo "WORKER_SECRET=${_worker_secret}" >>"$ROOT/.env.local"
    export WORKER_SECRET="$_worker_secret"
    echo "dev.sh: generated WORKER_SECRET in .env.local"
    if [[ -n "${CONVEX_DEPLOYMENT:-}" ]]; then
      (cd "$ROOT" && npx --prefix frontend convex env set WORKER_SECRET "$_worker_secret" </dev/null) \
        >>"$LOG_DIR/convex-env.log" 2>&1 || true
    fi
  else
    echo "dev.sh: warning — WORKER_SECRET is not set and openssl is missing."
  fi
fi

if [[ -f "$SCHEMA_FILE" ]] && [[ -n "${CONVEX_DEPLOYMENT:-}${CONVEX_URL:-}" ]]; then
  echo "dev.sh: starting Convex dev (deployment: ${CONVEX_DEPLOYMENT:-local})"
  (cd "$ROOT" && npx --prefix frontend convex dev </dev/null) >>"$LOG_DIR/convex.log" 2>&1 &
  PID_CONVEX=$!
  STARTED_CONVEX=1
  echo "dev.sh: Convex logs: $LOG_DIR/convex.log"
  for i in $(seq 1 120); do
    load_env_file "$ROOT/.env.local"
    if [[ -n "${CONVEX_URL:-}" ]]; then
      break
    fi
    sleep 0.5
  done
elif [[ -n "${CONVEX_DEPLOYMENT:-}" ]]; then
  echo "dev.sh: skipping Convex — $SCHEMA_FILE missing (only schema.placeholder.ts present)."
elif [[ -f "$SCHEMA_FILE" ]]; then
  echo "dev.sh: skipping Convex — set CONVEX_DEPLOYMENT in .env to enable."
else
  echo "dev.sh: skipping Convex — no convex/schema.ts and no CONVEX_DEPLOYMENT."
fi

load_env_file "$ROOT/.env.local"
_vite_convex_url="${VITE_CONVEX_URL:-}"
_convex_url="${CONVEX_URL:-}"
if [[ -z "${_vite_convex_url//[[:space:]]/}" ]] && [[ -n "${_convex_url//[[:space:]]/}" ]]; then
  export VITE_CONVEX_URL="$_convex_url"
fi

if port_busy 5173; then
  if ui_is_up; then
    echo "dev.sh: Vite already running at $UI_URL"
  else
    echo "dev.sh: port 5173 is in use by another process (not this Vite dev server)."
    exit 1
  fi
else
  echo "dev.sh: starting Vite on $UI_URL"
  (cd "$ROOT/frontend" && npm run dev -- --host 127.0.0.1 --port 5173 --strictPort) \
    >>"$LOG_DIR/frontend.log" 2>&1 &
  PID_UI=$!
  STARTED_UI=1
  wait_for_url "$UI_URL/" "frontend"
fi

open_url "$UI_URL"
open_url "$DOCS_URL"

echo "dev.sh: running (Ctrl+C to stop)"
echo "  UI:    $UI_URL"
echo "  API:   $API_URL"
echo "  Docs:  $DOCS_URL"
echo "  Logs:  $LOG_DIR/"
if [[ "$STARTED_CONVEX" -eq 1 ]]; then
  echo "  Convex: $LOG_DIR/convex.log"
fi

while true; do
  if [[ "$STARTED_API" -eq 1 ]] && ! kill -0 "$PID_API" 2>/dev/null; then
    echo "dev.sh: API process exited. See $LOG_DIR/api.log"
    exit 1
  fi
  if [[ "$STARTED_UI" -eq 1 ]] && ! kill -0 "$PID_UI" 2>/dev/null; then
    echo "dev.sh: frontend process exited. See $LOG_DIR/frontend.log"
    exit 1
  fi
  if [[ "$STARTED_CONVEX" -eq 1 ]] && ! kill -0 "$PID_CONVEX" 2>/dev/null; then
    echo "dev.sh: Convex process exited. See $LOG_DIR/convex.log"
    exit 1
  fi
  sleep 2
done
