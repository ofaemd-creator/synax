#!/usr/bin/env python3
"""Generate SYNAXCODE Official Legal Filing Kit + Free RFC-3161 Cryptographic Timestamp.

Outputs under legal/official-filing-kit/:
1. FSEK_ILK_25_SON_25_SAYFA.txt & .html  (5846 sayılı FSEK Bilgisayar Programı Kayıt-Tescil)
2. FSEK_ESER_KUNYESI.md                  (Kültür Bakanlığı e-Devlet başvuru künyesi)
3. TURKPATENT_MARKA_BASVURU_SINIF_9_42_44.md (EPATS Sınıf 9, 42, 44 marka başvuru kılavuzu)
4. SYNAX_RELEASE_SHA256_MANIFEST.txt     (Tüm çekirdek dosyaların SHA-256 kriptografik özeti)
5. SYNAX_RELEASE_SHA256_MANIFEST.tsr     (Ücretsiz RFC-3161 FreeTSA doğrulanmış zaman damgası)
"""

from __future__ import annotations

import datetime
import hashlib
import html as html_lib
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "legal" / "official-filing-kit"
LINES_PER_PAGE = 52


def collect_core_source_files() -> list[Path]:
    patterns = [
        "synax_myelin_engine.c",
        "include/*.h",
        "include/*.hpp",
        "src/synax/*.py",
        "deploy/sovereign-llm/server.py",
        "deploy/sovereign-llm/Modelfile.synax-core",
        "editors/vscode-synax-agent-office/*.js",
        "sites/api.php",
        "sites/chat_commands.php",
    ]
    files: list[Path] = []
    for pat in patterns:
        for p in sorted(ROOT.glob(pat)):
            if p.is_file():
                files.append(p)
    return files


def build_fsek_excerpt(files: list[Path], commit_sha: str, now_utc: str) -> None:
    all_lines: list[str] = []
    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        all_lines.append(f"// ==================== FILE: {rel} ====================")
        try:
            for idx, ln in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                all_lines.append(f"{idx:04d} | {ln[:110]}")
        except Exception:
            continue

    pages = [all_lines[i : i + LINES_PER_PAGE] for i in range(0, len(all_lines), LINES_PER_PAGE)]
    first_25 = pages[:25]
    last_25 = pages[-25:] if len(pages) > 25 else []

    header = (
        f"SYNAX / SYNAXCODE — 5846 SAYILI FSEK BİLGİSAYAR PROGRAMI İSTEĞE BAĞLI KAYIT-TESCİL\n"
        f"Eser Sahibi : Dr. Ömer Faruk Aydın\n"
        f"Eser Adı    : SYNAX Programming Language, Sovereign Core 2.0 & Agent Office\n"
        f"Web / Repo  : https://synaxcode.com | https://github.com/ofaemd-creator/synax\n"
        f"Git Commit  : {commit_sha}\n"
        f"Tarih (UTC) : {now_utc}\n"
        f"Toplam Kaynak Sayfa: {len(pages)} (İlk 25 + Son 25 Sayfa Sunulmaktadır)\n"
        + "=" * 88
        + "\n\n"
    )

    chunks = [header]
    for i, pg in enumerate(first_25, 1):
        chunks.append(f"--- İLK 25 SAYFA | SAYFA {i}/25 ---\n" + "\n".join(pg) + "\n\n")
    for i, pg in enumerate(last_25, 1):
        chunks.append(f"--- SON 25 SAYFA | SAYFA {i}/25 ---\n" + "\n".join(pg) + "\n\n")

    txt_content = "".join(chunks)
    (OUT_DIR / "FSEK_ILK_25_SON_25_SAYFA.txt").write_text(txt_content, encoding="utf-8")

    # Clean printable HTML (Cmd+P -> PDF for e-Devlet upload)
    html_pages = []
    for label, group in [("İLK 25 SAYFA", first_25), ("SON 25 SAYFA", last_25)]:
        for i, pg in enumerate(group, 1):
            escaped = html_lib.escape("\n".join(pg))
            html_pages.append(
                f'<section class="page"><div class="hdr">SYNAXCODE (Dr. Ömer Faruk Aydın) · {label} · Sayfa {i}/25 · Commit {commit_sha[:10]}</div>'
                f"<pre>{escaped}</pre></section>"
            )
    html_doc = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="UTF-8"><title>SYNAXCODE FSEK İlk 25 + Son 25 Sayfa</title>
<style>body{{font-family:Menlo,Consolas,monospace;font-size:9px;margin:0;color:#111}}
.page{{page-break-after:always;padding:18px 22px}}
.hdr{{font-weight:700;border-bottom:1px solid #333;padding-bottom:4px;margin-bottom:8px;font-size:10px}}
pre{{margin:0;white-space:pre-wrap;line-height:1.25}}</style></head>
<body>{''.join(html_pages)}</body></html>"""
    (OUT_DIR / "FSEK_ILK_25_SON_25_SAYFA.html").write_text(html_doc, encoding="utf-8")
    print(f"FSEK EXCERPT READY: {len(first_25)}+{len(last_25)} pages ({len(all_lines):,} total source lines)")


def build_guides_and_manifest(files: list[Path], commit_sha: str, now_utc: str) -> Path:
    (OUT_DIR / "FSEK_ESER_KUNYESI.md").write_text(
        f"""# Kültür ve Turizm Bakanlığı — Bilgisayar Programı Kayıt-Tescil Künyesi (5846 SK)

- **Başvuru Portalı:** e-Devlet → *Kültür ve Turizm Bakanlığı / İsteğe Bağlı Kayıt-Tescil Başvurusu (İlim ve Edebiyat Eseri — Bilgisayar Programı)*
- **Eser Sahibi:** Dr. Ömer Faruk Aydın
- **Eser Adı:** SYNAXCODE — SYNAX (.sx) Derleyici, Sovereign Core 2.0 Yapay Zeka Motoru ve VS Code Agent Office
- **Eser Türü:** İlim ve Edebiyat Eseri — Bilgisayar Programı (5846 sayılı FSEK m. 2/1)
- **İlk Alenileşme / Sürüm:** v2.0 (2026) · `https://synaxcode.com` · `https://github.com/ofaemd-creator/synax`
- **Programlama Dilleri:** C11, C++17, Python 3.12, PHP 8, JavaScript (Node.js / VS Code API)
- **Git Commit Özeti:** `{commit_sha}` ({now_utc})
- **Eklenecek Dosya:** `FSEK_ILK_25_SON_25_SAYFA.html` dosyasını tarayıcıda açıp **Yazdır → PDF Olarak Kaydet** diyerek e-Devlet'e yükleyin.
""",
        encoding="utf-8",
    )

    (OUT_DIR / "TURKPATENT_MARKA_BASVURU_SINIF_9_42_44.md").write_text(
        """# TÜRKPATENT EPATS — Marka Tescil Başvuru Rehberi (SYNAX / SYNAXCODE)

- **Portal:** https://epats.turkpatent.gov.tr (e-Devlet girişi)
- **Başvurulacak Kelime/Şekil Markaları:** `SYNAXCODE` (öncelikli), `SYNAX`, `SYNAX AI`
- **Hak Sahibi:** Dr. Ömer Faruk Aydın

## Önerilen Nice Sınıfları ve Mal/Hizmet Listesi

1. **Sınıf 09 (Yazılım, Yapay Zeka & Derleyici Ürünleri):**
   - Bilgisayar yazılımları, indirilebilir bilgisayar programları, yapay zeka yazılımları, kod derleyicileri, geliştirici eklentileri (IDE/VS Code eklentileri), ses/görüntü/metin işleme yazılımları, veri analizi ve bilimsel hesaplama yazılımları.
2. **Sınıf 42 (SaaS, Bulut Bilişim & Yazılım Geliştirme Hizmetleri):**
   - Hizmet olarak yazılım (SaaS), yapay zeka tabanlı çevrimiçi platform hizmetleri, bilgisayar yazılımı tasarımı, geliştirilmesi, güncellenmesi ve kiralanması, bilimsel ve tıbbi araştırma amaçlı veri analizi yazılımları sağlama, bulut bilişim hizmetleri.
3. **Sınıf 44 (İsteğe Bağlı — Tıbbi Bilgi & Karar Destek Hizmetleri):**
   - Tıbbi bilgi sağlama hizmetleri, sağlık profesyonellerine yönelik bilimsel/tıbbi bilgi destek sistemleri (tanı/tedavi yerine geçmeyen karar destek).

## Başvuru Öncesi Kontrol
- EPATS → *Marka Araştırma* bölümünden `SYNAX` ve `SYNAXCODE` kelimelerini Sınıf 9 ve 42'de sorgulayıp benzerlik kontrolü yaptıktan sonra çevrimiçi başvuruyu tamamlayın.
""",
        encoding="utf-8",
    )

    lines = [
        "SYNAXCODE CRYPTOGRAPHIC SHA-256 SOURCE MANIFEST",
        f"Owner     : Dr. Omer Faruk Aydin (https://synaxcode.com)",
        f"License   : Apache-2.0 + SYNAX Commercial Dual-License",
        f"GitCommit : {commit_sha}",
        f"Timestamp : {now_utc}",
        "-" * 80,
    ]
    for f in files:
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        rel = f.relative_to(ROOT).as_posix()
        lines.append(f"{digest}  {rel}")

    manifest_path = OUT_DIR / "SYNAX_RELEASE_SHA256_MANIFEST.txt"
    manifest_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"MANIFEST WRITTEN: {manifest_path} ({len(files)} files hashed)")
    return manifest_path


def obtain_free_rfc3161_timestamp(manifest_path: Path) -> None:
    tsq = OUT_DIR / "SYNAX_RELEASE_SHA256_MANIFEST.tsq"
    tsr = OUT_DIR / "SYNAX_RELEASE_SHA256_MANIFEST.tsr"

    subprocess.run(
        ["openssl", "ts", "-query", "-data", str(manifest_path), "-no_nonce", "-sha256", "-cert", "-out", str(tsq)],
        check=True,
    )
    tsa_urls = [
        ("DigiCert Public RFC-3161 TSA", "http://timestamp.digicert.com"),
        ("Sectigo Public RFC-3161 TSA", "http://timestamp.sectigo.com"),
        ("FreeTSA RFC-3161", "https://freetsa.org/tsr"),
    ]
    used_tsa = ""
    tsr_bytes = b""
    for label, url in tsa_urls:
        try:
            req = urllib.request.Request(
                url,
                data=tsq.read_bytes(),
                headers={"Content-Type": "application/timestamp-query", "User-Agent": "SYNAX-Legal-TSA/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                raw = r.read()
            if len(raw) > 200:
                tsr_bytes = raw
                used_tsa = f"{label} ({url})"
                break
        except Exception:
            continue

    if not tsr_bytes:
        raise RuntimeError("No public RFC-3161 TSA responded.")

    tsr.write_bytes(tsr_bytes)
    info = subprocess.run(
        ["openssl", "ts", "-reply", "-in", str(tsr), "-text"],
        capture_output=True,
        text=True,
        check=True,
    )
    if "Status: Granted" not in info.stdout:
        raise RuntimeError(f"TSA did not grant timestamp:\n{info.stdout[:400]}")

    (OUT_DIR / "RFC3161_TIMESTAMP_PROOF.txt").write_text(
        f"AUTHORITY : {used_tsa}\nSTATUS    : Granted (RFC-3161 Cryptographic Timestamp)\n\n{info.stdout}",
        encoding="utf-8",
    )
    print(f"FREE RFC-3161 TIMESTAMP GRANTED BY {used_tsa} ({len(tsr_bytes):,} bytes)")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    commit_sha = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    files = collect_core_source_files()
    build_fsek_excerpt(files, commit_sha, now_utc)
    manifest = build_guides_and_manifest(files, commit_sha, now_utc)
    obtain_free_rfc3161_timestamp(manifest)


if __name__ == "__main__":
    main()
