---
name: synax-nano-skill-forge
description: "Ultra-compact replacement for Skill Creator + Claude Code Setup: audits any repository, recommends minimal high-ROI automations, and synthesizes validated <60-line SKILL.md skills for Claude Code, Codex, Cursor & Antigravity."
---

# SYNAX-NANO Skill Forge (Replaces Skill Creator + Claude Code Setup)

## How to Forge a Zero-Bloat Skill
1. **Audit Repo First:** Inspect language, test runner, linter, deploy target, and repeated pain points before recommending hooks, MCPs, or skills.
2. **Strict Size Budget:** Keep every `SKILL.md` under **60 lines (< 2 KB)** with valid single-line YAML frontmatter (`name` + `description`). No duplicate YAML keys, no filler prose.
3. **Cross-Agent Portability:** Avoid host-specific lock-in; write instructions that work identically in Claude Code (`~/.claude/skills/`), OpenAI Codex (`~/.codex/skills/`), Cursor (`~/.cursor/skills/`), and Antigravity (`~/.gemini/config/skills/`).
4. **Validate Before Shipping:** Parse YAML frontmatter with `yaml.safe_load`, test the trigger on 2 real prompts, and verify zero conflicts with existing skills.
