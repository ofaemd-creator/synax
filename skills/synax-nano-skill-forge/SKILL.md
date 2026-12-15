---
name: synax-nano-skill-forge
description: "SYNAX house rules for authoring clean SKILL.md files: keep skills focused (<60 lines), validate YAML frontmatter, avoid conflicting duplicate copies, and link from one canonical source."
---

# SYNAX House Rules: Authoring Clean Skills

1. **Inspect Repo First:** Check existing tools, scripts, and installed skills before creating a new skill to avoid overlap or contradictory instructions.
2. **Focused Scope:** Keep each `SKILL.md` concise (<60 lines) with valid single-line YAML frontmatter (`name` + `description`) and zero duplicate YAML keys.
3. **Single Source of Truth:** Store canonical skills in one repo directory and symlink into agent directories (`~/.claude/skills`, `~/.codex/skills`, `~/.gemini/config/skills`) instead of maintaining drifting copies.
4. **Validate Before Commit:** Parse frontmatter with `yaml.safe_load` and state clearly whether a skill is a checklist/runbook or backed by executable scripts.
