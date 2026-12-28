#!/usr/bin/env python3
"""
Strata Connect -> SynaxCode Bridge (`scripts/strata_connect_synax.py`)
=====================================================================
Verifies a running Niko1221/Strata (MIT) server (/v1/models + test completion)
and optionally writes `strata_url`, `strata_key`, and `strata_model` into
`sites/.synax_providers.php` so SynaxCode Apex 1.0 uses Strata directly.

Usage:
  python3 scripts/strata_connect_synax.py --url http://127.0.0.1:8080 --key <KEY> --check
  python3 scripts/strata_connect_synax.py --url https://strata.synaxcode.com --key <KEY> --write
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PROVIDERS_FILE = BASE_DIR / "sites" / ".synax_providers.php"


def _http_json(url: str, key: str = "", payload: dict | None = None, timeout: int = 15) -> dict:
    headers = {"Content-Type": "application/json", "User-Agent": "SynaxCode-StrataConnect/1.0"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def check_strata_server(base_url: str, key: str, model: str) -> dict:
    base = base_url.rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]
    models_res = _http_json(f"{base}/v1/models", key=key)
    avail = [m.get("id") for m in (models_res.get("data") or []) if m.get("id")]
    chosen_model = model or (avail[0] if avail else "qwen4-35b-a3b")
    chat_res = _http_json(
        f"{base}/v1/chat/completions",
        key=key,
        payload={
            "model": chosen_model,
            "messages": [{"role": "user", "content": "Reply with exactly: STRATA_OK"}],
            "max_tokens": 24,
            "temperature": 0.0,
        },
        timeout=25,
    )
    reply = ((chat_res.get("choices") or [{}])[0].get("message") or {}).get("content", "")
    return {
        "ok": bool(reply.strip()),
        "url": base,
        "available_models": avail,
        "selected_model": chosen_model,
        "reply_preview": reply.strip()[:120],
    }


def write_providers_vault(url: str, key: str, model: str) -> None:
    vault = {}
    if PROVIDERS_FILE.exists():
        raw = PROVIDERS_FILE.read_text(encoding="utf-8")
        if raw.startswith("<?php exit; ?>"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else "{}"
        try:
            vault = json.loads(raw) or {}
        except json.JSONDecodeError:
            vault = {}
    vault["strata_url"] = url.rstrip("/")
    if key:
        vault["strata_key"] = key
    if model:
        vault["strata_model"] = model
    PROVIDERS_FILE.write_text(
        "<?php exit; ?>\n" + json.dumps(vault, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Connect Niko1221/Strata (MIT) to SynaxCode")
    ap.add_argument("--url", default="http://127.0.0.1:8080", help="Strata server URL")
    ap.add_argument("--key", default="", help="Strata API key")
    ap.add_argument("--model", default="", help="Strata model ID")
    ap.add_argument("--check", action="store_true", help="Verify /v1/models and test completion")
    ap.add_argument("--write", action="store_true", help="Write Strata config to sites/.synax_providers.php")
    args = ap.parse_args()

    result = {"url": args.url, "model": args.model or "auto", "checked": False, "written": False}
    if args.check:
        try:
            chk = check_strata_server(args.url, args.key, args.model)
            result["checked"] = True
            result.update(chk)
        except Exception as exc:
            result["ok"] = False
            result["error"] = str(exc)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 1

    if args.write:
        write_providers_vault(args.url, args.key, result.get("selected_model") or args.model)
        result["written"] = True
        result["providers_file"] = str(PROVIDERS_FILE)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
