#!/usr/bin/env python3
"""Parse all 923 skills from /Users/o.farukaydin/BECERI_PAKETI into a compact,
high-signal, searchable JSONL playbook index for SYNAX Core 2.0 & chat.synaxcode.com.
"""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

BECERI_ROOT = Path("/Users/o.farukaydin/BECERI_PAKETI")
REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_INDEX = REPO_ROOT / "data" / "synax_skills_index.jsonl"
OUT_CATALOG = REPO_ROOT / "data" / "synax_skills_catalog.json"

# Turkish + English domain aliases so Turkish prompts match English SKILL.md playbooks seamlessly
CAT_ALIASES = {
    "01_TIBBI_SAGLIK": "tip tibbi saglik klinik hasta ilac tani tedavi acil hipaa emr cdss biyomedikal",
    "02_AKADEMIK_YAZIM": "akademik makale yayin hakem dergi atif kaynakca literatur tez q1 scie pubmed prisma",
    "03_BILIM_VERI": "bilim veri biyoistatistik istatistik biyoinformatik kimya genetik fizik analiz python r",
    "04_VIDEO_MONTAJ": "video montaj kurgu reels shorts youtube sinema kamera cekim altyazi ffmpeg remotion hyperframes",
    "05_ANIMASYON_HAREKET": "animasyon hareket motion gsap lottie svg canvas kare keyframe gecis",
    "06_SES_MUZIK": "ses muzik dublaj tts seslendirme podcast audio elevenlabs kokoro",
    "07_GORSEL_URETIM_STIL": "gorsel resim fotograf tasarim stil sanat afis poster kapak midjourney flux",
    "08_3D_OYUN": "3d oyun blender threejs shader modelleme render isiklandirma webgl unity",
    "09_TASARIM_ARAYUZ": "tasarim arayuz ui ux figma marka logo tipografi renk css erisilebilirlik a11y",
    "10_SUNUM_BELGE": "sunum slayt pptx pdf belge rapor diyagram mermaid grafik tablo dashboard",
    "11_PAZARLAMA_SEO_SOSYAL": "pazarlama seo sosyal medya instagram linkedin x twitter icerik reklam buyume",
    "12_ARASTIRMA_WEB": "arastirma web tarayici scraping kazima rekabet analiz dogrulama",
    "13_AJAN_MCP_LLM": "ajan agent mcp llm prompt rag eval harness orkestrasyon yapay zeka ai",
    "14_YAZILIM_GELISTIRME": "yazilim kod gelistirme programlama react nextjs python rust go java sql veritabani test tdd git",
    "15_OTOMASYON_ENTEGRASYON": "otomasyon entegrasyon api webhook n8n zapier bot whatsapp telegram cron",
    "16_GUVENLIK_UYUMLULUK": "guvenlik siber owasp zafiyet audit sifreleme kvkk gdpr uyumluluk",
    "17_IS_FINANS_OPERASYON": "is finans operasyon fatura fiyatlandirma lojistik sozlesme yatirim",
    "18_VERIMLILIK_NOT": "verimlilik not toplanti ozet bilgi yonetimi planlama",
    "19_AG_SISTEM": "ag network sistem linux sunucu vps docker kubernetes dns vpn homelab",
}


def parse_frontmatter_and_body(md_text: str) -> tuple[dict[str, str], str]:
    meta: dict[str, str] = {}
    body = md_text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", md_text, flags=re.S)
    if m:
        fm, body = m.group(1), m.group(2)
        for line in fm.splitlines():
            if ":" in line and not line.startswith((" ", "\t", "-")):
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta, body


def distill_playbook(body: str, max_chars: int = 1250) -> str:
    # Remove giant code fences > 400 chars to preserve rules/checklists/workflows
    def _trim_fence(match: re.Match) -> str:
        blk = match.group(0)
        return blk if len(blk) <= 320 else blk[:260] + "\n...[trimmed]\n```"

    cleaned = re.sub(r"```.*?```", _trim_fence, body, flags=re.S)
    cleaned = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in cleaned.splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith("<!--")]
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[:max_chars].rsplit(" ", 1)[0] + "..."
    return text


def find_skill_doc(skill_dir: Path) -> Path | None:
    for cand in ("SKILL.md", "skill.md", "README.md", "readme.md"):
        p = skill_dir / cand
        if p.is_file():
            return p
    # Fallback: first .md file
    for p in sorted(skill_dir.glob("*.md")):
        if p.is_file():
            return p
    return None


def main() -> None:
    # Load CSV metadata lookup
    csv_meta: dict[str, dict[str, str]] = {}
    csv_path = BECERI_ROOT / "beceriler.csv"
    if csv_path.exists():
        with csv_path.open(encoding="utf-8", errors="replace") as f:
            for row in csv.DictReader(f):
                csv_meta[row.get("ad", "").strip()] = row

    records: list[dict] = []
    cat_counts: dict[str, dict] = {}
    seen_ids: set[str] = set()

    for cat_dir in sorted(BECERI_ROOT.iterdir()):
        if not cat_dir.is_dir() or cat_dir.name.startswith(("_", ".")):
            continue
        cat_code = cat_dir.name
        cat_skills = 0
        cat_tr = cat_code

        for entry_name in sorted(os.listdir(cat_dir)):
            if entry_name.startswith("."):
                continue
            skill_path = cat_dir / entry_name
            if not skill_path.is_dir():
                continue
            resolved = skill_path.resolve()
            skill_id = entry_name
            if skill_id in seen_ids:
                skill_id = f"{cat_code[:2]}_{entry_name}"
            seen_ids.add(skill_id)

            cm = csv_meta.get(entry_name, {})
            if cm.get("kategori"):
                cat_tr = cm["kategori"]
            desc = cm.get("aciklama", "").strip()

            doc_file = find_skill_doc(resolved)
            playbook = ""
            if doc_file:
                try:
                    raw_md = doc_file.read_text(encoding="utf-8", errors="replace")
                    fm, body = parse_frontmatter_and_body(raw_md)
                    if not desc and fm.get("description"):
                        desc = fm["description"]
                    playbook = distill_playbook(body, max_chars=1250)
                except Exception:
                    playbook = ""

            if not playbook:
                playbook = desc

            rec = {
                "id": skill_id,
                "name": entry_name,
                "cat": cat_code,
                "cat_tr": cat_tr,
                "desc": desc[:320],
                "aliases": CAT_ALIASES.get(cat_code, ""),
                "playbook": playbook,
            }
            records.append(rec)
            cat_skills += 1

        cat_counts[cat_code] = {"cat_tr": cat_tr, "count": cat_skills}
        print(f"PARSED {cat_code:<26} ({cat_tr:<28}) -> {cat_skills:3d} skills")

    OUT_INDEX.parent.mkdir(parents=True, exist_ok=True)
    with OUT_INDEX.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    catalog = {
        "total_skills": len(records),
        "total_categories": len(cat_counts),
        "categories": cat_counts,
    }
    OUT_CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")

    mb = OUT_INDEX.stat().st_size / (1024 * 1024)
    print(f"\nTOTAL: {len(records)} skills across {len(cat_counts)} categories -> {OUT_INDEX} ({mb:.2f} MB)")


if __name__ == "__main__":
    main()
