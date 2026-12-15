#!/usr/bin/env bash
set -euo pipefail

# SYNAX-NANO Universal 1-Line Skill Installer
# Installs all 10 ultra-compact SYNAX-NANO Super-Skills (~12 KB total, 97% smaller than 25 plugins)
# into Claude Code, OpenAI Codex, Cursor, and Google Antigravity automatically.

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

TARGETS=()
[ -d "$HOME/.claude" ] && TARGETS+=("$HOME/.claude/skills")
[ -d "$HOME/.codex" ] && TARGETS+=("$HOME/.codex/skills")
[ -d "$HOME/.cursor" ] && TARGETS+=("$HOME/.cursor/skills")
[ -d "$HOME/.gemini/config" ] && TARGETS+=("$HOME/.gemini/config/skills")

if [ ${#TARGETS[@]} -eq 0 ]; then
  TARGETS=("$HOME/.claude/skills")
fi

echo "🚀 Installing 10 SYNAX-NANO Super-Skills (100% Free · Apache-2.0)..."
for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for s in "${SKILLS[@]}"; do
    mkdir -p "$target/$s"
    if [ -f "$(dirname "$0")/../skills/$s/SKILL.md" ]; then
      cp "$(dirname "$0")/../skills/$s/SKILL.md" "$target/$s/SKILL.md"
    else
      curl -fsSL "$REPO_RAW/$s/SKILL.md" -o "$target/$s/SKILL.md"
    fi
  done
  echo "  ✓ Installed 10 skills -> $target"
done
echo "✅ Done! Reload your agent (/reload-plugins or new session) to use all 10 SYNAX-NANO Super-Skills."
