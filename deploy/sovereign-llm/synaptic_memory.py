#!/usr/bin/env python3
"""
SYNAX Synaptic Associative Memory Engine (`synaptic_memory.py`)
================================================================
Compact, deduplicated, zlib-compressed associative memory graph inspired by
biological synaptic indexing and spreading activation:
  - Content-addressable deduplication (identical concepts never stored twice)
  - zlib level-9 payload compression + gzipped persistent store
  - Sparse Turkish-aware token + stem indexing
  - Hebbian synaptic links (co-occurring & sequential memories strengthen edges)
  - Spreading-activation recall (1-hop associative retrieval)
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import json
import math
import os
import re
import threading
import time
import zlib
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

_TR_MAP = str.maketrans("çğıöşüÇĞIÖŞÜ", "cgiosuCGIOSU")
_STOPWORDS = frozenset({
    "ve", "ile", "bir", "bu", "su", "o", "da", "de", "ki", "mi", "mu", "ne",
    "icin", "gibi", "ama", "fakat", "ancak", "veya", "ya", "hem", "cok", "az",
    "en", "daha", "her", "tum", "butun", "olarak", "olan", "the", "and", "for",
    "with", "that", "this", "from", "into", "are", "was", "were", "have", "has",
})


def fold_tr(text: str) -> str:
    return text.translate(_TR_MAP).lower()


def extract_features(text: str) -> Set[str]:
    """Extract Turkish-folded word tokens and 5-char morphological stems."""
    folded = fold_tr(text)
    words = re.findall(r"[a-z0-9]{3,}", folded)
    feats: Set[str] = set()
    for w in words:
        if w in _STOPWORDS:
            continue
        feats.add(w)
        if len(w) >= 6:
            feats.add(w[:5])
    return feats


_VEC_DIM = 64


def compute_quantized_vector(text: str) -> str:
    """Compute a 64-dim L2-normalized feature-hashing vector quantized to int8 base64 (64 bytes)."""
    folded = fold_tr(text)
    words = [w for w in re.findall(r"[a-z0-9]{2,}", folded) if w not in _STOPWORDS]
    vec = [0.0] * _VEC_DIM
    if not words:
        return base64.b64encode(bytes([0] * _VEC_DIM)).decode("ascii")

    # Word unigrams, bigrams, and 3-char subwords for Turkish morphological resilience
    grams: List[Tuple[str, float]] = []
    for i, w in enumerate(words):
        grams.append((w, 1.4))
        if len(w) >= 4:
            for j in range(len(w) - 2):
                grams.append((w[j:j + 3], 0.55))
        if i + 1 < len(words):
            grams.append((f"{w}_{words[i + 1]}", 1.1))

    for g, weight in grams:
        digest = hashlib.blake2b(g.encode("utf-8"), digest_size=4).digest()
        idx = digest[0] & (_VEC_DIM - 1)
        sign = 1.0 if (digest[1] & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    q = bytes(int(max(-127, min(127, round((v / norm) * 127.0)))) & 0xFF for v in vec)
    return base64.b64encode(q).decode("ascii")


def vector_cosine_q8(b64_a: str, b64_b: str) -> float:
    """Cosine similarity between two int8-quantized 64-dim base64 vectors."""
    if not b64_a or not b64_b:
        return 0.0
    raw_a = base64.b64decode(b64_a.encode("ascii"))
    raw_b = base64.b64decode(b64_b.encode("ascii"))
    if len(raw_a) != _VEC_DIM or len(raw_b) != _VEC_DIM:
        return 0.0
    dot = 0
    na = 0
    nb = 0
    for ua, ub in zip(raw_a, raw_b):
        sa = ua - 256 if ua >= 128 else ua
        sb = ub - 256 if ub >= 128 else ub
        dot += sa * sb
        na += sa * sa
        nb += sb * sb
    if na == 0 or nb == 0:
        return 0.0
    return max(0.0, dot / (math.sqrt(na) * math.sqrt(nb)))


class SynapticMemoryEngine:
    """Thread-safe compressed associative memory graph."""

    def __init__(self, db_path: Path | str | None = None, max_engrams: int = 5000) -> None:
        default_path = os.environ.get("SYNAX_SYNAPTIC_DB", "/opt/synax-llm/synaptic_memory.json.gz")
        self.db_path = Path(db_path if db_path is not None else default_path)
        self.max_engrams = max(64, int(max_engrams))
        self._lock = threading.RLock()
        self.engrams: Dict[str, Dict[str, Any]] = {}
        self.synapses: Dict[str, Dict[str, float]] = defaultdict(dict)
        self.inverted: Dict[str, Set[str]] = defaultdict(set)
        self.total_recalls: int = 0
        self._load()

    def _load(self) -> None:
        with self._lock:
            if not self.db_path.exists():
                return
            try:
                with gzip.open(self.db_path, "rt", encoding="utf-8") as fh:
                    data = json.load(fh)
                self.engrams = data.get("engrams", {})
                raw_syn = data.get("synapses", {})
                self.synapses = defaultdict(dict, {k: dict(v) for k, v in raw_syn.items()})
                self.total_recalls = int(data.get("total_recalls", 0))
                self.inverted.clear()
                for eid, rec in self.engrams.items():
                    for tok in rec.get("tokens", []):
                        self.inverted[tok].add(eid)
            except Exception:
                self.engrams = {}
                self.synapses = defaultdict(dict)
                self.inverted = defaultdict(set)

    def _save(self) -> None:
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "version": 1,
                "total_recalls": self.total_recalls,
                "engrams": self.engrams,
                "synapses": {k: v for k, v in self.synapses.items() if v},
            }
            tmp_path = self.db_path.with_suffix(".tmp.gz")
            with gzip.open(tmp_path, "wt", encoding="utf-8", compresslevel=6) as fh:
                json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
            tmp_path.replace(self.db_path)
        except Exception:
            pass

    @staticmethod
    def _compress_text(text: str) -> Tuple[str, int, int]:
        raw = text.encode("utf-8")
        comp = zlib.compress(raw, level=9)
        b64 = base64.b64encode(comp).decode("ascii")
        return b64, len(raw), len(comp)

    @staticmethod
    def _decompress_text(b64: str) -> str:
        raw = zlib.decompress(base64.b64decode(b64.encode("ascii")))
        return raw.decode("utf-8", errors="replace")

    def _link_synapse(self, a: str, b: str, delta: float) -> None:
        if a == b or a not in self.engrams or b not in self.engrams:
            return
        cur = self.synapses[a].get(b, 0.0)
        new_w = min(5.0, round(cur + delta, 4))
        self.synapses[a][b] = new_w
        self.synapses[b][a] = new_w

    def encode(
        self,
        text: str,
        anchor: str = "",
        tags: Optional[List[str]] = None,
        link_to: Optional[List[str]] = None,
        auto_link: bool = True,
    ) -> Dict[str, Any]:
        """Store or reinforce a compressed engram and wire associative synapses."""
        clean = re.sub(r"\s+", " ", str(text or "")).strip()
        if not clean:
            raise ValueError("Engram text cannot be empty.")

        norm_key = fold_tr(clean)
        eid = hashlib.sha256(norm_key.encode("utf-8")).hexdigest()[:16]
        feats = extract_features(f"{anchor} {clean} {' '.join(tags or [])}")
        now = int(time.time())

        with self._lock:
            deduplicated = eid in self.engrams
            if deduplicated:
                rec = self.engrams[eid]
                rec["strength"] = min(10.0, round(float(rec.get("strength", 1.0)) + 0.35, 3))
                rec["last_seen"] = now
                if anchor and not rec.get("anchor"):
                    rec["anchor"] = anchor[:120]
                if tags:
                    existing_tags = set(rec.get("tags", []))
                    existing_tags.update(str(t).strip()[:40] for t in tags if str(t).strip())
                    rec["tags"] = sorted(existing_tags)[:12]
            else:
                b64, raw_len, comp_len = self._compress_text(clean)
                vec_q8 = compute_quantized_vector(f"{anchor} {clean}")
                self.engrams[eid] = {
                    "id": eid,
                    "anchor": anchor.strip()[:120],
                    "payload_z": b64,
                    "vec_q8": vec_q8,
                    "raw_bytes": raw_len,
                    "comp_bytes": comp_len,
                    "tokens": sorted(feats)[:48],
                    "tags": sorted({str(t).strip()[:40] for t in (tags or []) if str(t).strip()})[:12],
                    "strength": 1.0,
                    "recalls": 0,
                    "created_at": now,
                    "last_seen": now,
                }
                for tok in self.engrams[eid]["tokens"]:
                    self.inverted[tok].add(eid)

            linked_ids: List[str] = []
            if link_to:
                for target_id in link_to:
                    if target_id in self.engrams and target_id != eid:
                        self._link_synapse(eid, target_id, 0.8)
                        linked_ids.append(target_id)

            if auto_link and feats:
                candidates: Dict[str, float] = defaultdict(float)
                n_docs = max(1, len(self.engrams))
                for tok in feats:
                    posting = self.inverted.get(tok)
                    if not posting:
                        continue
                    idf = math.log(1.0 + n_docs / len(posting))
                    for other_id in posting:
                        if other_id != eid:
                            candidates[other_id] += idf
                for other_id, score in sorted(candidates.items(), key=lambda kv: kv[1], reverse=True)[:3]:
                    if score >= 0.8:
                        self._link_synapse(eid, other_id, min(1.0, round(score * 0.25, 4)))
                        linked_ids.append(other_id)

            if len(self.engrams) > self.max_engrams:
                self._consolidate_locked()

            self._save()
            rec = self.engrams[eid]
            return {
                "engram_id": eid,
                "deduplicated": deduplicated,
                "raw_bytes": rec["raw_bytes"],
                "compressed_bytes": rec["comp_bytes"],
                "strength": rec["strength"],
                "linked_ids": sorted(set(linked_ids)),
            }

    def encode_sequence(self, lines: List[str], anchor_prefix: str = "Satır") -> Dict[str, Any]:
        """Encode ordered lines (e.g. verses, rules, steps) with sequential synaptic chaining."""
        prev_id: Optional[str] = None
        results: List[Dict[str, Any]] = []
        for idx, line in enumerate(lines, start=1):
            txt = str(line or "").strip()
            if not txt:
                continue
            res = self.encode(
                txt,
                anchor=f"{anchor_prefix} {idx}",
                link_to=[prev_id] if prev_id else None,
                auto_link=True,
            )
            prev_id = res["engram_id"]
            results.append(res)
        return {
            "count": len(results),
            "engram_ids": [r["engram_id"] for r in results],
            "stats": self.stats(),
        }

    def encode_document(
        self,
        text: str,
        title: str = "Belge",
        chunk_size: int = 360,
        overlap: int = 60,
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Chunk a long document into overlapping compressed RAG engrams linked sequentially."""
        clean = re.sub(r"\s+", " ", str(text or "")).strip()
        if not clean:
            raise ValueError("Document text cannot be empty.")
        step = max(80, chunk_size - overlap)
        chunks: List[str] = []
        pos = 0
        while pos < len(clean):
            chunks.append(clean[pos:pos + chunk_size].strip())
            if pos + chunk_size >= len(clean):
                break
            pos += step
        prev_id: Optional[str] = None
        ids: List[str] = []
        for idx, ch in enumerate(chunks, start=1):
            res = self.encode(
                ch,
                anchor=f"{title.strip()[:80]} #{idx}",
                tags=tags,
                link_to=[prev_id] if prev_id else None,
                auto_link=True,
            )
            prev_id = res["engram_id"]
            ids.append(res["engram_id"])
        return {"chunks": len(ids), "engram_ids": ids, "stats": self.stats()}

    def recall(self, query: str, top_k: int = 4, hops: int = 1) -> List[Dict[str, Any]]:
        """Hybrid Vector-RAG + Sparse IDF + Spreading-Activation recall over compressed engrams."""
        feats = extract_features(query)
        q_vec = compute_quantized_vector(query)
        if not feats and not query.strip():
            return []

        with self._lock:
            if not self.engrams:
                return []
            n_docs = len(self.engrams)
            sparse_scores: Dict[str, float] = defaultdict(float)
            for tok in feats:
                posting = self.inverted.get(tok)
                if not posting:
                    continue
                idf = math.log(1.0 + n_docs / len(posting))
                for eid in posting:
                    sparse_scores[eid] += idf

            # Hybrid fusion: sparse BM25/IDF + dense 64-dim quantized cosine similarity
            activation: Dict[str, float] = {}
            for eid, rec in self.engrams.items():
                sp = sparse_scores.get(eid, 0.0)
                vec_sim = vector_cosine_q8(q_vec, rec.get("vec_q8", "")) if rec.get("vec_q8") else 0.0
                if sp <= 0.0 and vec_sim < 0.22:
                    continue
                hybrid = sp + (vec_sim * 2.4)
                strength = float(rec.get("strength", 1.0))
                activation[eid] = hybrid * min(2.0, 0.85 + 0.15 * math.log1p(strength))

            if not activation:
                return []

            # Spreading activation across synaptic links
            if hops >= 1:
                seeds = sorted(activation.items(), key=lambda kv: kv[1], reverse=True)[:max(2, top_k)]
                for seed_id, seed_act in seeds:
                    for nbr_id, weight in self.synapses.get(seed_id, {}).items():
                        if nbr_id in self.engrams:
                            activation[nbr_id] = activation.get(nbr_id, 0.0) + seed_act * min(1.0, weight) * 0.55

            ranked = sorted(activation.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
            now = int(time.time())
            results: List[Dict[str, Any]] = []
            for eid, score in ranked:
                rec = self.engrams[eid]
                rec["recalls"] = int(rec.get("recalls", 0)) + 1
                rec["strength"] = min(10.0, round(float(rec.get("strength", 1.0)) + 0.15, 3))
                rec["last_seen"] = now
                self.total_recalls += 1
                results.append({
                    "engram_id": eid,
                    "anchor": rec.get("anchor", ""),
                    "text": self._decompress_text(rec["payload_z"]),
                    "score": round(score, 4),
                    "strength": rec["strength"],
                    "recalls": rec["recalls"],
                    "links": sorted(self.synapses.get(eid, {}).keys())[:5],
                })

            # Co-recall Hebbian wiring between top results
            if len(ranked) >= 2:
                top_ids = [eid for eid, _ in ranked[:3]]
                for i in range(len(top_ids)):
                    for j in range(i + 1, len(top_ids)):
                        self._link_synapse(top_ids[i], top_ids[j], 0.2)

            self._save()
            return results

    def _consolidate_locked(self) -> None:
        """Prune lowest-strength, oldest engrams to stay within bounded footprint."""
        if len(self.engrams) <= self.max_engrams:
            return
        victims = sorted(
            self.engrams.items(),
            key=lambda kv: (float(kv[1].get("strength", 1.0)), int(kv[1].get("last_seen", 0))),
        )
        to_remove = len(self.engrams) - self.max_engrams
        for eid, rec in victims[:to_remove]:
            for tok in rec.get("tokens", []):
                if tok in self.inverted:
                    self.inverted[tok].discard(eid)
                    if not self.inverted[tok]:
                        del self.inverted[tok]
            for nbr_id in list(self.synapses.get(eid, {}).keys()):
                self.synapses[nbr_id].pop(eid, None)
            self.synapses.pop(eid, None)
            self.engrams.pop(eid, None)

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            raw_bytes = sum(int(r.get("raw_bytes", 0)) for r in self.engrams.values())
            comp_bytes = sum(int(r.get("comp_bytes", 0)) for r in self.engrams.values())
            syn_count = sum(len(v) for v in self.synapses.values()) // 2
            saved_pct = round((1.0 - (comp_bytes / raw_bytes)) * 100.0, 2) if raw_bytes > 0 else 0.0
            disk_bytes = self.db_path.stat().st_size if self.db_path.exists() else 0
            return {
                "engrams": len(self.engrams),
                "synapses": syn_count,
                "raw_bytes": raw_bytes,
                "compressed_bytes": comp_bytes,
                "disk_bytes": disk_bytes,
                "space_saved_pct": saved_pct,
                "total_recalls": self.total_recalls,
            }
