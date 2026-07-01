#!/usr/bin/env bash
# Saga local demo bootstrap.
#
# What this script does (idempotent):
#   1. Ensures .venv exists with Python >= 3.12
#   2. Installs runtime + playwright + media + openai dependencies
#   3. Installs Chromium for Playwright (only when --real is used and cache is missing)
#   4. If --real: reminds you to run scripts/login_wechat.py when no session exists
#   5. Starts the local agent service on http://127.0.0.1:8000
#
# Flags:
#   --simulator   run against the in-memory simulator (default; safe, no browser)
#   --real        run against Playwright + real WeChat editor (needs prior login)
#
# Environment variables you may set BEFORE running:
#   SAGA_PUBLISHING_RUNTIME   simulator | playwright   (default: whatever the flag sets)
#   SAGA_PLAYWRIGHT_USER_DATA path                     (default: ~/.saga/playwright-user-data)
#   SAGA_CONTENT_BRAIN        rule | llm               (default: rule)
#   SAGA_LLM_PROVIDER         openai                   (only openai is wired today)
#   OPENAI_API_KEY            ...                      (needed for llm brain; use your DeepSeek key)
#   OPENAI_BASE_URL           ...                      (e.g. https://api.deepseek.com for DeepSeek)
#   SAGA_OPENAI_MODEL         model id                 (default: gpt-4o-mini; DeepSeek: deepseek-chat)
#   SAGA_TEMPLATE_COVER       0 | 1                    (default: 0)
#   SAGA_DEMO_PORT            int                      (default: 8000)
#   SAGA_ENV_FILE             path                     (default: <repo>/.env.local)
#
# Convenience: any variable above can also live in a local .env.local file at
# the repo root. It is auto-sourced on start; copy .env.local.example to begin.
# .env.local is gitignored and MUST NOT be committed.

set -euo pipefail

RUNTIME_KIND="${SAGA_PUBLISHING_RUNTIME:-simulator}"

SAGA_RUNTIME_CLI_OVERRIDE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --simulator) RUNTIME_KIND="simulator"; SAGA_RUNTIME_CLI_OVERRIDE=1; shift ;;
    --real|--playwright) RUNTIME_KIND="playwright"; SAGA_RUNTIME_CLI_OVERRIDE=1; shift ;;
    -h|--help)
      sed -n '2,22p' "$0"
      exit 0
      ;;
    *)
      echo "[saga] unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Auto-load local env file if present. Values already set in the current
# shell win over the file — file values only fill gaps. Never committed.
ENV_FILE="${SAGA_ENV_FILE:-$ROOT/.env.local}"
if [[ -f "$ENV_FILE" ]]; then
  echo "[saga] loading env from: $ENV_FILE"
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

# Re-evaluate the runtime kind so an .env.local value can override the shell
# default, but an explicit CLI flag (--simulator / --real) still wins.
if [[ -z "${SAGA_RUNTIME_CLI_OVERRIDE:-}" && -n "${SAGA_PUBLISHING_RUNTIME:-}" ]]; then
  RUNTIME_KIND="$SAGA_PUBLISHING_RUNTIME"
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${VENV_DIR:-.venv}"
USER_DATA_DIR="${SAGA_PLAYWRIGHT_USER_DATA:-$HOME/.saga/playwright-user-data}"
PORT="${SAGA_DEMO_PORT:-8000}"

echo "[saga] repo: $ROOT"
echo "[saga] venv: $VENV_DIR"
echo "[saga] runtime: $RUNTIME_KIND"
if [[ "$RUNTIME_KIND" == "playwright" ]]; then
  echo "[saga] user-data-dir: $USER_DATA_DIR"
fi

if [[ ! -d "$VENV_DIR" ]]; then
  echo "[saga] creating venv with $PYTHON_BIN"
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

PIP="$VENV_DIR/bin/pip"
PY="$VENV_DIR/bin/python"

"$PIP" install --quiet --upgrade pip
"$PIP" install --quiet \
  "fastapi>=0.115.0" \
  "pydantic>=2.8.0" \
  "uvicorn>=0.30.0" \
  "httpx>=0.27.0" \
  "Pillow>=10.4.0"

if [[ "$RUNTIME_KIND" == "playwright" ]]; then
  "$PIP" install --quiet "playwright>=1.45.0"
fi

if [[ "${SAGA_INSTALL_OPENAI:-1}" == "1" ]]; then
  "$PIP" install --quiet "openai>=1.40.0"
fi

if [[ "$RUNTIME_KIND" == "playwright" ]]; then
  if ! ls "$HOME/Library/Caches/ms-playwright"/chromium-*/chrome-mac*/Chromium.app 1>/dev/null 2>&1 \
     && ! ls "$HOME/Library/Caches/ms-playwright"/chromium-*/"chrome-mac-arm64/Google Chrome for Testing.app" 1>/dev/null 2>&1 \
     && ! ls "$HOME/.cache/ms-playwright"/chromium-*/chrome-linux/chrome 1>/dev/null 2>&1; then
    echo "[saga] installing Chromium for Playwright (first time only)..."
    "$PY" -m playwright install chromium
  fi
  mkdir -p "$USER_DATA_DIR"
  if [[ -z "$(ls -A "$USER_DATA_DIR" 2>/dev/null || true)" ]]; then
    cat <<EOF

[saga] No WeChat session detected at:
         $USER_DATA_DIR

       Run the one-time login flow now:

         PYTHONPATH=services/agent_service/src \\
           $PY scripts/login_wechat.py \\
           --user-data-dir "$USER_DATA_DIR"

       After scanning the QR code and seeing the WeChat dashboard,
       re-run: ./scripts/run_demo.sh --real
EOF
    exit 0
  fi
fi

export PYTHONPATH="services/agent_service/src"
export SAGA_PUBLISHING_RUNTIME="$RUNTIME_KIND"
export SAGA_PLAYWRIGHT_USER_DATA="$USER_DATA_DIR"

echo ""
echo "[saga] starting service on http://127.0.0.1:$PORT"
echo "[saga] open that URL in your browser; Ctrl-C to stop."
echo ""

exec "$VENV_DIR/bin/uvicorn" \
  agent_service.app:create_app \
  --factory \
  --host 127.0.0.1 \
  --port "$PORT" \
  --reload
