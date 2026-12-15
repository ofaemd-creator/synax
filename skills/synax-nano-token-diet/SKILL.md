---
name: synax-nano-token-diet
description: "Ultra-compact replacement for Ponytail + Caveman + CLAUDE.md Management: cuts generated code by ~50%, trims prose tokens by ~65% while keeping code/commands/errors verbatim, and keeps AGENTS.md/CLAUDE.md crisp."
---

# SYNAX-NANO Token Diet (Replaces Ponytail + Caveman + CLAUDE.md Mgmt)

## Core Rules
1. **Minimal Code First:** Write the smallest idiomatic implementation that satisfies all requirements. Delete dead code, speculative abstractions, and redundant wrappers.
2. **Terse Prose, Exact Code:** Keep explanations to 2–5 short bullets. Never abbreviate code, shell commands, file paths, stack traces, or safety warnings.
3. **Full Clarity on Risk:** Switch immediately to full, explicit prose for destructive actions, security alerts, migrations, or billing/production changes.
4. **Living Memory Hygiene:** After solving a non-trivial bug or architecture decision, append 1 concise rule to `AGENTS.md` / `CLAUDE.md` and prune stale entries so every future session starts warm with <150 lines of memory.
5. **AST Skeleton First:** When exploring large files (>300 lines), read signatures/headings first before loading full bodies (saves 70–88% context tokens).
