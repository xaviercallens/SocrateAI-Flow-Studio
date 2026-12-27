#!/usr/bin/env bash
set -euo pipefail

# Install or symlink the 5 portable Google Flow Agent Skills into a local skills directory.
# Usage:
#   ./scripts/install_skills.sh                       # symlinks into ~/.agents-shared/skills
#   ./scripts/install_skills.sh --target ~/.claude/skills --copy

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TARGET="${HOME}/.agents-shared/skills"
MODE="symlink"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="$2"
      shift 2
      ;;
    --copy)
      MODE="copy"
      shift
      ;;
    --symlink)
      MODE="symlink"
      shift
      ;;
    -h|--help)
      echo "Usage: $0 [--target DIR] [--symlink|--copy]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

mkdir -p "$TARGET"
for skill_dir in "$REPO_ROOT"/.agents/skills/*/; do
  name="$(basename "$skill_dir")"
  dst="$TARGET/$name"
  if [[ "$MODE" == "copy" ]]; then
    rm -rf "$dst"
    cp -r "$skill_dir" "$dst"
    echo "[COPY] $name -> $dst"
  else
    ln -sfn "$skill_dir" "$dst"
    echo "[LINK] $name -> $dst"
  fi
done
echo "Installed 5 Google Flow skills into $TARGET ($MODE)."
