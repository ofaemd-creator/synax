---
name: synax-nano-unslop-ui
description: "Ultra-compact replacement for Unslop + Impeccable + Frontend Design + UI UX Pro Max: eliminates generic AI-slop UI (purple gradients, emoji pills, uneven spacing), enforces cohesive design tokens, and verifies rendered layout."
---

# SYNAX-NANO Unslop UI (Replaces Unslop + Impeccable + Frontend Design + UI UX Pro Max)

## Anti-Slop Audit Checklist
1. **Kill Generic AI Tells:** Remove default indigo/purple neon gradients, gratuitous glowing shadows, emoji-stuffed headings, and identical 3-card grids unless they match the product's actual brand.
2. **Design System First:** Define 1 primary surface, 1 elevated surface, 1 ink, 1 muted ink, 1 crisp accent, and 1 border token. Keep typography hierarchy strict (display + UI + mono).
3. **Cover All States:** Every interactive view must handle `loading`, `empty`, `error`, `overflow-wrap: anywhere` (zero horizontal scroll!), and mobile (`375px`) + desktop (`1440px`) cleanly.
4. **Polish Commands:** Support directional refinement on request: `polish` (spacing/alignment), `bolder` (stronger focal contrast), `quieter` (reduce chrome/noise), `audit` (accessibility + contrast >= 4.5:1).
5. **Verify Live:** Never claim UI is fixed without checking computed dimensions (`scrollWidth <= innerWidth`, images `complete && naturalWidth > 0`).
