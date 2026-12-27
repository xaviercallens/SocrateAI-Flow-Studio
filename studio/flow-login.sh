#!/usr/bin/env bash
set -euo pipefail

# Portable Google Flow dedicated-Chrome login launcher.
# Override FLOW_MCP_CHROME, FLOW_MCP_FFMPEG, FLOW_MCP_FFPROBE, FLOW_MCP_OUTPUT, or pass a project URL as $1.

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

DEFAULT_URL="${FLOW_MCP_URL:-https://flow.google.com}"
NODE_BIN="$(command -v node)"

exec "$NODE_BIN" "$SCRIPT_DIR/dist/login.js" "${1:-$DEFAULT_URL}"
