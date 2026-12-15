---
name: synax-nano-plan-council
description: "SYNAX house rules for pre-implementation planning: run a 3-pass check (Full-Context Architect -> Fresh-Eyes Critic -> Scope/Security/Test Gate) before editing multi-file features."
---

# SYNAX House Rules: 3-Pass Plan Council

Use before multi-file features or refactors (complements full planning tools like EGM or gstack).

1. **Pass 1 — Full-Context Architect:** Inspect real files; specify goal, touched paths, data flow, edge cases, rollback, and verifiable acceptance criteria.
2. **Pass 2 — Fresh-Eyes Critic:** Re-read the plan assuming zero prior chat context; flag hidden assumptions, race conditions, missing failure states, and scope creep.
3. **Pass 3 — Scope, Security & Test Gate:** Confirm smallest valuable vertical slice, zero security regressions, and the exact command that proves completion.
