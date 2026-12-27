#!/usr/bin/env bash
set -euo pipefail

# Portable Flow Studio server launcher (Pro EN /, Pro FR /fr, Kids Mode /enfant or /kids).
# Configure FLOW_MCP_PORT (default 8788), FLOW_MCP_OUTPUT, and FLOW_MCP_URL via env vars.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
  RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
  if [[ -S "${RUNTIME_DIR}/wayland-0" ]]; then
    export XDG_RUNTIME_DIR="${RUNTIME_DIR}"
    export WAYLAND_DISPLAY="wayland-0"
  elif [[ -S "/tmp/.X11-unix/X0" ]]; then
    export DISPLAY=":0"
  fi
fi

export FLOW_MCP_FFMPEG="${FLOW_MCP_FFMPEG:-$(command -v ffmpeg || echo ffmpeg)}"
export FLOW_MCP_FFPROBE="${FLOW_MCP_FFPROBE:-$(command -v ffprobe || echo ffprobe)}"
export FLOW_MCP_OUTPUT="${FLOW_MCP_OUTPUT:-$HOME/flow-studio-out}"
export FLOW_MCP_PORT="${FLOW_MCP_PORT:-8788}"
export FLOW_MCP_URL="${FLOW_MCP_URL:-https://flow.google.com}"

NODE_BIN="$(command -v node)"

exec "$NODE_BIN" "$SCRIPT_DIR/dist/studio.js"
