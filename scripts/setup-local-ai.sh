#!/usr/bin/env bash
# Builds Ollama (a free local AI runner) from source, starts it, and downloads a small model.
# Run once:   bash scripts/setup-local-ai.sh
# Then:       LOCAL_MODEL=qwen2.5:3b python tiny-agent/agent.py
set -euo pipefail
MODEL="${MODEL:-qwen2.5:3b}"
SRC="$HOME/ollama-src"
BIN="$HOME/bin"

if [ ! -x "$BIN/ollama" ]; then
  [ -d "$SRC" ] || git clone --depth 1 https://github.com/ollama/ollama "$SRC"
  (cd "$SRC" && GOTOOLCHAIN=auto go build -o "$BIN/ollama" .)
  (cd "$SRC/llama/server" && cmake --preset cpu && cmake --build --preset cpu -j"$(nproc)")
  # Ollama looks for the runner in ../lib/ollama next to its own program
  mkdir -p "$HOME/lib/ollama"
  cp -a "$SRC/build/llama-server-cpu/bin/." "$HOME/lib/ollama/"
fi

if ! curl -s localhost:11434/api/version >/dev/null; then
  nohup "$BIN/ollama" serve > "$HOME/ollama-server.log" 2>&1 &
  sleep 4
fi

"$BIN/ollama" pull "$MODEL"
echo "Ready. Run:  LOCAL_MODEL=$MODEL python tiny-agent/agent.py"
