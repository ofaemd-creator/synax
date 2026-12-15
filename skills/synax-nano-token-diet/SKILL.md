---
name: synax-nano-token-diet
description: "SYNAX house rules for lean code and concise responses: write minimal idiomatic code, keep prose tight by default while preserving full depth for reports, code, commands, errors, and safety warnings."
---

# SYNAX House Rules: Lean Code & Concise Output

A lightweight companion checklist (does not replace executable tools or linters).

## Rules
1. **Minimal Code First:** Prefer the smallest idiomatic implementation that meets all requirements; avoid speculative abstractions and dead code.
2. **Concise by Default, Full Depth When Needed:** Keep routine status updates brief, while preserving full detail for architecture specs, audit reports, code blocks, commands, file paths, and stack traces.
3. **Explicit on Risk:** Always use full, unambiguous prose for destructive actions, security warnings, migrations, or production changes.
4. **Targeted Reading:** For large files (>300 lines), inspect headings/signatures first before reading entire files.
5. **Respect Project Memory Conventions:** Only update `AGENTS.md`/`CLAUDE.md` when a durable repo-level rule is needed and matches the repository's existing memory layout.
