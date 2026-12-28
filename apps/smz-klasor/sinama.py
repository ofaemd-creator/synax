"""Depo sınaması: python sinama.py SMZ_MOTORU [Mac'te yazılmış kasa]"""
import hashlib, json, os, random, subprocess, sys, tempfile, uuid
from pathlib import Path
from depo import ISARET, WIN, Depo, Hata

# Motor her sistemde bayt bayt aynı arşivi üretmeli
MOTOR_OZETI = "ef7c1097099289e0b8777689b9cdfb92aee1a819b8f301b772c0607d1bddfa5d"
METIN = "Şok, dokuların yetersiz perfüzyonudur; önce sıvı verilir.\n" * 200


def patlar(ne, f):
    try: f()
    except Hata: return
    sys.exit(f"BAŞARISIZ (hata beklenirdi): {ne}")


def agac(k: Path): return {str(p.relative_to(k)): p.read_bytes() if p.is_file() else None for p in k.rglob("*")}


smz = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as g_:
    g = Path(g_); d = g / "Ders Notları"; (d / "alt/boş").mkdir(parents=True); kok = g / "kasa"
    (d / "şok.txt").write_bytes(METIN.encode()); (d / "alt/rastgele.bin").write_bytes(random.randbytes(9000))
    (d / "alt/tekrar.bin").write_bytes(b"\7\xff" * 1_000_000); (d / "sıfır").write_bytes(b"")
    if WIN: Path(f"{d / 'şok.txt'}:{ISARET}").write_bytes(b"[ZoneTransfer]\r\nZoneId=3\r\n")
    else: (d / "bağ").symlink_to("şok.txt"); (d / "sıfır").chmod(0o755)

    os.utime(d / "şok.txt", (1_600_000_000,) * 2)
    (g / "v").write_bytes(METIN.encode()); subprocess.run([str(smz), "paketle", "a", "v"], cwd=g, check=True, stdout=subprocess.DEVNULL)
    ozet = hashlib.sha256((g / "a").read_bytes()).hexdigest(); assert ozet == MOTOR_OZETI, f"motor çıktısı farklı: {ozet}"

    s = Depo(kok, smz); patlar("ikinci açılış", lambda: Depo(kok, smz))
    s.ekle(d); s.ekle(d / "şok.txt", "Ders Notları"); patlar("kendi içine", lambda: s.ekle(g))
    s.kapat(); yarim = kok / "veri" / str(uuid.uuid4()); yarim.write_bytes(b"x"); s = Depo(kok, smz); assert not yarim.exists()
    y = {k.ad: k for k in s.kayitlar}
    assert [y[a].yontem for a in ("şok.txt", "rastgele.bin", "tekrar.bin")] == ["smz", "ham", "lzma"], s.kayitlar
    s.sil(["Ders Notları/şok 2.txt"]); c = g / "çıktı"; s.cikar("Ders Notları", c); assert agac(c) == agac(d)
    assert (c / "şok.txt").stat().st_mtime == 1_600_000_000
    if WIN: assert b"ZoneId=3" in Path(f"{c / 'şok.txt'}:{ISARET}").read_bytes()
    else:
        assert (c / "bağ").is_symlink() and os.access(c / "sıfır", os.X_OK)
        for p in (kok, kok / "veri", kok / "icerik.json", kok / "kilit", kok / "veri" / y["şok.txt"].id): assert not p.stat().st_mode & 0o077, p
    s.zip_ver(["Ders Notları"], g / "Paylaş.zip"); assert not WIN or b"ZoneId=3" in Path(f"{g / 'Paylaş.zip'}:{ISARET}").read_bytes(); s.zip_al(g / "Paylaş.zip"); s.cikar("Paylaş/Ders Notları", g / "zipten")
    z = agac(g / "zipten"); a = agac(d); a.pop("bağ", 0); z.pop("bağ", 0); assert z == a; assert not WIN or Path(f"{g / 'zipten/alt/tekrar.bin'}:{ISARET}").read_bytes().count(b"ZoneId=3"); s.sil(["Paylaş"]); (g / "x.zip").write_bytes(b"zip degil"); patlar("bozuk ZIP", lambda: s.zip_al(g / "x.zip"))
    patlar("üzerine yazma", lambda: s.cikar("Ders Notları", c))
    t = s.bul("Ders Notları/alt/tekrar.bin"); t.boy = 1000; patlar("bomba", lambda: s._oku(t, None))
    if not WIN: (g / "bagli").mkdir(); (g / "bagli/veri").symlink_to(d); patlar("bağ olan veri", lambda: Depo(g / "bagli", smz)); (g / "bagli/veri").unlink(); (g / "bagli/icerik.json").symlink_to(d / "şok.txt"); patlar("bağ olan liste", lambda: Depo(g / "bagli", smz)); assert (d / "şok.txt").read_bytes() == METIN.encode()
    b = kok / "veri" / y["rastgele.bin"].id; v = bytearray(b.read_bytes()); v[5] ^= 1; b.write_bytes(v)
    patlar("bozuk parça", lambda: s.cikar("Ders Notları/alt/rastgele.bin", g / "z")); assert not (g / "z").exists() and not list(g.glob(".smz-*"))
    s.kapat(); j = kok / "icerik.json"; liste = json.loads(j.read_text("utf-8")); liste[0]["id"] = "../x"; j.write_text(json.dumps(liste))
    patlar("kaçan kimlik", lambda: Depo(kok, smz))
    liste[0]["id"] = str(uuid.uuid4()); kotu = json.loads(json.dumps(liste)); kotu[0]["yol"] = "../../x"; j.write_text(json.dumps(kotu)); patlar("kaçan yol", lambda: Depo(kok, smz)); liste[-1]["boy"] = float("nan"); j.write_text(json.dumps(liste)); patlar("NaN boyut", lambda: Depo(kok, smz))
    j.write_text("bozuk"); patlar("bozuk liste", lambda: Depo(kok, smz))
    j.unlink(); patlar("kayıp liste", lambda: Depo(kok, smz)); assert b.exists()
print("DEPO TESTLERİ GEÇTİ")
