#!/usr/bin/env bash
set -euo pipefail

# SYNAX-NANO Universal Installer (House Rules & Checklists Layer)
# Uses symlinks to the local repo when run from a clone (single source of truth, zero drift),
# or downloads from a pinned release ref ($SYNAX_NANO_REF) when piped via curl | bash.
# Never deletes existing non-symlink directories (backs them up first) and never touches other plugins.

SYNAX_NANO_REF="${SYNAX_NANO_REF:-v7.5.0}"
REPO_RAW="https://raw.githubusercontent.com/ofaemd-creator/synax/${SYNAX_NANO_REF}/skills"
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
  "synax-nano-pqc-mlkem"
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
# Codex secondary root (~/.agents/skills) avoids crowding ~/.codex/skills
if [ -d "$HOME/.agents" ] || [ -d "$HOME/.codex" ]; then
  TARGETS+=("$HOME/.agents/skills")
fi
[ -d "$HOME/.cursor" ] && TARGETS+=("$HOME/.cursor/skills")
[ -d "$HOME/.gemini/config" ] && TARGETS+=("$HOME/.gemini/config/skills")

if [ ${#TARGETS[@]} -eq 0 ]; then
  TARGETS=("$HOME/.claude/skills")
fi

echo "🚀 Installing ${#SKILLS[@]} SYNAX-NANO House Rules Skills (ref: ${SYNAX_NANO_REF} · Apache-2.0)..."
for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for s in "${SKILLS[@]}"; do
    dst="$target/$s"
    if [ -d "$dst" ] && [ ! -L "$dst" ]; then
      backup="${dst}.yedek-$(date +%Y%m%d%H%M%S)"
      mv "$dst" "$backup"
      echo "  ⚠ Mevcut klasör yedeklendi: $dst -> $backup"
    fi
    if [ -n "$LOCAL_SKILLS_DIR" ]; then
      ln -sfn "$LOCAL_SKILLS_DIR/$s" "$dst"
    else
      mkdir -p "$dst"
      curl -fsSL "$REPO_RAW/$s/SKILL.md" -o "$dst/SKILL.md"
    fi
  done
  if [ -n "$LOCAL_SKILLS_DIR" ]; then
    echo "  ✓ Symlinked ${#SKILLS[@]} skills -> $target (source: $LOCAL_SKILLS_DIR)"
  else
    echo "  ✓ Downloaded ${#SKILLS[@]} skills (${SYNAX_NANO_REF}) -> $target"
  fi
done
echo "✅ Done! Existing plugins were left untouched."
