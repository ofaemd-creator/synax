"""SynaxMagicZIP hafıza çekirdeği: SynapticMemoryEngine ile aynı arayüz, kayıpsız ve kalıcı.

- Belge bir kez, bütün olarak sıkıştırılır; parçalar yalnız başlangıç/bitiş konumudur (örtüşme yer tutmaz).
- Metin harfi harfine saklanır; yalnız birebir aynı metin tekilleştirilir (kasık != kaşık).
- SQLite: her ekleme tek işlem, yarıda kesilirse eski hâl korunur. Hiçbir kayıt kendiliğinden silinmez.
- Aktivasyon formülü aktivasyon.sx'tedir. Yalnız standart kütüphane kullanır.
"""
from __future__ import annotations

import base64, ctypes, functools, gzip, hashlib, json, lzma, math, os, re, sqlite3, sys, threading, time, unicodedata, zlib
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

_DUR = frozenset("ve ile bir bu su da de ki mi mu ne icin gibi ama fakat ancak veya ya hem cok az en daha her tum butun "
                 "olarak olan nedir nasil hangi kac the and for with that this from into are was were have has".split())
_ADAY = 60


def fold_tr(text: str) -> str:
    duz = unicodedata.normalize("NFKD", text.replace("ı", "i").replace("İ", "i"))
    return "".join(c for c in duz if not unicodedata.combining(c)).lower()


def _kelimeler(text: str) -> List[str]:
    text = re.sub(r"(?<=\w)-[^\S\n]*\n\s*(?=\w)", "", text)  # satır sonunda bölünmüş kelime
    return [w for w in re.findall(r"[a-z0-9]{2,}", fold_tr(text)) if w not in _DUR]


def _terimler(text: str) -> List[str]:
    """Kelimeler ve 5 harflik kökleri; kökün sonundaki x onu tam kelimeden ayırır."""
    ks = _kelimeler(text)
    return ks + [w[:5] + "x" for w in ks if len(w) >= 5]


def _uclu(text: str) -> set:
    return {w[i:i + 3] for w in _kelimeler(text) for i in range(max(1, len(w) - 2))}


def _sx_yukle():
    yol = Path(__file__).with_name("aktivasyon" + (".dylib" if sys.platform == "darwin" else ".so"))
    if not yol.exists(): return None
    f = ctypes.CDLL(str(yol)).synax_kernel
    f.argtypes, f.restype = [ctypes.POINTER(ctypes.c_float)] * 3 + [ctypes.c_size_t], None
    return f


_SX = _sx_yukle()


def aktivasyon(seyrek: List[float], benzerlik: List[float]) -> List[float]:
    if _SX is None:  # derlenmiş çekirdek yoksa aktivasyon.sx'in aynısı
        return [min(100000.0, max(0.0, s * (1.0 + b))) for s, b in zip(seyrek, benzerlik)]
    n = len(seyrek); T = ctypes.c_float * n; o = T()
    _SX(T(*seyrek), T(*benzerlik), o, n)
    return list(o)


def _sik(ham: bytes) -> bytes:
    return min(b"Z" + zlib.compress(ham, 9), b"X" + lzma.compress(ham, preset=9 | lzma.PRESET_EXTREME), key=len)


def _ac(v: bytes) -> bytes:
    return zlib.decompress(v[1:]) if v[:1] == b"Z" else lzma.decompress(v[1:])


class SynapticMemoryEngine:
    def __init__(self, db_path: Path | str | None = None, max_engrams: int = 200_000) -> None:
        verilen = Path(db_path or os.environ.get("SYNAX_SYNAPTIC_DB", "/opt/synax-llm/synaptic_memory.json.gz"))
        self.db_path = verilen.with_name(verilen.name.removesuffix(".gz").removesuffix(".json") + ".smz.db") if verilen.suffix == ".gz" else verilen
        self.max_engrams, self._lock = max_engrams, threading.RLock()
        yeni, yer = not self.db_path.exists(), str(self.db_path)
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            if yeni and not os.access(self.db_path.parent, os.W_OK): raise PermissionError(self.db_path.parent)
        except OSError as h:  # sunucu sohbeti sürdürsün, ama kalıcılığın olmadığı görünsün
            print(f"UYARI: bellek diske yazılamıyor, yeniden başlatınca silinecek: {h}", file=sys.stderr); yer = ":memory:"
        self.db = sqlite3.connect(yer, check_same_thread=False)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS belge(no INTEGER PRIMARY KEY, ozet BLOB UNIQUE, veri BLOB, ham INT);
            CREATE TABLE IF NOT EXISTS engram(no INTEGER PRIMARY KEY, id TEXT UNIQUE, belge INT, bas INT, son INT,
              anchor TEXT, tags TEXT, strength REAL DEFAULT 1, recalls INT DEFAULT 0, last_seen INT);
            CREATE TABLE IF NOT EXISTS bag(a INT, b INT, w REAL, PRIMARY KEY(a, b)) WITHOUT ROWID;
            CREATE VIRTUAL TABLE IF NOT EXISTS arama USING fts5(t, content='');  -- detail kısılırsa bm25 hep 0 döner""")
        self._belge = functools.lru_cache(16)(self._belge_oku)
        if yeni and verilen != self.db_path and verilen.exists():
            try:
                with self.db: self._eskiyi_aktar(verilen)
            except Exception:
                self.db.close(); self.db_path.unlink(missing_ok=True); raise  # eski dosyaya hiç dokunulmaz

    def _eskiyi_aktar(self, yol: Path) -> None:
        with gzip.open(yol, "rt", encoding="utf-8") as f: v = json.load(f)
        no = {}
        for eid, r in v["engrams"].items():
            metin = zlib.decompress(base64.b64decode(r["payload_z"])).decode()
            no[eid] = self._ekle(metin, r.get("anchor", ""), r.get("tags"))[0]
            self.db.execute("UPDATE engram SET strength=?, recalls=? WHERE no=?", (r.get("strength", 1), r.get("recalls", 0), no[eid]))
        for a, komsu in v.get("synapses", {}).items():
            for b, w in komsu.items():
                if a in no and b in no: self._bagla(no[a], no[b], w, ayarla=True)

    def _belge_oku(self, no: int) -> str:
        return _ac(self.db.execute("SELECT veri FROM belge WHERE no=?", (no,)).fetchone()[0]).decode()

    def _belge_yaz(self, metin: str) -> int:
        ham = metin.encode(); ozet = hashlib.sha256(ham).digest()
        r = self.db.execute("SELECT no FROM belge WHERE ozet=?", (ozet,)).fetchone()
        return r[0] if r else self.db.execute("INSERT INTO belge(ozet,veri,ham) VALUES(?,?,?)", (ozet, _sik(ham), len(ham))).lastrowid

    def _ekle(self, metin, anchor="", tags=None, yer=None):
        """(satır no, tekrar mı) döndürür. yer=(belge, bas, son) ise metin o belgenin dilimidir."""
        etiket = [str(t).strip()[:40] for t in tags or [] if str(t).strip()]
        eid = hashlib.sha256(metin.encode()).hexdigest()[:16]; simdi = int(time.time())
        r = self.db.execute("SELECT no, anchor, tags FROM engram WHERE id=?", (eid,)).fetchone()
        if r:
            self.db.execute("UPDATE engram SET strength=min(10, strength+0.35), last_seen=?, anchor=?, tags=? WHERE no=?",
                            (simdi, r[1] or anchor.strip()[:120], json.dumps(sorted({*json.loads(r[2]), *etiket})[:12]), r[0]))
            return r[0], True
        if self.db.execute("SELECT count(*) FROM engram").fetchone()[0] >= self.max_engrams:
            raise ValueError(f"Hafıza sınırı doldu ({self.max_engrams} kayıt); hiçbir kayıt silinmedi.")
        yer = yer or (self._belge_yaz(metin), 0, len(metin))
        no = self.db.execute("INSERT INTO engram(id,belge,bas,son,anchor,tags,last_seen) VALUES(?,?,?,?,?,?,?)",
                             (eid, *yer, anchor.strip()[:120], json.dumps(sorted(set(etiket))[:12]), simdi)).lastrowid
        self.db.execute("INSERT INTO arama(rowid,t) VALUES(?,?)", (no, " ".join(_terimler(f"{anchor} {metin} {' '.join(etiket)}"))))
        return no, False

    def _bagla(self, a, b, w, ayarla=False):
        if a == b: return
        for x, y in ((a, b), (b, a)):
            self.db.execute("INSERT INTO bag VALUES(?,?,?) ON CONFLICT(a,b) DO UPDATE SET w=min(5, " + ("0" if ayarla else "w") + "+excluded.w)", (x, y, w))

    def _aday(self, sorgu: str, n: int):
        t = list(dict.fromkeys(_terimler(sorgu)))[:64]
        if not t: return []
        return self.db.execute("SELECT rowid, -bm25(arama) FROM arama WHERE arama MATCH ? ORDER BY bm25(arama) LIMIT ?",
                               (" OR ".join(f'"{x}"' for x in t), n)).fetchall()

    def encode(self, text: str, anchor: str = "", tags: Optional[List[str]] = None,
               link_to: Optional[List[str]] = None, auto_link: bool = True) -> Dict[str, Any]:
        metin = str(text or "").strip()
        if not metin: raise ValueError("Engram text cannot be empty.")
        with self._lock, self.db:
            no, tekrar = self._ekle(metin, anchor, tags); bagli = []
            for hedef in link_to or []:
                r = self.db.execute("SELECT no FROM engram WHERE id=?", (hedef,)).fetchone()
                if r and r[0] != no: self._bagla(no, r[0], 0.8); bagli.append(r[0])
            if auto_link and not tekrar:
                for d, _ in self._aday(metin, 4):
                    if d != no: self._bagla(no, d, 0.3); bagli.append(d)
            eid, guc, ham, sik = self.db.execute("SELECT id, strength, b.ham, length(b.veri) FROM engram e JOIN belge b ON b.no=e.belge WHERE e.no=?", (no,)).fetchone()
            kim = [self.db.execute("SELECT id FROM engram WHERE no=?", (x,)).fetchone()[0] for x in set(bagli)]
        return {"engram_id": eid, "deduplicated": tekrar, "raw_bytes": ham, "compressed_bytes": sik,
                "strength": round(guc, 3), "linked_ids": sorted(kim)}

    def encode_sequence(self, lines: List[str], anchor_prefix: str = "Satır") -> Dict[str, Any]:
        ids: List[str] = []
        with self._lock:
            for i, s in enumerate(lines, 1):
                if str(s or "").strip():
                    ids.append(self.encode(s, anchor=f"{anchor_prefix} {i}", link_to=ids[-1:])["engram_id"])
        return {"count": len(ids), "engram_ids": ids, "stats": self.stats()}

    def encode_document(self, text: str, title: str = "Belge", chunk_size: int = 360, overlap: int = 60,
                        tags: Optional[List[str]] = None) -> Dict[str, Any]:
        metin = str(text or "")
        if not metin.strip(): raise ValueError("Document text cannot be empty.")
        overlap = min(overlap, chunk_size // 2); ids, onceki, bas = [], None, 0
        with self._lock, self.db:
            belge = self._belge_yaz(metin)
            while bas < len(metin):
                son = min(len(metin), bas + chunk_size)
                if son < len(metin):  # kelimeyi ortadan bölme
                    m = re.search(r"\s\S*$", metin[bas + chunk_size // 2:son])
                    if m: son = bas + chunk_size // 2 + m.start() + 1
                dilim = metin[bas:son]
                if dilim.strip():
                    no, _ = self._ekle(dilim, f"{title.strip()[:80]} #{len(ids) + 1}", tags, (belge, bas, son))
                    if onceki: self._bagla(onceki, no, 0.8)
                    onceki = no; ids.append(self.db.execute("SELECT id FROM engram WHERE no=?", (no,)).fetchone()[0])
                if son == len(metin): break
                m = re.search(r"\s\S", metin[son - overlap:son]); bas = son - overlap + m.start() + 1 if m else son
        return {"chunks": len(ids), "engram_ids": ids, "stats": self.stats()}

    def recall(self, query: str, top_k: int = 4, hops: int = 1) -> List[Dict[str, Any]]:
        with self._lock, self.db:
            aday = self._aday(query, _ADAY)
            if not aday: return []
            soru = _uclu(query); nolar = [n for n, _ in aday]; kayit = {n: self._kayit(n) for n in nolar}
            ben = [len(soru & u) / len(soru) if soru else 0.0 for u in (_uclu(kayit[n]["metin"]) for n in nolar)]
            puan = Counter({n: a * (0.9 + 0.1 * math.log1p(kayit[n]["strength"]))
                            for n, a in zip(nolar, aktivasyon([s for _, s in aday], ben))})
            if hops >= 1 and top_k > 1:
                # En iyi eşleşmenin güçlü komşusu son sıraya gelir; doğrudan eşleşmeleri itmez.
                ilk = [n for n, _ in puan.most_common(top_k)]
                kom = self.db.execute("SELECT b, w FROM bag WHERE a=? ORDER BY w DESC, b LIMIT 8", (ilk[0],)).fetchall()
                kom = [(b, w) for b, w in kom if b not in ilk]
                if kom:
                    sira = ilk[:top_k - 1] + [kom[0][0]]
                    puan[kom[0][0]] = min(puan[sira[-2]], puan[ilk[0]] * min(1.0, kom[0][1]) * 0.55)
                else: sira = ilk
            else: sira = [n for n, _ in puan.most_common(top_k)]
            simdi = int(time.time()); sonuc = []
            for n in sira:
                self.db.execute("UPDATE engram SET recalls=recalls+1, strength=min(10, strength+0.15), last_seen=? WHERE no=?", (simdi, n))
                k = self._kayit(n)
                bag = self.db.execute("SELECT id FROM bag JOIN engram ON no=b WHERE a=? ORDER BY w DESC LIMIT 5", (n,)).fetchall()
                sonuc.append({"engram_id": k["id"], "anchor": k["anchor"], "text": k["metin"], "score": round(puan[n], 4),
                              "strength": round(k["strength"], 3), "recalls": k["recalls"], "links": sorted(x[0] for x in bag)})
            for i, a in enumerate(sira[:3]):
                for b in sira[i + 1:3]: self._bagla(a, b, 0.2)
            return sonuc

    def _kayit(self, no: int) -> Dict[str, Any]:
        i, b, s, e, anchor, guc, rec = self.db.execute("SELECT id,belge,bas,son,anchor,strength,recalls FROM engram WHERE no=?", (no,)).fetchone()
        return {"id": i, "anchor": anchor, "strength": guc, "recalls": rec, "metin": self._belge(b)[s:e]}

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            t = lambda q: self.db.execute(q).fetchone()[0] or 0
            ham, sik = t("SELECT sum(ham) FROM belge"), t("SELECT sum(length(veri)) FROM belge")
            return {"engrams": t("SELECT count(*) FROM engram"), "synapses": t("SELECT count(*)/2 FROM bag"),
                    "raw_bytes": ham, "compressed_bytes": sik, "disk_bytes": t("PRAGMA page_count") * t("PRAGMA page_size"),
                    "space_saved_pct": round((1 - sik / ham) * 100, 2) if ham else 0.0, "total_recalls": t("SELECT sum(recalls) FROM engram")}
