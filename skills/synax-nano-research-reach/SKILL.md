---
name: synax-nano-research-reach
description: "Ultra-compact replacement for Agent Reach + Context7 + Academic Literature: multi-source verified research across live library docs, GitHub, PubMed/CrossRef/ArXiv, and web with strict source grounding."
---

# SYNAX-NANO Research & Reach (Replaces Agent Reach + Context7 + Literature Tools)

## Grounded Research Protocol
1. **Docs Before Guessing:** For any framework/library question (Next.js, React, Prisma, FastAPI, Swift, etc.), fetch current official docs (Context7 / official repo) before writing code; never rely on stale training-cutoff APIs.
2. **Primary Sources First:** Prefer official docs, GitHub repos, NCBI PubMed, CrossRef DOI, ArXiv, and official government/regulatory portals over third-party blogs.
3. **Zero Fabricated Citations:** Never invent DOIs, PMIDs, version numbers, or API flags. If a source cannot be fetched or verified, state the exact gap explicitly.
4. **Structured Synthesis:** Return (a) direct answer/recommendation, (b) minimal runnable example, and (c) verified source URLs with dates.
