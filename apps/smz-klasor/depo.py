"""Synax SMZ App deposu (Windows ve Linux). Depo.swift ile aynı kasa biçimi: icerik.json + veri/<kimlik>."""
from __future__ import annotations
import base64, hashlib, json, lzma, os, re, shutil, stat, subprocess, tempfile, time, uuid, zipfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path

WIN = os.name == "nt"
APPLE = 978307200  # Swift tarihleri 2001'den sayar
ISARET = "Zone.Identifier"  # Windows'un "internetten indi" işareti
PARCA = 1 << 20
KIMLIK = re.compile(r"[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}")


class Hata(Exception): pass


@dataclass
class Kayit:
    yol: str
    tur: str = "dosya"  # klasor, dosya, paket, bag
    id: str = field(default_factory=lambda: str(uuid.uuid4()).upper())
    boy: int = 0
    saklanan: int = 0
    yontem: str = "yok"  # yok, ham, lzma, smz, aa
    ozet: str = ""
    izin: int = 0o644
    tarih: float = 0.0
    ekler: dict = field(default_factory=dict)
    hedef: str = ""

    @property
    def ad(self) -> str: return self.yol.rpartition("/")[2]
    @property
    def ust(self) -> str: return self.yol.rpartition("/")[0]


class Depo:
    def __init__(self, kok: Path, smz: Path):
        self.kok, self.smz, self.kayitlar = Path(kok), Path(smz).resolve(), []
        self.dizin, self.veri = self.kok / "icerik.json", self.kok / "veri"
        if not WIN: os.umask(0o077)
        self.veri.mkdir(parents=True, exist_ok=True)
        for a in (self.veri, self.dizin, self.kok / "kilit"):  # yazma ve temizlik başka yere yönelmesin
            if a.is_symlink() or a.is_junction(): raise Hata(f"Kasadaki “{a.name}” bir bağ; açılmadı.")
        if not WIN: self.kok.chmod(0o700); self.veri.chmod(0o700)
        self._kilit = open(self.kok / "kilit", "a+b")
        try:
            if WIN:
                import msvcrt; self._kilit.seek(0); msvcrt.locking(self._kilit.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl; fcntl.flock(self._kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self._kilit.close(); raise Hata("Bu kasa zaten açık.") from None
        try: self._yukle()
        except BaseException: self.kapat(); raise

    def _yukle(self) -> None:
        artik = {a for a in os.listdir(self.veri) if not a.startswith(".")}
        if not self.dizin.exists():
            if artik: raise Hata(f"İçerik listesi kayıp ama veri duruyor. Hiçbir şey değiştirilmedi: {self.kok}")
            return
        try:
            self.kayitlar = [Kayit(**k) for k in json.loads(self.dizin.read_text(encoding="utf-8"))]
            if not all(KIMLIK.fullmatch(k.id) and type(k.boy) is type(k.saklanan) is int and 0 <= min(k.boy, k.saklanan) and max(k.boy, k.saklanan) <= 1 << 50 for k in self.kayitlar): raise ValueError  # kimlik dosya adıdır; başka yeri gösteremesin
            klasorler = {""} | {k.yol for k in self.kayitlar if k.tur == "klasor"}
            if len({k.yol for k in self.kayitlar}) != len(self.kayitlar) or any(k.ust not in klasorler or k.ad in ("", ".", "..") or "\0" in k.yol for k in self.kayitlar): raise ValueError
        except (ValueError, TypeError, AttributeError):
            raise Hata(f"İçerik listesi okunamadı. Hiçbir şey değiştirilmedi: {self.dizin}") from None
        for a in artik - {k.id for k in self.kayitlar}:
            if KIMLIK.fullmatch(a): (self.veri / a).unlink()  # yarıda kalan eklemenin parçaları

    def kapat(self) -> None: self._kilit.close()

    def _kaydet(self, yeni: list[Kayit]) -> None:
        t, g = tempfile.mkstemp(prefix=".icerik-", dir=self.kok)
        with open(t, "w", encoding="utf-8") as f: json.dump([asdict(k) for k in yeni], f); f.flush(); os.fsync(f.fileno())
        os.replace(g, self.dizin); self.kayitlar = yeni

    def icindekiler(self, klasor: str) -> list[Kayit]:
        return sorted((k for k in self.kayitlar if k.ust == klasor), key=lambda k: (k.tur != "klasor", k.ad.lower()))
    def alt(self, yol: str) -> list[Kayit]: return [k for k in self.kayitlar if k.yol == yol or k.yol.startswith(yol + "/")]
    def boylar(self, yol: str | None = None) -> tuple[int, int]:
        l = self.kayitlar if yol is None else self.alt(yol); return sum(k.boy for k in l), sum(k.saklanan for k in l)
    def bul(self, yol: str) -> Kayit:
        for k in self.kayitlar:
            if k.yol == yol: return k
        raise Hata("Öğe bulunamadı.")

    # ekleme
    def ekle(self, kaynak: Path, klasor: str = "", durum=lambda ad: None) -> None:
        """Öğeyi sıkıştırır, geri açıp karşılaştırır, sonra listeye yazar. Özgüne dokunmaz."""
        kaynak = Path(os.path.abspath(kaynak)); k, d = kaynak.resolve(), self.kok.resolve()
        if k == d or k in d.parents or d in k.parents: raise Hata("Kasa kendi içine konamaz.")
        on = klasor + "/" if klasor else ""; dolu = {x.yol for x in self.kayitlar}
        ad = bos_ad(kaynak.name, lambda a: on + a in dolu); yeni: list[Kayit] = []
        try: self._topla(kaynak, on + ad, durum, yeni); self._kaydet(self.kayitlar + yeni)
        except BaseException:
            for y in yeni: (self.veri / y.id).unlink(missing_ok=True)
            raise

    def _topla(self, u: Path, yol: str, durum, o: list[Kayit]) -> None:
        s = u.lstat(); k = Kayit(yol, izin=stat.S_IMODE(s.st_mode), tarih=s.st_mtime - APPLE); durum(k.ad)
        try: yol.encode()
        except UnicodeEncodeError: raise Hata(f"{k.ad!r}: dosya adı okunamıyor.") from None
        if stat.S_ISLNK(s.st_mode): k.tur, k.hedef = "bag", os.readlink(u); o.append(k)
        elif u.is_junction(): raise Hata(f"“{k.ad}” bir klasör bağlantısı; desteklenmiyor.")
        elif stat.S_ISDIR(s.st_mode):
            k.tur = "klasor"; o.append(k)
            for a in sorted(os.listdir(u)): self._topla(u / a, yol + "/" + a, durum, o)
        elif stat.S_ISREG(s.st_mode):
            k.boy = s.st_size; o.append(k)
            if WIN:
                try: k.ekler[ISARET] = base64.b64encode(Path(f"{u}:{ISARET}").read_bytes()).decode()
                except OSError: pass
            self._yaz(u, k); son = u.lstat()
            if (son.st_mtime_ns, son.st_size) != (s.st_mtime_ns, s.st_size): raise Hata(f"“{k.ad}” eklenirken değişti; eklenmedi.")
        else: raise Hata(f"“{k.ad}” desteklenmeyen bir dosya türü.")

    def _yaz(self, u: Path, k: Kayit) -> None:
        b = self.veri / k.id; oz = hashlib.sha256(); k.yontem = "ham"
        with open(u, "rb") as f: ornek = f.read(PARCA)
        # JPEG, MP4, ZIP gibi zaten sıkışık veriyle vakit harcama
        if k.boy > 64 and len(lzma.compress(ornek)) < 0.97 * len(ornek): k.yontem = "lzma"
        with open(u, "rb") as f, (lzma.open(b, "wb") if k.yontem == "lzma" else open(b, "wb")) as c:
            while p := f.read(PARCA): oz.update(p); c.write(p)
        k.ozet = oz.hexdigest()
        # shortcut: SMZ ~0,1 MB/sn; daha büyük metinde beklemek kazanca değmez. Motor hızlanınca yükselt.
        if k.yontem == "lzma" and k.boy <= 1_000_000 and utf8(ham := u.read_bytes()):
            with self._gecici() as g:
                (g / "v").write_bytes(ham); self._smz(g, "paketle", "a", "v")
                if (g / "a").stat().st_size < b.stat().st_size: shutil.copyfile(g / "a", b); k.yontem = "smz"
        self._oku(k, None); k.saklanan = b.stat().st_size

    # okuma
    def _oku(self, k: Kayit, c) -> None:
        b = self.veri / k.id; oz = hashlib.sha256(); n = 0
        def akit(f):
            nonlocal n
            while p := f.read(PARCA):
                if (n := n + len(p)) > k.boy: raise Hata(f"“{k.ad}” bozulmuş; beklenenden büyük.")  # sıkıştırma bombası belleği doldurmasın
                oz.update(p)
                if c: c.write(p)
        if k.yontem == "smz":
            with self._gecici() as g:
                # Başlıktaki açık boy = dosya + 12 baytlık kayıt başı; motor çalışmadan denetlenir
                with open(b, "rb") as f: bas = f.read(10)
                if k.boy > 1_000_000 or int.from_bytes(bas[4:], "little") != k.boy + 12: raise Hata(f"“{k.ad}” bozulmuş; boyutu tutmuyor.")
                shutil.copyfile(b, g / "a"); self._smz(g, "ac", "a", "c")
                with open(g / "c" / "v", "rb") as f: akit(f)
        elif k.yontem in ("ham", "lzma"):
            try:
                with (lzma.open(b) if k.yontem == "lzma" else open(b, "rb")) as f: akit(f)
            except (lzma.LZMAError, EOFError): raise Hata(f"“{k.ad}” bozulmuş; açılamıyor.") from None
        else: raise Hata(f"“{k.ad}” bir Mac paketi; yalnız Mac sürümünde çıkarılabilir.")
        if n != k.boy or oz.hexdigest() != k.ozet: raise Hata(f"“{k.ad}” bozulmuş; sağlama tutmuyor.")

    def cikar(self, yol: str, hedef: Path) -> None:
        """Öğeyi (klasörse içindekilerle) hedefe yazar. Var olanın üzerine yazmaz."""
        k = self.bul(yol)
        if k.ad in ("", ".", "..") or WIN and any(c in k.ad for c in '\\:'): raise Hata(f"“{k.ad}” bu bilgisayarda geçerli bir ad değil.")
        if os.path.lexists(hedef): raise Hata(f"“{hedef.name}” zaten var.")
        if k.tur == "bag": os.symlink(k.hedef, hedef); return
        if k.tur == "klasor":
            hedef.mkdir()
            for a in self.icindekiler(yol): self.cikar(a.yol, hedef / a.ad)
        else:
            t, g = tempfile.mkstemp(prefix=".smz-", dir=hedef.parent)  # yarım dosya kendi adıyla görünmesin
            try:
                with open(t, "wb") as c: self._oku(k, c)
                if WIN and ISARET in k.ekler: Path(f"{g}:{ISARET}").write_bytes(base64.b64decode(k.ekler[ISARET]))
                os.rename(g, hedef)
            except BaseException: Path(g).unlink(missing_ok=True); raise
        if not WIN: hedef.chmod(k.izin & 0o777)
        os.utime(hedef, (k.tarih + APPLE,) * 2)

    # standart ZIP
    def zip_al(self, u: Path, klasor: str = "", durum=lambda ad: None) -> None:
        """ZIP'in içindekileri, ZIP'in adını taşıyan bir klasör olarak ekler. ZIP'e dokunmaz."""
        with self._gecici() as g:
            d = g / Path(u).stem; d.mkdir()
            try:
                with zipfile.ZipFile(u) as z:
                    # zipfile bildirilen boydan fazlasını yazmaz; toplam bu yüzden gerçek üst sınırdır
                    if sum(i.file_size for i in z.infolist()) > shutil.disk_usage(g).free // 2: raise Hata(f"“{Path(u).name}” açılınca diske sığmayacak kadar büyük.")
                    z.extractall(d)
            except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as h: raise Hata(f"“{Path(u).name}” açılamadı: {h}") from None
            shutil.rmtree(d / "__MACOSX", ignore_errors=True)
            if WIN and (iz := Path(f"{Path(u).resolve()}:{ISARET}")).exists():  # internetten inen ZIP'in işareti içindekilere de geçsin
                for a in d.rglob("*"):
                    if a.is_file(): Path(f"{a}:{ISARET}").write_bytes(iz.read_bytes())
            self.ekle(d, klasor, durum)

    def zip_ver(self, yollar: list[str], hedef: Path) -> None:
        """Öğeleri her bilgisayarın açabildiği ZIP olarak yazar."""
        t, g = tempfile.mkstemp(prefix=".smz-", dir=Path(hedef).parent)
        try:
            with open(t, "wb") as c, zipfile.ZipFile(c, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for y in yollar:
                    bas = len(self.bul(y).ust)
                    for k in self.alt(y):
                        ad = k.yol[bas:].lstrip("/")
                        if "\\" in ad: raise Hata(f"“{k.ad}” ZIP içinde güvenli bir ad değil.")  # Windows'ta klasör ayırıcısıdır
                        an = max(k.tarih + APPLE, 315619200)  # ZIP 1980'den önceyi bilmez
                        i = zipfile.ZipInfo(ad + "/" * (k.tur == "klasor"), time.localtime(an)[:6]); i.compress_type = zipfile.ZIP_DEFLATED
                        i.external_attr = (stat.S_IFDIR if k.tur == "klasor" else stat.S_IFLNK if k.tur == "bag" else stat.S_IFREG) << 16 | (k.izin & 0o777) << 16
                        if k.tur == "klasor": z.writestr(i, b"")
                        elif k.tur == "bag": z.writestr(i, k.hedef)
                        else:
                            with z.open(i, "w", force_zip64=k.boy > 1 << 30) as f: self._oku(k, f)
            izler = [base64.b64decode(k.ekler[ISARET]) for y in yollar for k in self.alt(y) if ISARET in k.ekler]
            if WIN and izler: Path(f"{g}:{ISARET}").write_bytes(max(izler, key=lambda b: re.findall(rb"ZoneId=(\d)", b)))  # en kısıtlayıcı bölge
            os.replace(g, hedef)
        except BaseException: Path(g).unlink(missing_ok=True); raise

    def sil(self, yollar: list[str]) -> None:
        giden = {k.id for y in yollar for k in self.alt(y)}
        self._kaydet([k for k in self.kayitlar if k.id not in giden])
        for i in giden: (self.veri / i).unlink(missing_ok=True)

    @contextmanager
    def _gecici(self):
        with tempfile.TemporaryDirectory(prefix="smz-") as g: yield Path(g)

    def _smz(self, g: Path, *arg: str) -> None:
        # Çalışma klasörü + düz adlar: Windows'ta Türkçe karakterli yollar sorun olmaz
        r = subprocess.run([str(self.smz), *arg], cwd=g, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode: raise Hata("Sıkıştırma motoru durdu: " + r.stderr.decode("utf-8", "replace")[:400])


def utf8(b: bytes) -> bool:
    try: b.decode(); return True
    except UnicodeDecodeError: return False


def bos_ad(ad: str, dolu) -> str:
    if not dolu(ad): return ad
    p = Path(ad); n = 2
    while dolu(f"{p.stem} {n}{p.suffix}"): n += 1
    return f"{p.stem} {n}{p.suffix}"
