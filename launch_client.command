#!/bin/bash
set -e
cd "$(dirname "$0")"

echo "============================================"
echo "  UBWIRU AI - Local Document Assistant"
echo "============================================"
echo

# 1. Find Python
if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 not found. Install Python 3.10+ from https://python.org"
  read -p "Press Enter to close..."
  exit 1
fi

# 2. Virtual env + dependencies
if [ ! -f ".venv/bin/activate" ]; then
  echo "[setup] Creating virtual environment (first run only)..."
  python3 -m venv .venv
  # shellcheck disable=SC1091
  source .venv/bin/activate
  echo "[setup] Installing dependencies (first run only)..."
  python -m pip install --upgrade pip >/dev/null 2>&1 || true
  pip install -r requirements.txt
else
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

# 3. Ollama
if ! command -v ollama >/dev/null 2>&1; then
  echo "[ERROR] Ollama not found."
  echo "Install it from https://ollama.com/download (macOS app) or: brew install --cask ollama"
  read -p "Press Enter to close..."
  exit 1
fi

if ! curl -s -o /dev/null http://localhost:11434/api/tags; then
  echo "[setup] Starting Ollama..."
  if [ -d "/Applications/Ollama.app" ]; then
    open -a Ollama
  else
    (ollama serve >/dev/null 2>&1 &)
  fi
  sleep 5
fi

# 4. Models
ollama list | grep -q "llama3.2:3b" || {
  echo "[setup] Pulling llama3.2:3b (first run only)..."
  ollama pull llama3.2:3b
}
ollama list | grep -q "nomic-embed-text" || {
  echo "[setup] Pulling nomic-embed-text (first run only)..."
  ollama pull nomic-embed-text
}

# 5. Launch
echo
echo "Starting at http://localhost:8501"
echo "Close this window to stop the app."
echo
streamlit run client_app.py --server.port 8501
