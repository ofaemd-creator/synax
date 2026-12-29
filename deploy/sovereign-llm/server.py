#!/usr/bin/env python3
"""
SYNAX Sovereign Core LLM Gateway (`deploy/sovereign-llm/server.py`)
===================================================================
Production OpenAI-compatible gateway that exposes your self-hosted Ollama or
vLLM engine to `synaxcode.com` / `chat.synaxcode.com` (`api.php` Tier-0) and
external clients over HTTPS with Bearer token auth, rate limiting, and health
monitoring.
"""

from __future__ import annotations

import ast
import hashlib
import hmac
import json
import operator
import os
import re
import secrets
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Deque, Dict, List, Tuple

HOST = os.environ.get("SYNAX_LLM_HOST", "127.0.0.1")
PORT = int(os.environ.get("SYNAX_LLM_PORT", "8088"))
API_KEY = os.environ.get("SYNAX_LLM_API_KEY", "").strip()
ENGINE = os.environ.get("SYNAX_LLM_ENGINE", "ollama").strip().lower()  # ollama | vllm
BACKEND_URL = os.environ.get(
    "SYNAX_LLM_BACKEND_URL",
    "http://127.0.0.1:11434/v1/chat/completions"
    if ENGINE == "ollama"
    else "http://127.0.0.1:8000/v1/chat/completions",
).strip()
DEFAULT_MODEL = os.environ.get("SYNAX_LLM_MODEL", "synax-core").strip()
RATE_LIMIT_PER_MIN = int(os.environ.get("SYNAX_LLM_RPM", "30"))
BACKEND_TIMEOUT_SEC = int(os.environ.get("SYNAX_LLM_TIMEOUT", "120"))
MAX_BODY_BYTES = int(os.environ.get("SYNAX_LLM_MAX_BODY", str(8 * 1024 * 1024)))  # 8 MB for base64 multimodal images
CALIBRATION_FILE = Path(os.environ.get("SYNAX_CALIBRATION_FILE", "/opt/synax-llm/calibration_memory.jsonl"))
DIFFUSION_URL = os.environ.get("SYNAX_DIFFUSION_URL", "").strip()
_calibration_lock = threading.Lock()

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)
from synaptic_memory import SynapticMemoryEngine

_synaptic_lock = threading.Lock()
_synaptic_engine: SynapticMemoryEngine | None = None
_synaptic_db_path_loaded: str = ""


def get_synaptic_memory() -> SynapticMemoryEngine:
    global _synaptic_engine, _synaptic_db_path_loaded
    cur_path = os.environ.get("SYNAX_SYNAPTIC_DB", "/opt/synax-llm/synaptic_memory.json.gz")
    with _synaptic_lock:
        if _synaptic_engine is None or _synaptic_db_path_loaded != cur_path:
            _synaptic_engine = SynapticMemoryEngine(db_path=cur_path)
            _synaptic_db_path_loaded = cur_path
        return _synaptic_engine


def recall_synaptic_context(query: str, top_k: int = 3) -> List[str]:
    if not query or len(query.strip()) < 3:
        return []
    hits = get_synaptic_memory().recall(query, top_k=top_k, hops=1)
    out: List[str] = []
    for h in hits:
        prefix = f"[{h['anchor']}] " if h.get("anchor") else ""
        out.append(f"- {prefix}{h['text']} (bağ={len(h.get('links', []))}, güç={h['strength']})")
    return out


def classify_task_intent(text: str) -> Dict[str, Any]:
    """Deterministic specialist task router for code, visual, analysis, or general queries."""
    low = text.lower()
    if re.search(r"```|\b(python|php|javascript|typescript|rust|sql|html|css|bash|docker|api|bug|hata|kod|refactor|function|class|def |mimari)\b", low):
        return {"domain": "code", "temperature": 0.2, "max_tokens": 4096}
    if re.search(r"\b(svg|görsel|resim|çiz|tasarım|diagram|diyagram|grafik|canvas|ui|ux|logo|poster)\b", low):
        return {"domain": "visual", "temperature": 0.45, "max_tokens": 3072}
    if re.search(r"\b(analiz|karşılaştır|kanıt|formül|hesapla|mevzuat|kanun|madde|klinik|pubmed|istatistik|neden|strateji|rapor)\b", low):
        return {"domain": "analysis", "temperature": 0.25, "max_tokens": 4096}
    return {"domain": "general", "temperature": 0.4, "max_tokens": 2048}

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval_ast_math(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_ast_math(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        left = _eval_ast_math(node.left)
        right = _eval_ast_math(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 20:
            raise ValueError("exponent too large")
        return _SAFE_OPS[type(node.op)](left, right)
    raise ValueError("unsupported expression")


def verify_math_in_prompt(text: str) -> str | None:
    """Detect explicit arithmetic expressions and compute exact 0-error verified result."""
    if not text or len(text) > 500:
        return None
    normalized = text.replace("×", "*").replace("÷", "/").replace("−", "-").replace("–", "-")
    allowed = set("0123456789.+-*/() ")
    best = ""
    cur = []
    for ch in normalized:
        if ch in allowed:
            cur.append(ch)
        else:
            cand = "".join(cur).strip()
            if len(cand) > len(best) and any(op in cand for op in "+-*/") and any(d.isdigit() for d in cand):
                best = cand
            cur = []
    cand = "".join(cur).strip()
    if len(cand) > len(best) and any(op in cand for op in "+-*/") and any(d.isdigit() for d in cand):
        best = cand
    expr = best.strip()
    if len(expr) < 3 or expr.count("-") == len(expr.replace(" ", "")):
        return None
    try:
        tree = ast.parse(expr, mode="eval")
        val = _eval_ast_math(tree.body)
        fmt = str(int(val)) if abs(val - round(val)) < 1e-9 else f"{val:.6g}"
        return f"{expr} = {fmt}"
    except Exception:
        return None


def load_calibrated_hints(query: str, max_items: int = 3) -> List[str]:
    """Retrieve relevant self-calibrated knowledge entries from local JSONL store."""
    if not query or not CALIBRATION_FILE.exists():
        return []
    q_tokens = {w for w in re.findall(r"[\wçğıöşüÇĞİÖŞÜ]{3,}", query.lower())}
    if not q_tokens:
        return []
    scored: List[Tuple[int, str]] = []
    try:
        with _calibration_lock:
            lines = CALIBRATION_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()[-400:]
        for line in lines:
            if not line.strip():
                continue
            item = json.loads(line)
            blob = (str(item.get("topic", "")) + " " + str(item.get("rule", ""))).lower()
            b_tokens = {w for w in re.findall(r"[\wçğıöşüÇĞİÖŞÜ]{3,}", blob)}
            overlap = len(q_tokens & b_tokens)
            if overlap >= 2:
                scored.append((overlap, f"{item.get('topic', '')}: {item.get('rule', '')}".strip(": ")))
    except Exception:
        return []
    scored.sort(key=lambda x: x[0], reverse=True)
    return [s[1] for s in scored[:max_items]]


def verify_balthazard_in_prompt(text: str) -> Optional[str]:
    """Exact zero-error Balthazard formula calculator (Mevzuat No: 31275 Ek-3 + Art. 10/4 age 65+ rule)."""
    low = (text or "").lower()
    if not any(k in low for k in ("balthazard", "baltazar", "maluliyet", "engellilik", "özürlülük", "engel oran")):
        return None
    nums: List[float] = []
    for m_pct in re.finditer(r"%\s?(\d{1,3}(?:[.,]\d{1,2})?)|(\d{1,3}(?:[.,]\d{1,2})?)\s?%", text[:2000]):
        tok = m_pct.group(1) or m_pct.group(2)
        if tok:
            nums.append(float(tok.replace(",", ".")))
    valid = sorted([n for n in nums if 0.0 < n <= 100.0], reverse=True)
    if len(valid) < 2 or len(valid) > 12:
        return None
    combined = valid[0]
    for r in valid[1:]:
        combined = combined + r * (1.0 - combined / 100.0)
    rates_str = ", ".join(f"%{v:g}" for v in valid)
    age_match = re.search(r"\b(6[5-9]|[7-9]\d)\s*(?:yaş|yas)", low)
    if age_match:
        with_age = combined + 10.0 * (1.0 - combined / 100.0)
        return (
            f"Balthazard({rates_str}) = %{combined:.2f}; "
            f"65+ yaş ilavesi (Mevzuat 31275 m.10/4, +%10 Balthazard) = %{with_age:.2f} (yuvarlanmış: %{round(with_age)})"
        )
    return f"Balthazard({rates_str}) = %{combined:.2f} (yuvarlanmış: %{round(combined)})"


def save_calibration_entry(topic: str, rule: str) -> Dict[str, Any]:
    """Persist a verified self-calibration rule into local sovereign JSONL memory."""
    entry = {
        "id": f"cal_{secrets.token_hex(6)}",
        "topic": topic.strip()[:200],
        "rule": rule.strip()[:1200],
        "ts": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
    }
    CALIBRATION_FILE.parent.mkdir(parents=True, exist_ok=True)
    with _calibration_lock:
        with CALIBRATION_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


_MEVZUAT_INDEX_CACHE: List[Dict[str, Any]] | None = None
_MEVZUAT_LOCK = threading.Lock()
MEVZUAT_INDEX_FILE = Path(os.getenv("SYNAX_MEVZUAT_INDEX", "/opt/synax-llm/mevzuat_index.jsonl"))
_LOCAL_MEVZUAT_FALLBACK = Path(__file__).resolve().parent.parent.parent / "data" / "mevzuat_index.jsonl"
_TR_FOLD_MAP = str.maketrans("ÇĞİIÖŞÜçğıiöşü", "cgiiosucgiiosu")
_TR_STOPWORDS = {
    "bir", "ve", "ile", "icin", "bu", "su", "da", "de", "mi", "mu", "ne", "nedir",
    "nasil", "hangi", "kac", "gore", "olarak", "olan", "veya", "ya", "en", "cok",
    "ise", "kadar", "sonra", "once", "gibi", "uzere", "her", "tum", "hepsi",
}
_MEDICOLEGAL_SUT_RE = re.compile(
    r"\b(bilirki|malul|ozurlul|engellil|balthazard|baltazar|adli\s*tip|btm|ytsd|"
    r"is\s*kazas|trafik\s*kazas|cozger|eiedhy|calisma\s*gucu|meslekte\s*kazanma|mkgk|"
    r"31275|31274|12511|38968|17229|cetvel|sut|saglik\s*uygulama|sgk|medula|ek-?2|ek-?3|ek-?4|"
    r"katilim\s*pay|ilave\s*ucret|yogun\s*bakim|protez|ortez|ktk\s*98|rucu|meslek\s*hastalig|"
    r"amputasyon|skolyoz|epilepsi|isitme\s*kayb|gorme\s*kayb|disk\s*herni|kirik|sekel)\w*",
    re.IGNORECASE,
)


def _fold_tr(text: str) -> str:
    return text.translate(_TR_FOLD_MAP).lower()


def _load_mevzuat_index() -> List[Dict[str, Any]]:
    global _MEVZUAT_INDEX_CACHE
    with _MEVZUAT_LOCK:
        if _MEVZUAT_INDEX_CACHE is not None:
            return _MEVZUAT_INDEX_CACHE
        src = MEVZUAT_INDEX_FILE if MEVZUAT_INDEX_FILE.exists() else _LOCAL_MEVZUAT_FALLBACK
        rows: List[Dict[str, Any]] = []
        if src.exists():
            try:
                for ln in src.read_text(encoding="utf-8", errors="replace").splitlines():
                    ln = ln.strip()
                    if not ln:
                        continue
                    obj = json.loads(ln)
                    obj["_folded"] = _fold_tr(
                        f"{obj.get('mevzuat_no', '')} {obj.get('title', '')} {obj.get('section', '')} {obj.get('text', '')}"
                    )
                    rows.append(obj)
            except Exception:
                rows = []
        _MEVZUAT_INDEX_CACHE = rows
        return rows


def search_mevzuat_index(prompt_text: str, top_k: int = 4) -> List[str]:
    """Deterministic, zero-dependency retrieval over official mevzuat.gov.tr 31275, 31274, 12511, 38968, and 17229 SUT."""
    if not prompt_text:
        return []
    folded_q = _fold_tr(prompt_text)
    if not _MEDICOLEGAL_SUT_RE.search(folded_q):
        return []
    rows = _load_mevzuat_index()
    if not rows:
        return []

    tokens = [
        t for t in re.findall(r"[a-z0-9/-]{3,}", folded_q)
        if t not in _TR_STOPWORDS
    ]
    if not tokens:
        return []
    uniq_tokens = list(dict.fromkeys(tokens))[:14]

    # Category boost map based on query intent
    boosts: Dict[str, float] = {}
    if any(k in folded_q for k in ("sut", "saglik uygulama", "ek-2/b", "ek-2/c", "ek-4/a", "medula", "katilim pay", "ilave ucret", "yogun bakim", "protez", "ortez", "fatura", "ktk 98", "17229")):
        boosts["sut_17229"] = 4.0
    if any(k in folded_q for k in ("trafik", "31275", "engellilik", "ozurluluk", "ek-4", "balthazard")):
        boosts["trafik_31275"] = 3.5
        boosts["trafik_31275_ek2"] = 3.5
    if any(k in folded_q for k in ("cozger", "cocuk", "31274", "okgv", "ogv")):
        boosts["cozger_31274"] = 4.0
        boosts["cozger_31274_ek2"] = 4.0
    if any(k in folded_q for k in ("is kazas", "mkgk", "meslek hastalig", "12511", "2008", "cetvel", "meslek grub")):
        boosts["is_kazasi_12511"] = 4.0
        boosts["is_kazasi_12511_ek2"] = 3.8
        boosts["is_kazasi_12511_cetvel"] = 4.2
    if any(k in folded_q for k in ("malulen emekli", "38968", "2021", "%60", "calisma gucu")):
        boosts["maluliyet_38968"] = 3.5
        boosts["maluliyet_38968_ek1"] = 3.5

    scored: List[Tuple[float, Dict[str, Any]]] = []
    for row in rows:
        hay = row["_folded"]
        score = 0.0
        matched = 0
        for tok in uniq_tokens:
            if tok in hay:
                matched += 1
                score += 2.2 if len(tok) >= 6 else 1.4
        if matched == 0:
            continue
        score += boosts.get(row.get("cat", ""), 0.0)
        if matched >= 2:
            score += matched * 0.6
        scored.append((score, row))

    scored.sort(key=lambda x: x[0], reverse=True)
    out: List[str] = []
    seen_ids = set()
    for _, row in scored[:top_k]:
        cid = row.get("id", "")
        if cid in seen_ids:
            continue
        seen_ids.add(cid)
        excerpt = row.get("text", "")[:720].replace("\n", " ")
        out.append(f"[Mevzuat {row.get('mevzuat_no')} | {row.get('section')}]: {excerpt}")
    return out


_SKILLS_INDEX_CACHE: List[Dict[str, Any]] | None = None
_SKILLS_LOCK = threading.Lock()
SKILLS_INDEX_FILE = Path(os.getenv("SYNAX_SKILLS_INDEX", "/opt/synax-llm/synax_skills_index.jsonl"))
_LOCAL_SKILLS_FALLBACK = Path(__file__).resolve().parent.parent.parent / "data" / "synax_skills_index.jsonl"


def _load_skills_index() -> List[Dict[str, Any]]:
    global _SKILLS_INDEX_CACHE
    with _SKILLS_LOCK:
        if _SKILLS_INDEX_CACHE is not None:
            return _SKILLS_INDEX_CACHE
        src = SKILLS_INDEX_FILE if SKILLS_INDEX_FILE.exists() else _LOCAL_SKILLS_FALLBACK
        rows: List[Dict[str, Any]] = []
        if src.exists():
            try:
                for ln in src.read_text(encoding="utf-8", errors="replace").splitlines():
                    ln = ln.strip()
                    if not ln:
                        continue
                    obj = json.loads(ln)
                    obj["_name_fold"] = _fold_tr(obj.get("name", "").replace("-", " "))
                    obj["_meta_fold"] = _fold_tr(
                        f"{obj.get('name', '')} {obj.get('cat_tr', '')} {obj.get('desc', '')} {obj.get('aliases', '')}"
                    )
                    obj["_play_fold"] = _fold_tr(obj.get("playbook", "")[:600])
                    rows.append(obj)
            except Exception:
                rows = []
        _SKILLS_INDEX_CACHE = rows
        return rows


def search_synax_skills(prompt_text: str, top_k: int = 3) -> List[str]:
    """Dynamic on-demand router across all 923 SYNAX BECERI_PAKETI playbooks (<5ms)."""
    if not prompt_text or len(prompt_text.strip()) < 4:
        return []
    folded_q = _fold_tr(prompt_text)
    tokens = [
        t for t in re.findall(r"[a-z0-9_-]{3,}", folded_q)
        if t not in _TR_STOPWORDS
    ]
    if not tokens:
        return []
    uniq = list(dict.fromkeys(tokens))[:14]
    rows = _load_skills_index()
    if not rows:
        return []

    scored: List[Tuple[float, Dict[str, Any]]] = []
    for row in rows:
        name_f = row["_name_fold"]
        meta_f = row["_meta_fold"]
        play_f = row["_play_fold"]
        sc = 0.0
        hits = 0
        # Exact skill name or slug mention gets huge priority
        raw_slug = row.get("name", "").lower()
        if raw_slug and len(raw_slug) >= 4 and (raw_slug in folded_q or name_f in folded_q):
            sc += 18.0
            hits += 2
        for tok in uniq:
            if tok in name_f:
                sc += 5.0
                hits += 1
            elif tok in meta_f:
                sc += 2.2 if len(tok) >= 5 else 1.3
                hits += 1
            elif tok in play_f:
                sc += 0.9
                hits += 1
        if hits >= 2 or sc >= 5.0:
            scored.append((sc, row))

    scored.sort(key=lambda x: x[0], reverse=True)
    out: List[str] = []
    for sc, row in scored[:top_k]:
        if sc < 4.5:
            continue
        pb = row.get("playbook", "")[:820].replace("\n", " ")
        out.append(f"[BECERİ: {row.get('name')} ({row.get('cat_tr')})]: {pb}")
    return out


def generate_sovereign_svg(title: str, subtitle: str = "", style: str = "card") -> str:
    """Zero-API, <15ms sovereign SVG visual generator in SYNAX brand palette."""
    t_esc = (title or "SYNAX AI").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")[:80]
    s_esc = (subtitle or "SYNAX Core 2.0 · Sovereign Visual Engine").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")[:120]
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 600" width="1080" height="600">'
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#F7F9FA"/><stop offset="100%" stop-color="#E3F2F2"/>'
        '</linearGradient></defs>'
        '<rect width="1080" height="600" rx="28" fill="url(#bg)"/>'
        '<circle cx="900" cy="140" r="180" fill="#087F83" opacity="0.08"/>'
        '<circle cx="160" cy="490" r="140" fill="#8EE2DB" opacity="0.16"/>'
        '<rect x="72" y="64" width="60" height="60" rx="16" fill="#18323D"/>'
        '<text x="102" y="103" text-anchor="middle" fill="#8EE2DB" font-family="Manrope,sans-serif" font-size="24" font-weight="800">SX</text>'
        '<text x="148" y="103" fill="#18323D" font-family="Manrope,sans-serif" font-size="28" font-weight="800">SYNAX AI</text>'
        f'<text x="72" y="295" fill="#18323D" font-family="Manrope,sans-serif" font-size="48" font-weight="800">{t_esc}</text>'
        f'<text x="72" y="352" fill="#697D86" font-family="DM Sans,sans-serif" font-size="24">{s_esc}</text>'
        '<rect x="72" y="476" width="290" height="48" rx="24" fill="#18323D"/>'
        '<text x="217" y="507" text-anchor="middle" fill="#8EE2DB" font-family="Manrope,sans-serif" font-size="18" font-weight="700">chat.synaxcode.com</text>'
        '</svg>'
    )

_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)
_rate_lock = threading.Lock()
_stats_lock = threading.Lock()
_started_at = time.time()
_latencies_ms: Deque[float] = deque(maxlen=200)
_stats: Dict[str, Any] = {
    "requests_total": 0,
    "requests_ok": 0,
    "requests_err": 0,
    "stream_requests": 0,
    "active_inflight": 0,
}


def generate_request_id() -> str:
    return f"req_{secrets.token_hex(8)}"


def _record_latency(ms: float) -> None:
    with _stats_lock:
        _latencies_ms.append(ms)


def _latency_summary() -> Dict[str, float]:
    with _stats_lock:
        vals = sorted(_latencies_ms)
    if not vals:
        return {"avg_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0}
    n = len(vals)
    return {
        "avg_ms": round(sum(vals) / n, 1),
        "p50_ms": round(vals[int(n * 0.50)], 1),
        "p95_ms": round(vals[min(n - 1, int(n * 0.95))], 1),
    }


def verify_bearer_token(auth_header: str, expected_key: str) -> bool:
    """Constant-time Bearer token verification. Fails closed if key is configured."""
    if not expected_key:
        return False
    if not auth_header or not auth_header.startswith("Bearer "):
        return False
    provided = auth_header[7:].strip()
    if not provided:
        return False
    return hmac.compare_digest(provided, expected_key)


def check_rate_limit(client_ip: str, now: float | None = None, limit: int = RATE_LIMIT_PER_MIN) -> bool:
    """Thread-safe sliding-window 60-second per-IP rate limiter."""
    t = time.time() if now is None else now
    with _rate_lock:
        bucket = _rate_buckets[client_ip]
        cutoff = t - 60.0
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(t)
        return True


def normalize_chat_payload(body: Dict[str, Any], default_model: str = DEFAULT_MODEL) -> Dict[str, Any]:
    """Sanitize and normalize OpenAI-compatible chat/completions payload (text + multimodal vision + 0-error math + calibration)."""
    messages = body.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("`messages` must be a non-empty list.")
    clean_msgs: List[Dict[str, Any]] = []
    last_user_text = ""
    for m in messages[-32:]:
        if not isinstance(m, dict):
            continue
        role = str(m.get("role", "")).strip()
        raw_content = m.get("content", "")
        if role not in ("system", "user", "assistant", "tool"):
            continue
        if role == "assistant" and isinstance(m.get("tool_calls"), list):
            msg_out: Dict[str, Any] = {"role": "assistant", "tool_calls": m["tool_calls"]}
            if raw_content is not None:
                msg_out["content"] = str(raw_content)
            clean_msgs.append(msg_out)
            continue
        if role == "tool":
            t_out: Dict[str, Any] = {"role": "tool", "content": str(raw_content or "")[:24000]}
            if m.get("tool_call_id"):
                t_out["tool_call_id"] = str(m["tool_call_id"])
            clean_msgs.append(t_out)
            continue
        if isinstance(raw_content, list):
            # Multimodal OpenAI content array (text + image_url base64)
            parts: List[Dict[str, Any]] = []
            for part in raw_content[:6]:
                if not isinstance(part, dict):
                    continue
                ptype = part.get("type")
                if ptype == "text" and str(part.get("text", "")).strip():
                    txt = str(part["text"]).strip()[:24000]
                    parts.append({"type": "text", "text": txt})
                    if role == "user":
                        last_user_text = txt
                elif ptype == "image_url" and isinstance(part.get("image_url"), dict):
                    url = str(part["image_url"].get("url", "")).strip()
                    if url.startswith("data:image/"):
                        parts.append({"type": "image_url", "image_url": {"url": url}})
            if parts:
                clean_msgs.append({"role": role, "content": parts})
        else:
            content = str(raw_content).strip()
            if content:
                if role == "system" and len(content) > 520:
                    content = content[:520]
                if role == "user":
                    last_user_text = content
                clean_msgs.append({"role": role, "content": content[:24000]})
    if not clean_msgs:
        raise ValueError("No valid messages provided.")

    # Inject 0-error verified calculation & self-calibrated memory hints when relevant
    aug_notes: List[str] = []
    verified_math = verify_math_in_prompt(last_user_text)
    if verified_math:
        aug_notes.append(f"[VERIFIED_CALCULATION: {verified_math}]")
    verified_balth = verify_balthazard_in_prompt(last_user_text)
    if verified_balth:
        aug_notes.append(f"[VERIFIED_BALTHAZARD: {verified_balth}]")
    cal_hints = load_calibrated_hints(last_user_text)
    if cal_hints:
        aug_notes.append("[CALIBRATED_KNOWLEDGE: " + " | ".join(cal_hints) + "]")
    mevzuat_hits = search_mevzuat_index(last_user_text, top_k=4)
    if mevzuat_hits:
        aug_notes.append(
            "[RESMİ MEVZUAT.GOV.TR KAYITLARI — DOĞRUDAN ALINTI (bu resmi maddeleri ve cetvelleri esas al, asla uydurma)]:\n"
            + "\n".join(mevzuat_hits)
        )
    skill_hits = search_synax_skills(last_user_text, top_k=3)
    if skill_hits:
        aug_notes.append(
            "[SYNAX_ACTIVE_SKILLS — 923 Becerilik Uzmanlık Kütüphanesinden Otomatik Aktive Edilen Protokoller]:\n"
            + "\n".join(skill_hits)
        )
    route_info = classify_task_intent(last_user_text)
    if route_info["domain"] != "general":
        aug_notes.append(f"[SYNAX_TASK_ROUTER: uzman_alani={route_info['domain']}]")
    syn_hits = recall_synaptic_context(last_user_text, top_k=3)
    if syn_hits:
        aug_notes.append(
            "[SYNAX_SYNAPTIC_MEMORY — Sıkıştırılmış İlişkisel Bellek]:\n"
            + "\n".join(syn_hits)
        )
    if aug_notes:
        clean_msgs.insert(0, {"role": "system", "content": "\n".join(aug_notes)})

    temp_raw = body.get("temperature", route_info["temperature"])
    try:
        temp = max(0.0, min(1.2, float(temp_raw)))
    except (TypeError, ValueError):
        temp = route_info["temperature"]

    max_tok_raw = body.get("max_tokens", route_info["max_tokens"])
    try:
        max_tokens = max(64, min(8192, int(max_tok_raw)))
    except (TypeError, ValueError):
        max_tokens = 4096

    req_model = str(body.get("model", "")).strip()
    if req_model in ("synax-strata-mini", "synax-core", "synax-3.0-omni"):
        model = "synax-strata-mini" if req_model == "synax-3.0-omni" else req_model
    else:
        model = default_model if (not req_model or req_model.startswith("synax")) else req_model

    out: Dict[str, Any] = {
        "model": model,
        "messages": clean_msgs,
        "temperature": temp,
        "max_tokens": max_tokens,
        "stream": bool(body.get("stream", False)),
    }
    if isinstance(body.get("tools"), list) and body["tools"]:
        out["tools"] = body["tools"]
        if body.get("tool_choice") is not None:
            out["tool_choice"] = body["tool_choice"]
    return out


def forward_to_backend(payload: Dict[str, Any], backend_url: str | None = None, timeout: int | None = None) -> Tuple[int, Dict[str, Any]]:
    """Forward normalized payload to local Ollama or vLLM OpenAI-compatible server."""
    target_url = BACKEND_URL if backend_url is None else backend_url
    req_timeout = BACKEND_TIMEOUT_SEC if timeout is None else timeout
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        target_url,
        data=raw,
        headers={"Content-Type": "application/json", "User-Agent": "SYNAX-Sovereign-Gateway/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=req_timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return resp.status, data
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        return e.code, {"error": {"message": f"Backend HTTP {e.code}: {err_body[:300]}"}}
    except Exception as e:
        return 503, {"error": {"message": f"Sovereign LLM backend unreachable: {e}"}}


class SynaxGatewayHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, obj: Dict[str, Any], req_id: str | None = None, extra_headers: Dict[str, str] | None = None) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        rid = req_id or generate_request_id()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Request-Id", rid)
        self.send_header("X-Synax-Gateway", "sovereign-2.0")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, status: int, text: str, content_type: str = "text/plain; version=0.0.4; charset=utf-8") -> None:
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _proxy_sse_stream(self, payload: Dict[str, Any], req_id: str) -> bool:
        """True end-to-end SSE streaming proxy to local Ollama/vLLM backend."""
        raw = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            BACKEND_URL,
            data=raw,
            headers={"Content-Type": "application/json", "User-Agent": "SYNAX-Sovereign-Gateway/2.0"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=BACKEND_TIMEOUT_SEC) as resp:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache, no-store")
                self.send_header("Connection", "close")
                self.send_header("X-Accel-Buffering", "no")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Request-Id", req_id)
                self.send_header("X-Synax-Gateway", "sovereign-2.0")
                self.end_headers()
                while True:
                    line = resp.readline()
                    if not line:
                        break
                    self.wfile.write(line)
                    self.wfile.flush()
                return True
        except Exception as e:
            self._send_json(503, {"error": {"message": f"Sovereign stream error: {e}"}}, req_id=req_id)
            return False

    def _client_ip(self) -> str:
        fwd = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        return fwd or (self.client_address[0] if self.client_address else "unknown")

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/healthz", "/health"):
            with _stats_lock:
                st = dict(_stats)
            self._send_json(200, {
                "status": "ok",
                "gateway": "sovereign-3.0",
                "engine": ENGINE,
                "model": DEFAULT_MODEL,
                "capabilities": ["140+_languages", "multimodal_vision", "sse_streaming", "zero_error_math_verifier", "self_calibration_memory", "synaptic_associative_memory", "svg_visual_gen"],
                "streaming": True,
                "uptime_sec": int(time.time() - _started_at),
                "auth_configured": bool(API_KEY),
                "stats": st,
                "latency": _latency_summary(),
            })
            return
        if path == "/metrics":
            if not verify_bearer_token(self.headers.get("Authorization", ""), API_KEY):
                self._send_json(401, {"error": {"message": "Unauthorized"}})
                return
            with _stats_lock:
                st = dict(_stats)
            lat = _latency_summary()
            prom = (
                "# TYPE synax_requests_total counter\n"
                f"synax_requests_total {st['requests_total']}\n"
                "# TYPE synax_requests_ok_total counter\n"
                f"synax_requests_ok_total {st['requests_ok']}\n"
                "# TYPE synax_requests_err_total counter\n"
                f"synax_requests_err_total {st['requests_err']}\n"
                "# TYPE synax_stream_requests_total counter\n"
                f"synax_stream_requests_total {st['stream_requests']}\n"
                "# TYPE synax_active_inflight gauge\n"
                f"synax_active_inflight {st['active_inflight']}\n"
                "# TYPE synax_latency_p50_ms gauge\n"
                f"synax_latency_p50_ms {lat['p50_ms']}\n"
                "# TYPE synax_latency_p95_ms gauge\n"
                f"synax_latency_p95_ms {lat['p95_ms']}\n"
                "# TYPE synax_uptime_seconds gauge\n"
                f"synax_uptime_seconds {int(time.time() - _started_at)}\n"
            )
            self._send_text(200, prom)
            return
        if path == "/v1/models":
            if not verify_bearer_token(self.headers.get("Authorization", ""), API_KEY):
                self._send_json(401, {"error": {"message": "Unauthorized"}})
                return
            self._send_json(200, {
                "object": "list",
                "data": [
                    {"id": DEFAULT_MODEL, "object": "model", "owned_by": "synax-sovereign"},
                    {"id": "synax-strata-mini", "object": "model", "owned_by": "synax-strata"},
                    {"id": "synax-3.0-omni", "object": "model", "owned_by": "synax-3.0"},
                ],
            })
            return
        if path == "/v1/memory/stats":
            if not verify_bearer_token(self.headers.get("Authorization", ""), API_KEY):
                self._send_json(401, {"error": {"message": "Unauthorized"}})
                return
            self._send_json(200, {"status": "ok", "memory": get_synaptic_memory().stats()})
            return
        self._send_json(404, {"error": {"message": "Not found"}})

    def do_POST(self) -> None:
        req_id = generate_request_id()
        path = self.path.split("?", 1)[0]
        if path not in ("/v1/chat/completions", "/v1/calibrate", "/v1/images/generate", "/v1/tts", "/v1/memory/encode", "/v1/memory/ingest", "/v1/memory/recall"):
            self._send_json(404, {"error": {"message": "Not found"}}, req_id=req_id)
            return

        if not verify_bearer_token(self.headers.get("Authorization", ""), API_KEY):
            self._send_json(401, {"error": {"message": "Invalid or missing Bearer token"}}, req_id=req_id)
            return

        if not check_rate_limit(self._client_ip()):
            self._send_json(429, {"error": {"message": "Rate limit exceeded"}}, req_id=req_id, extra_headers={"Retry-After": "60"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": {"message": "Invalid Content-Length"}}, req_id=req_id)
            return
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_json(413, {"error": {"message": "Payload too large or empty"}}, req_id=req_id)
            return

        if path == "/v1/calibrate":
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                topic = str(body.get("topic", "")).strip()
                rule = str(body.get("rule", "")).strip()
                if not topic or not rule:
                    raise ValueError("`topic` and `rule` are required.")
                saved = save_calibration_entry(topic, rule)
                self._send_json(200, {"status": "calibrated", "entry": saved}, req_id=req_id)
            except Exception as e:
                self._send_json(400, {"error": {"message": str(e)}}, req_id=req_id)
            return

        if path == "/v1/memory/encode":
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                eng = get_synaptic_memory()
                if isinstance(body.get("lines"), list) and body["lines"]:
                    res = eng.encode_sequence(
                        [str(x) for x in body["lines"]],
                        anchor_prefix=str(body.get("anchor_prefix", "Satır")).strip() or "Satır",
                    )
                    self._send_json(200, {"status": "encoded_sequence", **res}, req_id=req_id)
                else:
                    text = str(body.get("text", "")).strip()
                    if not text:
                        raise ValueError("`text` or `lines` is required.")
                    res = eng.encode(
                        text,
                        anchor=str(body.get("anchor", "")).strip(),
                        tags=body.get("tags") if isinstance(body.get("tags"), list) else None,
                        link_to=body.get("link_to") if isinstance(body.get("link_to"), list) else None,
                    )
                    self._send_json(200, {"status": "encoded", **res, "stats": eng.stats()}, req_id=req_id)
            except Exception as e:
                self._send_json(400, {"error": {"message": str(e)}}, req_id=req_id)
            return

        if path == "/v1/memory/ingest":
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                doc_text = str(body.get("text", "")).strip()
                if not doc_text:
                    raise ValueError("`text` is required.")
                res = get_synaptic_memory().encode_document(
                    doc_text,
                    title=str(body.get("title", "Belge")).strip() or "Belge",
                    chunk_size=max(120, min(1000, int(body.get("chunk_size", 360)))),
                    overlap=max(20, min(200, int(body.get("overlap", 60)))),
                    tags=body.get("tags") if isinstance(body.get("tags"), list) else None,
                )
                self._send_json(200, {"status": "ingested", **res}, req_id=req_id)
            except Exception as e:
                self._send_json(400, {"error": {"message": str(e)}}, req_id=req_id)
            return

        if path == "/v1/memory/recall":
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                query = str(body.get("query", "")).strip()
                if not query:
                    raise ValueError("`query` is required.")
                top_k = max(1, min(12, int(body.get("top_k", 4))))
                hops = max(0, min(2, int(body.get("hops", 1))))
                eng = get_synaptic_memory()
                hits = eng.recall(query, top_k=top_k, hops=hops)
                self._send_json(200, {"status": "ok", "hits": hits, "stats": eng.stats()}, req_id=req_id)
            except Exception as e:
                self._send_json(400, {"error": {"message": str(e)}}, req_id=req_id)
            return

        if path == "/v1/tts":
            try:
                import base64
                import shutil
                import subprocess
                import tempfile

                body = json.loads(self.rfile.read(length).decode("utf-8"))
                turns = body.get("turns")
                text = str(body.get("text", "")).strip()
                voice_pref = str(body.get("voice", "female")).lower()
                if not turns and not text:
                    raise ValueError("`text` or `turns` is required.")

                def _synth_edge_or_piper(txt: str, v_pref: str, out_mp3: str) -> str:
                    edge_bin = shutil.which("edge-tts")
                    edge_voice = "tr-TR-AhmetNeural" if v_pref == "male" else "tr-TR-EmelNeural"
                    if edge_bin:
                        res = subprocess.run(
                            [edge_bin, "--voice", edge_voice, "--text", txt, "--write-media", out_mp3],
                            capture_output=True,
                            timeout=20,
                        )
                        if res.returncode == 0 and os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
                            return edge_voice
                    piper_bin = shutil.which("piper") or "/opt/synax-media/piper/piper"
                    piper_model = os.environ.get("SYNAX_PIPER_MODEL", "/opt/synax-media/tr_TR-dfki-medium.onnx")
                    ffmpeg_bin = shutil.which("ffmpeg")
                    if os.path.exists(piper_bin) and os.path.exists(piper_model) and ffmpeg_bin:
                        wav_tmp = out_mp3 + ".wav"
                        p_res = subprocess.run(
                            [piper_bin, "--model", piper_model, "--output_file", wav_tmp],
                            input=txt.encode("utf-8"),
                            capture_output=True,
                            timeout=20,
                        )
                        if p_res.returncode == 0 and os.path.exists(wav_tmp):
                            subprocess.run(
                                [ffmpeg_bin, "-y", "-i", wav_tmp, "-codec:a", "libmp3lame", "-qscale:a", "3", out_mp3],
                                capture_output=True,
                                timeout=15,
                            )
                            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
                                return "Piper tr_TR-dfki-medium"
                    return ""

                with tempfile.TemporaryDirectory() as td:
                    final_mp3 = os.path.join(td, "out.mp3")
                    used_voice = "Neural Türkçe"
                    if isinstance(turns, list) and turns:
                        part_files = []
                        for idx, t in enumerate(turns[:10]):
                            t_txt = str((t or {}).get("text", "")).strip()
                            t_v = str((t or {}).get("voice", "female")).lower()
                            if not t_txt:
                                continue
                            part_path = os.path.join(td, f"p_{idx}.mp3")
                            uv = _synth_edge_or_piper(t_txt, t_v, part_path)
                            if uv:
                                part_files.append(part_path)
                                used_voice = "Neural Çoklu Ses"
                        ffmpeg_bin = shutil.which("ffmpeg")
                        if part_files and ffmpeg_bin:
                            list_file = os.path.join(td, "concat.txt")
                            with open(list_file, "w", encoding="utf-8") as lf:
                                for pf in part_files:
                                    lf.write(f"file '{pf}'\n")
                            subprocess.run(
                                [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", final_mp3],
                                capture_output=True,
                                timeout=20,
                            )
                    else:
                        used_voice = _synth_edge_or_piper(text, voice_pref, final_mp3)

                    if not os.path.exists(final_mp3) or os.path.getsize(final_mp3) < 500:
                        self._send_json(503, {"ok": False, "error": {"message": "TTS engine unavailable on host"}}, req_id=req_id)
                        return

                    with open(final_mp3, "rb") as af:
                        b64_audio = base64.b64encode(af.read()).decode("ascii")
                    est_words = len((text or " ".join(str(x.get("text", "")) for x in (turns or []))).split())
                    self._send_json(200, {
                        "ok": True,
                        "b64_audio": b64_audio,
                        "voice": used_voice,
                        "duration_sec": max(2, round(est_words / 2.4)),
                    }, req_id=req_id)
            except Exception as e:
                self._send_json(400, {"ok": False, "error": {"message": str(e)}}, req_id=req_id)
            return

        if path == "/v1/images/generate":
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                prompt_txt = str(body.get("prompt", "SYNAX AI"))
                # SYNAX Core 3.0 GPU Diffusion Bridge (Flux/SDXL local server when GPU is attached)
                if DIFFUSION_URL:
                    try:
                        dreq = urllib.request.Request(
                            DIFFUSION_URL,
                            data=json.dumps({"prompt": prompt_txt, "width": 1024, "height": 1024}).encode("utf-8"),
                            headers={"Content-Type": "application/json"},
                            method="POST",
                        )
                        with urllib.request.urlopen(dreq, timeout=45) as dresp:
                            ddata = json.loads(dresp.read().decode("utf-8"))
                            if ddata.get("b64_png"):
                                self._send_json(200, {"status": "ok", "format": "image/png", "b64_png": ddata["b64_png"], "engine": "sovereign-gpu-diffusion"}, req_id=req_id)
                                return
                    except Exception:
                        pass
                svg = generate_sovereign_svg(prompt_txt, str(body.get("subtitle", "")))
                self._send_json(200, {"status": "ok", "format": "image/svg+xml", "svg": svg, "engine": "sovereign-svg"}, req_id=req_id)
            except Exception as e:
                self._send_json(400, {"error": {"message": str(e)}}, req_id=req_id)
            return

        try:
            raw_body = self.rfile.read(length)
            body = json.loads(raw_body.decode("utf-8"))
            normalized = normalize_chat_payload(body)
        except Exception as e:
            self._send_json(400, {"error": {"message": str(e)}}, req_id=req_id)
            return

        t0 = time.time()
        with _stats_lock:
            _stats["requests_total"] += 1
            _stats["active_inflight"] += 1
            if normalized.get("stream"):
                _stats["stream_requests"] += 1
        try:
            if normalized.get("stream"):
                ok = self._proxy_sse_stream(normalized, req_id)
                with _stats_lock:
                    if ok:
                        _stats["requests_ok"] += 1
                    else:
                        _stats["requests_err"] += 1
                _record_latency((time.time() - t0) * 1000.0)
                return

            ckey = _cache_key_for(normalized)
            cached = _cache_get(ckey)
            if cached is not None:
                with _stats_lock:
                    _stats["requests_ok"] += 1
                _record_latency((time.time() - t0) * 1000.0)
                self._send_json(200, cached, req_id=req_id, extra_headers={"X-Synax-Cache": "HIT"})
                return

            code, result = forward_to_backend(normalized)
            if code == 200 and ckey:
                _cache_put(ckey, result)
            with _stats_lock:
                if code == 200:
                    _stats["requests_ok"] += 1
                else:
                    _stats["requests_err"] += 1
            _record_latency((time.time() - t0) * 1000.0)
            self._send_json(code, result, req_id=req_id, extra_headers={"X-Synax-Cache": "MISS"})
        finally:
            with _stats_lock:
                _stats["active_inflight"] = max(0, _stats["active_inflight"] - 1)


_cache_lock = threading.Lock()
_response_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}
CACHE_TTL_SEC = 900.0
CACHE_MAX_ITEMS = 256


def _cache_key_for(normalized: Dict[str, Any]) -> str:
    if normalized.get("stream"):
        return ""
    msgs = normalized.get("messages") or []
    # Never cache multimodal vision payloads
    for m in msgs:
        if isinstance(m.get("content"), list):
            return ""
    raw = json.dumps({"m": normalized.get("model"), "msgs": msgs, "t": round(float(normalized.get("temperature", 0.4)), 2)}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _cache_get(key: str) -> Optional[Dict[str, Any]]:
    if not key:
        return None
    now = time.time()
    with _cache_lock:
        entry = _response_cache.get(key)
        if not entry:
            return None
        ts, val = entry
        if now - ts > CACHE_TTL_SEC:
            _response_cache.pop(key, None)
            return None
        return val


def _cache_put(key: str, val: Dict[str, Any]) -> None:
    if not key:
        return
    with _cache_lock:
        if len(_response_cache) >= CACHE_MAX_ITEMS:
            oldest_k = min(_response_cache, key=lambda k: _response_cache[k][0])
            _response_cache.pop(oldest_k, None)
        _response_cache[key] = (time.time(), val)


def _warmup_model_async() -> None:
    """Keep synax-core permanently warm in RAM immediately on gateway boot."""
    def _run() -> None:
        time.sleep(1.0)
        try:
            payload = {"model": DEFAULT_MODEL, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1, "stream": False}
            forward_to_backend(payload)
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()


def main() -> None:
    if not API_KEY:
        raise SystemExit("ERROR: Set SYNAX_LLM_API_KEY before starting the Sovereign Gateway.")
    _warmup_model_async()
    srv = ThreadingHTTPServer((HOST, PORT), SynaxGatewayHandler)
    print(f"SYNAX Sovereign LLM Gateway listening on http://{HOST}:{PORT} (engine={ENGINE}, model={DEFAULT_MODEL})")
    srv.serve_forever()


if __name__ == "__main__":
    main()
