---
name: synax-nano-sec-shield
description: "SYNAX house rules for pre-commit security hygiene: prevent command injection, XSS, path traversal, ReDoS, cleartext secrets, and unsafe URL substring checks."
---

# SYNAX House Rules: Security Shield

1. **No Command Injection:** Never pass untrusted input to `shell=True` or `child_process.exec`. Use `execFile` / `subprocess.run([...], shell=False)` with an explicit executable allowlist.
2. **No XSS:** Prefer `textContent` and DOM element creation. When HTML escaping is unavoidable, escape all 5 characters: `& < > " '`.
3. **No Path Traversal:** Resolve paths with `Path.resolve()` and enforce `str(target).startswith(str(base_dir) + os.sep)`, or use untainted `mkstemp` / SHA-256 filenames.
4. **No ReDoS:** Avoid nested/overlapping quantifiers on unbounded user input; bound lengths or use linear `str.find()` / `HTMLParser`.
5. **No Cleartext Secrets:** Never commit API keys or persist tokens in `localStorage`; use environment variables, encrypted vaults, or runtime memory.
6. **Exact Hostname Checks:** Validate URLs with `new URL(u).hostname` / `urlparse(u).hostname` (`h === domain || h.endsWith("." + domain)`), never substring `.includes()`.
