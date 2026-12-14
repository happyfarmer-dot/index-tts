#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "=========================================="
echo "  IndexTTS-2.5 One-Click Launcher"
echo "=========================================="

# Parse optional --no-share and --pro flags
USE_SHARE=1
APP_SCRIPT="easy_webui.py"
EXTRA_ARGS=()
for arg in "$@"; do
  if [ "$arg" = "--no-share" ]; then
    USE_SHARE=0
  elif [ "$arg" = "--pro" ]; then
    APP_SCRIPT="webui.py"
  else
    EXTRA_ARGS+=("$arg")
  fi
done

# 1. Ensure uv is installed
if ! command -v uv >/dev/null 2>&1; then
  echo "[1/3] uv not found. Installing uv..."
  if command -v curl >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  elif command -v pip3 >/dev/null 2>&1; then
    pip3 install -U uv
  elif command -v pip >/dev/null 2>&1; then
    pip install -U uv
  else
    echo "Error: Please install uv first: https://docs.astral.sh/uv/getting-started/installation/"
    exit 1
  fi
fi

# 2. Install / sync dependencies if .venv is missing
if [ ! -d ".venv" ]; then
  echo "[2/3] Setting up virtual environment and installing dependencies..."
  uv sync --extra webui
else
  echo "[2/3] Virtual environment found (.venv). Skipping dependency install."
  echo "      (Run 'uv sync --extra webui' manually if you need to update packages.)"
fi

# Detect LAN IP for same-Wi-Fi mobile access
LAN_IP=""
if command -v ipconfig >/dev/null 2>&1; then
  LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)
elif command -v hostname >/dev/null 2>&1; then
  LAN_IP=$(hostname -I 2>/dev/null | awk '{print $1}' || true)
fi

# 3. Launch WebUI (auto-downloads IndexTTS-2.5 checkpoints & examples on first run)
echo "[3/3] Starting IndexTTS WebUI..."
echo "      - Local PC:          http://127.0.0.1:7860"
if [ -n "$LAN_IP" ]; then
  echo "      - Same Wi-Fi Mobile: http://${LAN_IP}:7860"
fi
if [ "$USE_SHARE" -eq 1 ]; then
  echo "      - Mobile Public URL: Wait for the 'https://xxxx.gradio.live' link below"
  echo "        (Works on any mobile browser over 4G/5G or Wi-Fi; pass --no-share to disable)"
fi
echo "      (First run will automatically download IndexTTS-2.5 model weights.)"
echo ""

if [ "$USE_SHARE" -eq 1 ]; then
  exec uv run "$APP_SCRIPT" --host 0.0.0.0 --share ${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"}
else
  exec uv run "$APP_SCRIPT" --host 0.0.0.0 ${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"}
fi
