---
name: synax-nano-unslop-ui
description: "SYNAX house rules for clean UI engineering: remove generic AI-slop patterns, enforce cohesive design tokens, prevent text/media overflow, and verify rendered layout in a live browser."
---

# SYNAX House Rules: Anti-Slop UI Checklist

Use when building or auditing web interfaces (complements full design systems and browser QA tools).

1. **Avoid Generic AI Tells:** Skip gratuitous neon/purple gradients, emoji-stuffed headings, and cookie-cutter card grids unless they belong to the product's brand.
2. **Cohesive Tokens:** Define clear surface, ink, muted ink, accent, and border variables with consistent typography.
3. **Cover All States & Overflow:** Handle `loading`, `empty`, and `error` states; enforce `overflow-wrap: anywhere` and `overflow-x: hidden` container bounds so text and links never overflow horizontally on mobile or desktop.
4. **Verify Rendered Output:** Confirm live dimensions (`scrollWidth <= innerWidth`, images `complete && naturalWidth > 0`) before calling UI work done.
