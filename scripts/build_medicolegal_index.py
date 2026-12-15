#!/usr/bin/env python3
"""Build deterministic, traceable Turkish Medicolegal & SUT RAG index from official mevzuat.gov.tr files.

Sources indexed (all downloaded verbatim from mevzuat.gov.tr):
- 31275: Erişkinler İçin Engellilik Değerlendirmesi Hakkında Yönetmelik (RG 20.02.2019/30692) + Ek-1, Ek-2 Alan Kılavuzu, Ek-4
- 31274: Çocuklar İçin Özel Gereksinim Değerlendirmesi Hakkında Yönetmelik (ÇÖZGER, RG 20.02.2019/30692) + Ek-1..Ek-4
- 12511: Çalışma Gücü ve Meslekte Kazanma Gücü Kaybı Oranı Tespit İşlemleri Yönetmeliği (RG 11.10.2008/27021, İş Kazası A-E Cetvelleri)
- 38968: Maluliyet ve Çalışma Gücü Kaybı Tespiti İşlemleri Yönetmeliği (RG 28.09.2021/31612) + Ek-1 Hastalık Listesi
- 17229: SGK Sağlık Uygulama Tebliği (SUT, RG 24.03.2013/28597, tüm güncel değişiklikler işlenmiş tam metin)
"""

from __future__ import annotations

import html as html_lib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "mevzuat_raw"
EXT_DIR = RAW_DIR / "extracted"
OUT_INDEX = ROOT / "data" / "mevzuat_index.jsonl"


from html.parser import HTMLParser


class _CleanTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        t = tag.lower()
        if t in ("script", "style"):
            self._skip += 1
        elif t in ("p", "div", "tr", "li", "br", "table", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6"):
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style") and self._skip > 0:
            self._skip -= 1
        elif t in ("p", "div", "tr", "li", "table", "h1", "h2", "h3", "h4", "h5", "h6"):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip == 0:
            self.parts.append(data)


def html_to_clean_text(raw_html: str) -> str:
    parser = _CleanTextParser()
    parser.feed(raw_html or "")
    parser.close()
    txt = html_lib.unescape("".join(parser.parts))
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in txt.splitlines()]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)


def chunk_text(
    text: str,
    *,
    cat: str,
    mevzuat_no: str,
    title: str,
    base_section: str,
    max_chars: int = 1200,
    overlap: int = 140,
) -> list[dict]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    chunks: list[dict] = []
    cur_section = base_section
    buf: list[str] = []
    buf_len = 0

    heading_re = re.compile(
        r"^(?:MADDE\s+\d+|EK\s*[-–]?\s*\d+|BÖLÜM\s+\d+|"
        r"\d+\.\d+(?:\.\d+)*\s*[-–.]\s*[A-ZÇĞİÖŞÜ]|"
        r"[A-ZÇĞİÖŞÜ0-9\s/().-]{6,90}:?$)"
    )

    def flush() -> None:
        nonlocal buf, buf_len
        if not buf:
            return
        body = "\n".join(buf).strip()
        if len(body) >= 40:
            chunks.append({
                "id": f"{cat}_{len(chunks)+1:04d}",
                "cat": cat,
                "mevzuat_no": mevzuat_no,
                "title": title,
                "section": cur_section[:120],
                "text": body,
            })
        # Keep short overlap from tail
        if overlap > 0 and len(body) > overlap:
            tail = body[-overlap:]
            buf = [tail]
            buf_len = len(tail)
        else:
            buf = []
            buf_len = 0

    for ln in lines:
        if len(ln) <= 100 and heading_re.match(ln) and (
            ln.startswith(("MADDE ", "EK-", "EK ", "BÖLÜM"))
            or re.match(r"^\d+\.\d+", ln)
            or (ln.isupper() and len(ln) >= 6 and not ln.isdigit())
        ):
            if buf_len >= 350:
                flush()
            cur_section = f"{base_section} | {ln[:80]}"

        if buf_len + len(ln) + 1 > max_chars and buf:
            flush()
        buf.append(ln)
        buf_len += len(ln) + 1

    flush()
    return chunks


def build_index() -> list[dict]:
    all_chunks: list[dict] = []

    sources = [
        # 1. Mevzuat 31275 (Trafik Kazası / Erişkinler İçin Engellilik)
        ("31275_eiedhy.html", "html", "trafik_31275", "31275", "Erişkinler İçin Engellilik Değerlendirmesi Yönetmeliği (RG 20.02.2019/30692)", "Yönetmelik Ana Metin"),
        ("extracted/31275/31275_02.txt", "txt", "trafik_31275_ek2", "31275", "Mevzuat 31275 Ek-2 Engel Alanları Kılavuzu", "Ek-2 Engel Alanları Kılavuzu"),
        ("extracted/31275/31275_04.txt", "txt", "trafik_31275", "31275", "Mevzuat 31275 Ek-4 Terör, Kaza ve Yaralanma Rapor Formu", "Ek-4 Kaza/Yaralanma Raporu"),

        # 2. Mevzuat 31274 (ÇÖZGER - 18 yaş altı)
        ("31274_cozger.html", "html", "cozger_31274", "31274", "ÇÖZGER - Çocuklar İçin Özel Gereksinim Değerlendirmesi Yönetmeliği (RG 20.02.2019/30692)", "ÇÖZGER Ana Metin"),
        ("extracted/31274/31274_02.txt", "txt", "cozger_31274_ek2", "31274", "ÇÖZGER Ek-2 Çocuklar İçin Özel Gereksinim Kılavuzu", "ÇÖZGER Ek-2 Kılavuz"),
        ("extracted/31274/31274_03.txt", "txt", "cozger_31274", "31274", "ÇÖZGER Ek-3 Mevzuat Uyum Tablosu (ÖGV/ÖKGV Oran Eşleşmesi)", "ÇÖZGER Ek-3 Uyum Tablosu"),

        # 3. Mevzuat 12511 (İş Kazası & Meslek Hastalığı - 2008 A-E Cetvelleri)
        ("12511_is_kazasi_2008.html", "html", "is_kazasi_12511", "12511", "Çalışma Gücü ve Meslekte Kazanma Gücü Kaybı Oranı Tespit Yönetmeliği (RG 11.10.2008/27021, İş Kazası A-E Cetvelleri)", "2008 İş Kazası Yönetmeliği Ana Metin"),
        ("extracted/12511/7.5.12511 ek1.txt", "txt", "is_kazasi_12511", "12511", "Mevzuat 12511 Ek-1 Arıza/Hastalık Listesi (2008/27021 RG)", "2008 Ek-1 Arıza Listesi"),
        ("extracted/12511/7.5.12511 ek2.txt", "txt", "is_kazasi_12511_ek2", "12511", "Mevzuat 12511 Ek-2 Meslek Hastalıkları Listesi (2008/27021 RG)", "2008 Ek-2 Meslek Hastalıkları"),
        ("extracted/12511/7.5.12511 ek3 ABC.txt", "txt", "is_kazasi_12511_cetvel", "12511", "Mevzuat 12511 Ek-3 A, B, C Cetvelleri (İş Kazası Arıza Ağırlık & Meslek Grupları)", "2008 A-B-C Cetvelleri"),
        ("extracted/12511/7.5.12511 ek3 D.txt", "txt", "is_kazasi_12511_cetvel", "12511", "Mevzuat 12511 Ek-3 D Cetveli (Yaş & Arıza Ağırlık Ölçüsü -> MKGK %)", "2008 D Cetveli"),
        ("extracted/12511/7.5.12511 ek3 E.txt", "txt", "is_kazasi_12511_cetvel", "12511", "Mevzuat 12511 Ek-3 E Cetveli (Birden Fazla Arıza Birleştirme)", "2008 E Cetveli"),

        # 4. Mevzuat 38968 (Genel Maluliyet / Malulen Emeklilik - 2021)
        ("38968_maluliyet_2021.html", "html", "maluliyet_38968", "38968", "Maluliyet ve Çalışma Gücü Kaybı Tespiti İşlemleri Yönetmeliği (RG 28.09.2021/31612)", "2021 Maluliyet Ana Metin"),
        ("extracted/38968_ek1.txt", "txt", "maluliyet_38968_ek1", "38968", "Mevzuat 38968 Ek-1 Hastalık Listesi (Ağır/Orta/Hafif Çalışma Gücü Kaybı)", "2021 Maluliyet Ek-1 Hastalık Listesi"),

        # 5. Mevzuat 17229 (SGK Sağlık Uygulama Tebliği - SUT)
        ("17229_sut.html", "html", "sut_17229", "17229", "SGK Sağlık Uygulama Tebliği (SUT — RG 24.03.2013/28597, Güncel Tam Metin)", "SUT"),
    ]

    for rel_path, kind, cat, mev_no, title, base_sec in sources:
        fp = RAW_DIR / rel_path
        if not fp.exists():
            print(f"SKIP MISSING: {fp}")
            continue
        raw = fp.read_text(encoding="utf-8", errors="replace")
        text = html_to_clean_text(raw) if kind == "html" else raw
        chunks = chunk_text(text, cat=cat, mevzuat_no=mev_no, title=title, base_section=base_sec)
        print(f"INDEXED {rel_path:<32} -> {len(chunks):4d} chunks ({len(text):,} chars)")
        all_chunks.extend(chunks)

    OUT_INDEX.parent.mkdir(parents=True, exist_ok=True)
    with OUT_INDEX.open("w", encoding="utf-8") as f:
        for ch in all_chunks:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")

    size_mb = OUT_INDEX.stat().st_size / (1024 * 1024)
    print(f"\nTOTAL: {len(all_chunks)} chunks written to {OUT_INDEX} ({size_mb:.2f} MB)")
    return all_chunks


if __name__ == "__main__":
    build_index()
