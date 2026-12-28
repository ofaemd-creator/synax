#!/usr/bin/env python3
"""Telegram owner lockdown: prepare secret, deploy, set webhook with secret_token, verify. Never prints secrets."""
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.request
from pathlib import Path

from scripts.chrome_hostinger_deploy import ensure_file_manager_tab, upload_file_famulus

HOME = Path.home() / ".synax"
REPO = Path(__file__).resolve().parent.parent
OWNER_USERNAME = "omerfa_md"
ROOT = "/domains/synaxcode.com/public_html"
HOOK = "https://synaxcode.com/telegram_webhook.php"
UA = "Mozilla/5.0 (SYNAX tg verifier)"


def find_token() -> str:
    pat = re.compile(r"\$server_telegram_token\s*=\s*'([^']+)'")
    cands = [HOME / ".synax_env.php", REPO / "sites" / ".synax_env.php"]
    cands += list(REPO.rglob(".synax_env.php"))[:5] + list(HOME.glob("*.php"))
    for p in cands:
        try:
            m = pat.search(p.read_text())
            if m:
                return m.group(1)
        except Exception:
            pass
    return ""


def write_private(path: Path, text: str) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(text)
    os.chmod(path, 0o600)


def post(url, body, headers=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def main() -> int:
    token = find_token()
    if not token:
        print("HATA: Telegram bot token'ı yerelde bulunamadı; işlem durduruldu.")
        return 2
    secret_file = HOME / "telegram_webhook_secret"
    if secret_file.exists():
        hook_secret = secret_file.read_text().strip()
    else:
        hook_secret = secrets.token_urlsafe(32)
        write_private(secret_file, hook_secret)
    write_private(HOME / ".synax_telegram.php",
                  "<?php\n"
                  f"$telegram_webhook_secret = '{hook_secret}';\n"
                  f"$telegram_owner_username = '{OWNER_USERNAME}';\n")
    write_private(HOME / "empty.json", "{}")

    ensure_file_manager_tab()
    upload_file_famulus(f"{ROOT}/.synax_telegram.php", HOME / ".synax_telegram.php")          # config first
    upload_file_famulus(f"{ROOT}/telegram_webhook.php", REPO / "sites" / "telegram_webhook.php")
    upload_file_famulus(f"{ROOT}/.telegram_sessions.json", HOME / "empty.json")               # wipe public legacy store

    s, b = post(f"https://api.telegram.org/bot{token}/setWebhook", {
        "url": HOOK, "secret_token": hook_secret,
        "allowed_updates": ["message", "edited_message", "callback_query"], "max_connections": 20})
    print("setWebhook:", s, json.loads(b).get("description", "") if b.startswith("{") else "")

    res = []

    def check(name, ok):
        res.append(ok)
        print(("PASS " if ok else "FAIL ") + name)

    s, _ = post(HOOK, {"update_id": 1})
    check("Gizli başlıksız webhook isteği reddedildi (403)", s == 403)
    s, _ = post(HOOK, {"update_id": 1}, {"X-Telegram-Bot-Api-Secret-Token": "yanlis"})
    check("Yanlış gizli başlıklı istek reddedildi (403)", s == 403)
    fake = {"update_id": 2, "message": {"message_id": 1, "chat": {"id": 1}, "from": {"id": 424242, "username": "baska_biri", "first_name": "Test"}, "text": "/status"}}
    s, b = post(HOOK, fake, {"X-Telegram-Bot-Api-Secret-Token": hook_secret})
    check("Doğru başlıkla yetkisiz kullanıcı /status -> kod hatasız çalıştı (200)", s == 200 and '"ok":true' in b.replace(" ", ""))
    s, b = get("https://synaxcode.com/.telegram_sessions.json")
    check("Eski açık oturum dosyası boşaltıldı", "history" not in b)
    s, b = get("https://synaxcode.com/.telegram_owner.php")
    check("Sahip kayıt dosyası doğrudan okunamıyor", "pinned_at" not in b)

    s, b = get(f"https://api.telegram.org/bot{token}/getWebhookInfo")
    info = json.loads(b).get("result", {})
    check("Webhook kayıtlı ve hata yok", info.get("url") == HOOK and not info.get("last_error_message"))
    print("bekleyen güncelleme:", info.get("pending_update_count"))
    print(f"\nSONUÇ: {sum(res)}/{len(res)} test geçti")
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(main())
