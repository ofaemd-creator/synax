#!/usr/bin/env python3
"""
SYNAX × AlterSend P2P Transfer Bridge (`scripts/synax_altersend.py`)
=====================================================================
1. Opens AlterSend P2P Web (https://altersend.com/) or downloads AlterSend v2.1.0
   desktop app for macOS Apple Silicon / Linux x86_64.
2. Provides encrypted direct SSH/SCP transfer between local Mac and srv1995409.

Usage:
  python3 scripts/synax_altersend.py web
  python3 scripts/synax_altersend.py install-mac
  python3 scripts/synax_altersend.py send <local_path> [--remote /opt/synax-llm/inbox/]
  python3 scripts/synax_altersend.py pull <remote_path> [--local ./]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

VPS_HOST = "root@187.6.167.76"
SSH_KEY = str(Path.home() / ".ssh" / "acilyandal_hostinger")
MAC_DMG_URL = "https://github.com/denislupookov/altersend/releases/download/v2.1.0/AlterSend-2.1.0-arm64.dmg"


def main() -> int:
    ap = argparse.ArgumentParser(description="SYNAX × AlterSend P2P & Server Transfer Bridge")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("web", help="Open AlterSend E2EE P2P web app")
    sub.add_parser("install-mac", help="Download AlterSend v2.1.0 Apple Silicon DMG to ~/Downloads")

    p_send = sub.add_parser("send", help="Send file directly to srv1995409 over SSH/SCP")
    p_send.add_argument("local_path")
    p_send.add_argument("--remote", default="/root/synax_inbox/")

    p_pull = sub.add_parser("pull", help="Pull file directly from srv1995409 over SSH/SCP")
    p_pull.add_argument("remote_path")
    p_pull.add_argument("--local", default=".")

    args = ap.parse_args()
    if args.cmd == "web":
        subprocess.run(["open", "https://altersend.com/"], check=False)
        return 0
    if args.cmd == "install-mac":
        out = Path.home() / "Downloads" / "AlterSend-2.1.0-arm64.dmg"
        subprocess.run(["curl", "-fL", MAC_DMG_URL, "-o", str(out)], check=True)
        print(f"Downloaded: {out}")
        return 0
    if args.cmd == "send":
        subprocess.run(["ssh", "-i", SSH_KEY, VPS_HOST, f"mkdir -p {args.remote}"], check=True)
        subprocess.run(["scp", "-i", SSH_KEY, args.local_path, f"{VPS_HOST}:{args.remote}"], check=True)
        print(f"Sent {args.local_path} -> {VPS_HOST}:{args.remote}")
        return 0
    if args.cmd == "pull":
        subprocess.run(["scp", "-i", SSH_KEY, f"{VPS_HOST}:{args.remote_path}", args.local], check=True)
        print(f"Pulled {VPS_HOST}:{args.remote_path} -> {args.local}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
