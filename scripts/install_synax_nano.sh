#!/usr/bin/env bash
set -euo pipefail

# SYNAX-NANO Universal Installer (House Rules & Checklists Layer)
# Uses symlinks to the local repo when run from a clone (single source of truth, zero drift),
# or downloads cleanly when piped via curl | bash. Does NOT touch any existing plugins.

REPO_RAW="https://raw.githubusercontent.com/ofaemd-creator/synax/main/skills"
SKILLS=(
  "synax-nano-token-diet"
  "synax-nano-plan-council"
  "synax-nano-unslop-ui"
  "synax-nano-tdd-loop"
  "synax-nano-sec-shield"
  "synax-nano-sovereign-media"
  "synax-nano-research-reach"
  "synax-nano-doc-studio"
  "synax-nano-growth-social"
  "synax-nano-skill-forge"
)

SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi
LOCAL_SKILLS_DIR=""
if [ -n "$SCRIPT_DIR" ] && [ -d "$SCRIPT_DIR/../skills/synax-nano-sec-shield" ]; then
  LOCAL_SKILLS_DIR="$(cd "$SCRIPT_DIR/../skills" && pwd)"
fi

TARGETS=()
[ -d "$HOME/.claude" ] && TARGETS+=("$HOME/.claude/skills")
[ -d "$HOME/.codex" ] && TARGETS+=("$HOME/.codex/skills")
[ -d "$HOME/.cursor" ] && TARGETS+=("$HOME/.cursor/skills")
[ -d "$HOME/.gemini/config" ] && TARGETS+=("$HOME/.gemini/config/skills")

if [ ${#TARGETS[@]} -eq 0 ]; then
  TARGETS=("$HOME/.claude/skills")
fi

echo "🚀 Installing 10 SYNAX-NANO House Rules Skills (100% Free · Apache-2.0)..."
for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for s in "${SKILLS[@]}"; do
    dst="$target/$s"
    if [ -n "$LOCAL_SKILLS_DIR" ]; then
      # Replace old directory copy with a clean symlink to the single canonical source
      if [ -d "$dst" ] && [ ! -L "$dst" ]; then
        rm -rf "$dst"
      fi
      ln -sfn "$LOCAL_SKILLS_DIR/$s" "$dst"
    else
      mkdir -p "$dst"
      curl -fsSL "$REPO_RAW/$s/SKILL.md" -o "$dst/SKILL.md"
    fi
  done
  if [ -n "$LOCAL_SKILLS_DIR" ]; then
    echo "  ✓ Symlinked 10 skills -> $target (source: $LOCAL_SKILLS_DIR)"
  else
    echo "  ✓ Downloaded 10 skills -> $target"
  fi
done
echo "✅ Done! Existing plugins were left untouched."
