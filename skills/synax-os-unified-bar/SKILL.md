---
name: synax-os-unified-bar
description: Build a zero-CSS-leak, macOS-style fixed Shadow-DOM navigation bar shared across multiple domains and subdomains without breaking existing page layouts, sticky headers, or Tailwind styles.
---

# SYNAX OS Unified Menu Bar — Zero-Leak Shadow-DOM Multi-Domain Navigation

Unify fragmented multi-domain ecosystems (`.com`, `.org`, `.online`, `chat.*`, `code.*`, `social.*`, `office.*`, `terminal.*`) under one pixel-identical `40px` macOS-style OS menu bar.

## Why Shadow DOM?
Injecting a plain HTML nav bar into pages with different CSS frameworks (Tailwind, Bootstrap, custom dark/light themes) causes font drift, flexbox collisions, and broken sticky sidebars. Wrapping the bar in an **isolated Shadow Root** (`attachShadow({ mode: 'open' })`) guarantees:
1. **100% identical typography, spacing, and item order** on every domain and subdomain.
2. **Zero CSS leakage** into or out of host applications.
3. **Automatic `padding-top: 40px` body offset** so fixed sidebars and chat composers never clip under the bar.

## Integration Pattern
Host `synax_os_bar.js` same-origin on each domain and include one single tag before `</body>`:
```html
<script src="/synax_os_bar.js?v=3" defer></script>
```
Remove any legacy duplicate inner `<header>` nav bars so every page has one clean OS-level top bar.
