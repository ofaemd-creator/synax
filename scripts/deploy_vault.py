#!/usr/bin/env python3
"""Deploys the SYNAX Sovereign Vault Gate (api.php, synax_os_bar.js, and updated HTMLs) across all domains & subdomains."""
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from scripts.chrome_hostinger_deploy import ensure_file_manager_tab, upload_file_famulus

S = BASE_DIR / "sites"
DIRS = [
    "/domains/synaxcode.com/public_html",
    "/domains/synaxcode.org/public_html",
    "/domains/synaxcode.online/public_html",
    "/domains/synaxcode.com/public_html/chat",
    "/domains/synaxcode.com/public_html/office",
    "/domains/synaxcode.com/public_html/code",
    "/domains/synaxcode.com/public_html/terminal",
]

HTML_UPLOADS = [
    ("/domains/synaxcode.com/public_html/index.html", S / "com_index.html"),
    ("/domains/synaxcode.com/public_html/chat.html", S / "chat_index.html"),
    ("/domains/synaxcode.com/public_html/news.html", S / "news_index.html"),
    ("/domains/synaxcode.com/public_html/benchmarks.html", S / "benchmarks.html"),
    ("/domains/synaxcode.com/public_html/legal.html", S / "legal.html"),
    ("/domains/synaxcode.org/public_html/index.html", S / "org_index.html"),
    ("/domains/synaxcode.online/public_html/index.html", S / "online_index.html"),
    ("/domains/synaxcode.com/public_html/chat/index.html", S / "chat_index.html"),
    ("/domains/synaxcode.com/public_html/office/index.html", S / "office.html"),
    ("/domains/synaxcode.com/public_html/code/index.html", S / "code_index.html"),
    ("/domains/synaxcode.com/public_html/terminal/index.html", S / "terminal_index.html"),
]


def main() -> int:
    ensure_file_manager_tab()
    for d in DIRS:
        upload_file_famulus(f"{d}/api.php", S / "api.php")
        upload_file_famulus(f"{d}/synax_os_bar.js", S / "synax_os_bar.js")
    for remote_html, local_html in HTML_UPLOADS:
        upload_file_famulus(remote_html, local_html)
    print("DEPLOY_VAULT_DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
