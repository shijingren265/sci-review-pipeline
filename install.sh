#!/usr/bin/env bash
# Install the sci-* skills for Claude Code, opencode and/or Codex by symlinking them.
# Usage: ./install.sh [claude|opencode|codex|all] [--copy]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:-all}"; MODE="link"; [[ "${2:-}" == "--copy" ]] && MODE="copy"

dests=()
case "$TARGET" in
  claude)   dests=("$HOME/.claude/skills") ;;
  opencode) dests=("$HOME/.config/opencode/skills") ;;
  codex)    dests=("${CODEX_HOME:-$HOME/.codex}/skills") ;;
  all)      dests=("$HOME/.claude/skills" "$HOME/.config/opencode/skills" "${CODEX_HOME:-$HOME/.codex}/skills") ;;
  *) echo "usage: $0 [claude|opencode|codex|all] [--copy]"; exit 2 ;;
esac

for d in "${dests[@]}"; do
  mkdir -p "$d"
  for item in "$HERE"/sci-[0-9][0-9]-* "$HERE/pre-literature" "$HERE/_shared" "$HERE/tools"; do
    name="$(basename "$item")"; dest="$d/$name"
    if [[ -e "$dest" || -L "$dest" ]]; then
      if [[ -L "$dest" ]]; then rm "$dest"; else echo "skip $dest (exists, not a symlink)"; continue; fi
    fi
    if [[ "$MODE" == "copy" ]]; then cp -R "$item" "$dest"; else ln -s "$item" "$dest"; fi
  done
  echo "installed ($MODE) -> $d"
done
echo "Set OPENALEX_API_KEY (free: https://openalex.org/settings/api) and SCI_CONTACT_EMAIL in your shell."
