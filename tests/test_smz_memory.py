import base64, gzip, json, random, tempfile, time, zlib
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deploy" / "sovereign-llm"))
import synaptic_memory as S

with tempfile.TemporaryDirectory() as g:
    g = Path(g); e = S.SynapticMemoryEngine(g / "a.db")
    e.encode("Hasta kasık ağrısı ile geldi"); assert not e.encode("Hasta kaşık ağrısı ile geldi")["deduplicated"]
    r = random.Random(3); belge = "".join(r.choice(["DKA'da  sıvı ver.\n", "\tpotasyum 3.3 ", "şok ❤️ ", "a" * 500, "\r\n"]) for _ in range(400))
    d = e.encode_document(belge, "Ders")
    yer = e.db.execute("SELECT bas,son,belge FROM engram WHERE anchor LIKE 'Ders%' ORDER BY bas").fetchall()
    assert e._belge(yer[0][2]) == belge
    ilk = e.stats(); e.encode_document(belge, "Ders"); assert e.stats()["engrams"] == ilk["engrams"] and e.stats()["raw_bytes"] == ilk["raw_bytes"]
    for i in range(30): e.encode(f"genel zehirlenme notu {i}")
    e.encode("Parasetamol zehirlen-\nmesinde NAC verilir")
    h = e.recall("parasetamol zehirlenmesinde ne verilir", hops=0); assert "NAC" in h[0]["text"] and h[0]["score"] > 1
    ilk = e.stats(); e.db.close(); e = S.SynapticMemoryEngine(g / "a.db"); assert e.stats()["engrams"] == ilk["engrams"]
    for q in ('" OR *', "", "x", "NEAR(a b)"): e.recall(q)
    dolu = S.SynapticMemoryEngine(g / "b.db", max_engrams=1); dolu.encode("birinci bilgi")
    try: dolu.encode("ikinci bilgi")
    except ValueError: assert dolu.recall("birinci")[0]["text"] == "birinci bilgi"
    else: raise AssertionError("sınır aşıldı")
    try: dolu.encode_document("uzun belge " * 200)
    except ValueError: assert dolu.db.execute("SELECT count(*) FROM belge").fetchone()[0] == 1  # yarım belge kalmaz
    # eski biçimden aktarma; bozuk eski dosya olduğu gibi kalır
    eski = {"engrams": {i: {"payload_z": base64.b64encode(zlib.compress(t.encode())).decode(), "anchor": t[:5], "strength": 3.0, "recalls": 2} for i, t in (("x", "adrenalin dozu"), ("y", "atropin dozu"))}, "synapses": {"x": {"y": 1.5}, "y": {"x": 1.5}}}
    with gzip.open(g / "m.json.gz", "wt") as f: json.dump(eski, f)
    m = S.SynapticMemoryEngine(g / "m.json.gz"); assert m.stats()["synapses"] == 1 and m.recall("adrenalin")[0]["strength"] >= 3
    assert m.db.execute("SELECT max(w) FROM bag").fetchone()[0] < 2
    (g / "k.json.gz").write_bytes(b"xxxx")
    try: S.SynapticMemoryEngine(g / "k.json.gz")
    except OSError: assert (g / "k.json.gz").read_bytes() == b"xxxx" and not (g / "k.smz.db").exists()
    else: raise AssertionError("bozuk dosya sessizce geçti")
    t = time.perf_counter(); S._kelimeler("a-" + "\n" * 200_000); assert time.perf_counter() - t < 2  # karesel desen sunucuyu kilitlerdi
    assert S._kelimeler("ana-  \n\n  filaksi") == ["anafilaksi"]
    (g / "dosya").write_bytes(b"")  # klasör açılamıyorsa bellek yalnız RAM'de çalışır, sunucu durmaz
    y = S.SynapticMemoryEngine(g / "dosya" / "m.json.gz"); y.encode("adrenalin anafilakside ilk ilaçtır"); assert y.recall("adrenalin")
    a, b = [r.random() * 20 for _ in range(60)], [r.random() for _ in range(60)]
    assert all(abs(x - y * (1 + z)) < 1e-4 for x, y, z in zip(S.aktivasyon(a, b), a, b))
print("ÇEKİRDEK TESTLERİ GEÇTİ", "(SX)" if S._SX else "(yedek formül)")
