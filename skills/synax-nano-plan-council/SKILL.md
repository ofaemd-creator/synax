---
name: synax-nano-plan-council
description: "Ultra-compact replacement for Elephant-Goldfish Model + gstack Autoplan + Feature Dev: 3-pass adversarial planning (Full-Context Architect -> Zero-Context Fresh-Eyes Critic -> Scope/Security Gate) before writing code."
---

# SYNAX-NANO Plan Council (Replaces EGM + gstack + Feature Dev)

Before implementing any multi-file feature or refactor, execute 3 rapid passes:

1. **Pass 1 — Full-Context Architect (Elephant):**
   - Inspect real files (never guess). Define exact goal, touched files, data flow, edge cases, rollback plan, and machine-checkable acceptance criteria.
2. **Pass 2 — Zero-Context Critic (Goldfish):**
   - Re-read the plan as if you have zero prior chat memory. Flag hidden assumptions, race conditions, missing failure states, over-engineering, and scope creep.
3. **Pass 3 — CEO / Security / Test Gate:**
   - Verify: (a) smallest valuable vertical slice? (b) zero secrets/XSS/injection/ReDoS? (c) exact test command that proves done?

Only write implementation code once all 3 passes agree.
