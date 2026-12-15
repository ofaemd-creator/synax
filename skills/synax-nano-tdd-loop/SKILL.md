---
name: synax-nano-tdd-loop
description: "Ultra-compact replacement for Superpowers + Ralph Loop + Code Review + Code Simplifier: enforces Red-Green-Refactor TDD, bounded self-correcting loops (max_iterations <= 15), surgical diffs, and post-green simplification."
---

# SYNAX-NANO TDD & Bounded Loop (Replaces Superpowers + Ralph Loop + Code Review + Simplifier)

## Workflow
1. **Red:** Write or run the failing test/reproducer first and capture exact failure output.
2. **Green (Bounded Loop, `max_iterations <= 15`):**
   - Isolate root cause -> apply smallest surgical patch -> re-run verification.
   - Never repeat the same failing edit twice. Stop immediately if blocked by external credentials/outage.
3. **Review & Simplify:** After green, inspect `git diff`:
   - Remove dead branches, duplicated helpers, and nesting > 3 levels.
   - Confirm no existing behavior or unrelated tests regressed.
4. **Evidence Rule:** Never report "fixed" without running and quoting the actual passing test/lint/build command output.
