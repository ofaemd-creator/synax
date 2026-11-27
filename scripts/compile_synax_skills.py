#!/usr/bin/env python3
"""
SYNAX Native Skill Compiler (`scripts/compile_synax_skills.py`)
===============================================================
Scans all installed local skill libraries (`~/.claude/skills`, `~/.agents/skills`,
`~/.gemini/config/plugins/ecc/skills`, `~/.gemini/config/plugins/synax/skills`),
deduplicates them, strips third-party harness names & local filesystem paths,
distills each skill into a clean, actionable SYNAX-native operational protocol,
and writes `sites/synax_skills_pack.json` for zero-latency PHP runtime loading.
"""

import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_FILE = BASE_DIR / "sites" / "synax_skills_pack.json"

SKILL_ROOTS = [
    Path.home() / ".gemini" / "config" / "plugins" / "synax" / "skills",
    Path.home() / ".agents" / "skills",
    Path.home() / ".claude" / "skills",
    Path.home() / ".gemini" / "config" / "plugins" / "ecc" / "skills",
]

CATEGORY_RULES = [
    ("akademik", r"(academic|prisma|pubmed|meta[-_]?anal|biostat|citation|peer[-_]?review|rebuttal|manuscript|scie|q1|journal|clinical|medical|health|hipaa|survival|kaplan|propensity|consort|equator|humaniz|paper|literature|hypothesis|scientific|tibbi|hakem|evidence|research)"),
    ("silicon", r"(synax|egraph|simd|kalman|biomed|autocal|waveform|verilog|mcu|neon|avx|compiler|formal|prover|token[-_]?shield|context[-_]?vault)"),
    ("tasarim", r"(ui|ux|design|css|tailwind|frontend|figma|canvas|a11y|accessib|threejs|gsap|svg|animation|video|remotion|hyperframes|manim|slide|mermaid|brand|theme|glass|blender|penpot|vue|react|nuxt|next|flutter|swiftui)"),
    ("guvenlik", r"(security|audit|owasp|pentest|guardrail|compliance|verify|test|tdd|e2e|playwright|pytest|jest|xunit|kotest|debug|diagnos|review|canary|bounty|risk)"),
    ("arastirma", r"(seo|marketing|competitor|keyword|content|writing|copy|brand|social|instagram|crosspost|pricing|investor|product|brainstorm|council|plan|grill|strategy|outreach|email|ops)"),
    ("muhendislik", r"(api|backend|database|postgres|mysql|redis|clickhouse|docker|kube|cloud|python|rust|golang|java|kotlin|swift|csharp|dotnet|fsharp|perl|cpp|laravel|django|spring|quarkus|fastapi|nestjs|rails|bun|vite|git|pr|refactor|perf|architect|code|agent|mcp|llm|ml|pytorch|eval|harness|loop|network|bgp|uncloud|sdk|tui)"),
]

STOP_TOKENS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "when", "use",
    "using", "into", "about", "more", "than", "also", "should", "must", "will",
    "have", "been", "were", "they", "them", "their", "what", "which", "where",
    "ile", "için", "veya", "olan", "olarak", "gibi", "daha", "kullan", "bir",
    "skill", "skills", "guide", "workflow", "patterns", "best", "practices",
}


def sanitize_text(text: str) -> str:
    if not text:
        return ""
    # Strip local paths and third-party harness names so SYNAX owns the capability natively
    text = re.sub(r"/Users/[^\s`\"'()]+", "", text)
    text = re.sub(r"~/\.[\w/.-]+", "", text)
    text = re.sub(r"\b(Claude Code|Claude|Codex|OpenClaw|Cursor|Windsurf|Antigravity|ECC)\b", "SYNAX", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_skill_md(skill_dir: Path) -> dict | None:
    md_path = skill_dir / "SKILL.md"
    if not md_path.is_file():
        return None
    try:
        raw = md_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None
    if len(raw.strip()) < 30:
        return None

    name = skill_dir.name.strip().lower()
    name = re.sub(r"[^a-z0-9_-]", "-", name)
    if not name or name.startswith("."):
        return None

    desc = ""
    body = raw
    fm = re.match(r"^---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$", raw)
    if fm:
        fm_txt = fm.group(1)
        body = fm.group(2)
        m_desc = re.search(r"^description:\s*['\"]?(.+?)['\"]?\s*$", fm_txt, re.MULTILINE)
        if m_desc:
            desc = m_desc.group(1).strip()
        else:
            m_block = re.search(r"^description:\s*[|>]-?\s*\n((?:[ \t]+.+\n?)+)", fm_txt, re.MULTILINE)
            if m_block:
                desc = " ".join(line.strip() for line in m_block.group(1).splitlines())

    # Extract concise, high-signal operational rules/steps from body (skip code fences & long tables)
    clean_body = re.sub(r"```[\s\S]*?```", " ", body)
    lines = []
    for line in clean_body.splitlines():
        s = line.strip()
        if not s or s.startswith("|") or s.startswith("<!--") or s.startswith("---"):
            continue
        if s.startswith("#"):
            h = s.lstrip("#").strip()
            if h and len(h) <= 80:
                lines.append(f"[{h}]")
            continue
        s = re.sub(r"^[-*•]\s+", "• ", s)
        if len(s) >= 12:
            lines.append(s)
        if sum(len(x) for x in lines) > 520:
            break

    protocol = sanitize_text(" ".join(lines))[:480]
    desc = sanitize_text(desc)[:200]
    if not desc:
        desc = protocol[:160]
    if not protocol:
        protocol = desc

    # Categorize
    hay = f"{name} {desc}".lower()
    cat = "muhendislik"
    for cname, pat in CATEGORY_RULES:
        if re.search(pat, hay):
            cat = cname
            break

    # Extract search keywords
    raw_tokens = re.findall(r"[a-zA-Z0-9çğıöşüÇĞİÖŞÜ]{3,}", f"{name.replace('-', ' ')} {desc}".lower())
    kw = []
    seen_kw = set()
    for t in raw_tokens:
        if t in STOP_TOKENS or t in seen_kw:
            continue
        seen_kw.add(t)
        kw.append(t)
        if len(kw) >= 14:
            break

    return {
        "id": name,
        "cat": cat,
        "desc": desc,
        "kw": kw,
        "proto": protocol,
    }


def main() -> None:
    compiled: dict[str, dict] = {}
    for root in SKILL_ROOTS:
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            if not child.is_dir():
                continue
            item = parse_skill_md(child)
            if not item:
                continue
            # Prefer earlier (higher-priority) roots if duplicate ID
            if item["id"] not in compiled:
                compiled[item["id"]] = item

    items = sorted(compiled.values(), key=lambda x: (x["cat"], x["id"]))
    cat_counts: dict[str, int] = {}
    for it in items:
        cat_counts[it["cat"]] = cat_counts.get(it["cat"], 0) + 1

    pack = {
        "version": "2.0",
        "total": len(items),
        "categories": cat_counts,
        "skills": items,
    }
    OUT_FILE.write_text(json.dumps(pack, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"COMPILED {len(items)} UNIQUE SYNAX NATIVE SKILLS -> {OUT_FILE} ({OUT_FILE.stat().st_size:,} bytes)")
    print("CATEGORIES:", json.dumps(cat_counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
