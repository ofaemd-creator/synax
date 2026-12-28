---
name: synax-computer-use
description: SYNAX macOS Computer Use skill — screen capture, native app launch/focus, Accessibility GUI control, clipboard, and terminal diagnostics via SynaxComputerAgent.
---

# SYNAX Computer Use (`synax-computer-use`)

SYNAX can inspect and control the user's macOS desktop safely through `SynaxComputerAgent` in `src/synax/computer_agent.py`.

## Tool Tier Rules
1. **Browser tasks** -> Use browser/DOM automation tools rather than raw pixel clicks.
2. **Shell / File / Code tasks** -> Use terminal/file tools (`diagnose_computer`, `run_command`, file I/O) directly instead of clicking inside Terminal/VS Code.
3. **Native macOS Apps** (Finder, Notes, Preview, System Settings, Safari/third-party desktop apps) -> Use `SynaxComputerAgent` GUI methods:
   - `capture_screen(filename)` — captures desktop screenshot to `~/SYNAX_Workspace/` via `screencapture -x`.
   - `list_running_apps()` — lists active GUI apps via System Events.
   - `open_app(app_name)` — opens/activates a native macOS app.
   - `click_at(x, y)` — posts Quartz `CGEvent` left-click.
   - `type_text(text)` — sends keystrokes via System Events.
   - `read_clipboard()` / `write_clipboard(text)` — `pbpaste` / `pbcopy`.

## Safety & Permissions
- Requires macOS **Accessibility** and **Screen Recording** permissions in *System Settings → Privacy & Security*.
- Never click untrusted external links inside emails/messages or execute irreversible financial/destructive actions without explicit user confirmation.
