#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "=========================================="
echo "  IndexTTS-2.5 One-Click Launcher"
echo "=========================================="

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

# 3. Launch WebUI (auto-downloads IndexTTS-2.5 checkpoints & examples on first run)
echo "[3/3] Starting IndexTTS WebUI..."
echo "      Once ready, open http://127.0.0.1:7860 in your browser."
echo "      (First run will automatically download IndexTTS-2.5 model weights.)"
echo ""

exec uv run webui.py "$@"
