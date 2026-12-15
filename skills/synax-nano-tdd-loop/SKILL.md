---
name: synax-nano-tdd-loop
description: "SYNAX house rules for test-first changes and bounded fix loops: reproduce failure first, cap fix iterations (<= 15), simplify diff after green, and never claim fixed without command output."
---

# SYNAX House Rules: TDD & Bounded Fix Loop

1. **Red First:** Write or run the failing test/reproducer and capture the exact error before patching.
2. **Bounded Iteration (`max_iterations <= 15`):** On each pass, diagnose the root cause from fresh output, apply the smallest surgical patch, and re-verify. Never repeat an identical failing edit; stop early if blocked by missing credentials or external outages.
3. **Post-Green Cleanup:** Inspect `git diff` to remove dead branches and unnecessary complexity without changing behavior.
4. **Evidence Rule:** Never report "fixed" without running and quoting actual passing test/lint/build output.
