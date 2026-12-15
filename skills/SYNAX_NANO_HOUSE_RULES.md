# ⚡ SYNAX-NANO — 11 Lightweight Engineering House Rules (`~12 KB` Total)

> **What this is:** A concise, zero-bloat set of **11 SYNAX House Rules & Checklists** (`SKILL.md` files, ~1 KB each, Apache-2.0) designed to **complement** your existing tools and MCP servers across **Claude Code, OpenAI Codex, Cursor & Antigravity**.
>
> **What this is NOT:** These are instruction checklists and runbooks — they do **not** replace executable engines such as HyperFrames, Context7 MCP, Document Skills validators, or Agent Reach scrapers. Keep your executable plugins installed alongside SYNAX-NANO.

| # | Skill | Scope & When to Use | Type |
| --- | --- | --- | --- |
| 1 | [**`synax-nano-token-diet`**](./synax-nano-token-diet/SKILL.md) | Lean code and concise routine updates (keeps full depth for reports, code, commands, and risk) | House Rule |
| 2 | [**`synax-nano-plan-council`**](./synax-nano-plan-council/SKILL.md) | 3-pass pre-code review: Full-Context Architect → Fresh-Eyes Critic → Scope/Security/Test Gate | Checklist |
| 3 | [**`synax-nano-unslop-ui`**](./synax-nano-unslop-ui/SKILL.md) | Anti-slop UI review, cohesive tokens, zero horizontal overflow, live DOM verification | Checklist |
| 4 | [**`synax-nano-tdd-loop`**](./synax-nano-tdd-loop/SKILL.md) | Red-Green-Refactor, bounded fix loops (`<= 15` turns), evidence-first completion rule | Checklist |
| 5 | [**`synax-nano-sec-shield`**](./synax-nano-sec-shield/SKILL.md) | Pre-commit security: allowlisted `execFile`, 5-char HTML escape, `mkstemp`/SHA-256 paths, exact hostname checks, ReDoS guard | Checklist |
| 6 | [**`synax-nano-sovereign-media`**](./synax-nano-sovereign-media/SKILL.md) | **SYNAX Linux VPS Server Only** — zero-API CPU fallback stack (`sd-cli`, `SmolVLM-500M`, `Tesseract 5.5`, `Piper`, `FFmpeg`) | Server Runbook |
| 7 | [**`synax-nano-research-reach`**](./synax-nano-research-reach/SKILL.md) | Grounded research rules: verify live docs & primary sources, never fabricate DOIs/PMIDs/versions | House Rule |
| 8 | [**`synax-nano-doc-studio`**](./synax-nano-doc-studio/SKILL.md) | Quality standards for DOCX, PDF, PPTX, XLSX, and EQUATOR/IMRaD manuscripts (pairs with document tools) | Checklist |
| 9 | [**`synax-nano-growth-social`**](./synax-nano-growth-social/SKILL.md) | Official OAuth, checkpoint-reconciled publishing workers, and evidence-backed copy | House Rule |
| 10 | [**`synax-nano-skill-forge`**](./synax-nano-skill-forge/SKILL.md) | Authoring concise `<60`-line YAML-validated skills from a single symlinked source | Checklist |
| 11 | [**`synax-nano-pqc-mlkem`**](./synax-nano-pqc-mlkem/SKILL.md) | Post-quantum hybrid cryptography (`NIST FIPS 203 ML-KEM-768 + RFC 7748 X25519`) for TLS 1.3 & inter-agent envelopes | House Rule |

## ⚡ 1-Line Install (Symlinks when run locally, curl when remote)

```bash
curl -fsSL https://raw.githubusercontent.com/ofaemd-creator/synax/main/scripts/install_synax_nano.sh | bash
```
