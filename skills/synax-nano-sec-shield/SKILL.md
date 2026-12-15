---
name: synax-nano-sec-shield
description: "Ultra-compact replacement for Security Guidance + CodeQL Triage: prevents command injection, XSS, path traversal, ReDoS, SSRF, and leaked secrets before commit."
---

# SYNAX-NANO Security Shield (Replaces Security Guidance + CodeQL Triage)

## Mandatory Pre-Commit Checks
1. **Zero Command Injection:** Never pass user input to `shell=True` or `child_process.exec`. Use `execFile` / `subprocess.run([...], shell=False)` with an explicit executable allowlist.
2. **Zero XSS:** Use `textContent` / DOM nodes for untrusted strings. When HTML escaping is required, escape all 5 characters: `& < > " '`.
3. **Zero Path Traversal:** Resolve target paths with `Path.resolve()` and enforce `str(target).startswith(str(base_dir) + os.sep)`, or use untainted `mkstemp` / SHA-256 filenames.
4. **Zero ReDoS:** Never use nested quantifiers (`(\s*...)+`) on unbounded user input; bound lengths or use linear `str.find()` / `HTMLParser`.
5. **Zero Cleartext Secrets:** Never commit API keys or store tokens in `localStorage`; use env vars, encrypted vaults, or runtime memory only.
6. **Exact Host Checks:** Validate URLs with `new URL(u).hostname` / `urlparse(u).hostname` (`h === domain || h.endsWith("." + domain)`), never substring `.includes()`.
