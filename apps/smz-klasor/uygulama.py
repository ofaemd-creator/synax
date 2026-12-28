"""Synax SMZ App (Windows ve Linux): içine bırakılanı sıkıştıran, klasör gibi gezilen, kurulumsuz uygulama."""
from __future__ import annotations
import io, os, queue, shutil, subprocess, sys, tempfile, threading, tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageGrab, ImageTk
from send2trash import send2trash
from tkinterdnd2 import COPY, DND_FILES, TkinterDnD

from depo import WIN, Depo, Hata, Kayit, bos_ad, utf8

AD = "Synax SMZ App"
HAKKINDA = "SynaxCode ile yazılmış bir sıkıştırma programıdır. Metinleri küçülten SMZ motoru, SynaxCode'un kendi dili olan SX ile yazıldı."
IPUCU = "Dosya, klasör veya programları buraya bırakın.\nSıkıştırılıp içeri alınırlar; özgünleri çöp kutusuna taşınır."
KAYNAK = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
YAZI = "Segoe UI" if WIN else "DejaVu Sans"
ZEMIN, MUREKKEP, SOLUK, VURGU = "#F6FAFB", "#0B3440", "#4F6B73", "#0A6C8C"


def boy_yaz(n: float) -> str:
    for b in ("bayt", "KB", "MB", "GB"):
        if n < 1000 or b == "GB": return f"{n:.0f} {b}" if b == "bayt" else f"{n:.1f} {b}".replace(".", ",")
        n /= 1000


class Uygulama:
    def __init__(self, kok: Path):
        self.depo = Depo(kok, KAYNAK / ("smz.exe" if WIN else "smz"))
        self.klasor, self.suren, self.kapaniyor, self.sira, self.sonuc = "", 0, False, queue.Queue(), queue.Queue()
        self.gecici = Path(tempfile.mkdtemp(prefix="smz-onizleme-"))
        p = self.pencere = TkinterDnD.Tk(className="SynaxSMZ"); p.title(AD); p.geometry("960x620"); p.minsize(640, 420); p.configure(bg=ZEMIN)
        simge = Image.open(KAYNAK / "simge.png"); self.simge = ImageTk.PhotoImage(simge.resize((64, 64))); p.iconphoto(True, self.simge)
        self.logo = ImageTk.PhotoImage(simge.resize((170, 170))); self.klasor_r = ImageTk.PhotoImage(simge.resize((26, 26))); self.dosya_r = self._dosya_resmi()
        self._stil(); self._kur(simge); p.protocol("WM_DELETE_WINDOW", self.kapat)
        threading.Thread(target=self._isci, daemon=True).start(); p.after(80, self._topla); self.yenile()

    @staticmethod
    def _dosya_resmi():
        r = Image.new("RGBA", (104, 104)); c = ImageDraw.Draw(r); c.rounded_rectangle((22, 8, 82, 96), 10, "white", "#7FA9B3", 5)
        for y in (34, 50, 66): c.rounded_rectangle((36, y, 68, y + 6), 3, "#8CC9D2")
        return ImageTk.PhotoImage(r.resize((26, 26)))

    def _stil(self):
        s = ttk.Style(self.pencere); s.theme_use("vista" if WIN else "clam")
        s.configure(".", font=(YAZI, 10)); s.configure("TFrame", background=ZEMIN); s.configure("TLabel", background=ZEMIN, foreground=MUREKKEP)
        s.configure("Treeview", rowheight=self.pencere.winfo_pixels("26p"), font=(YAZI, 10)); s.configure("Soluk.TLabel", foreground=SOLUK)
        if not WIN:  # clam'ın kabartmalı 90'lar görünümü yerine düz yüzeyler
            s.configure(".", background=ZEMIN, bordercolor="#C9DDE1", lightcolor=ZEMIN, darkcolor=ZEMIN, troughcolor=ZEMIN, focuscolor=VURGU)
            s.configure("TButton", background="#E1EFF1", foreground=MUREKKEP, relief="flat", padding=(12, 6), lightcolor="#E1EFF1", darkcolor="#E1EFF1")
            s.map("TButton", background=[("active", "#CBE5E9")], foreground=[("disabled", "#8AA2A9")])
            s.configure("Treeview", background="white", fieldbackground="white", foreground=MUREKKEP); s.map("Treeview", background=[("selected", VURGU)], foreground=[("selected", "white")])
            s.configure("Treeview.Heading", background=ZEMIN, foreground=SOLUK, relief="flat", padding=(6, 6))
            s.configure("Vertical.TScrollbar", background="#C9DDE1", arrowsize=12)

    def _kur(self, simge):
        p = self.pencere; ust = ttk.Frame(p, padding=(12, 10)); ust.pack(fill="x")
        self.geri = ttk.Button(ust, text="‹ Geri", width=8, command=self.yukari); self.geri.pack(side="left")
        self.yol_yazi = ttk.Label(ust, font=(YAZI, 11, "bold")); self.yol_yazi.pack(side="left", padx=12)
        self.cikar_d = ttk.Button(ust, width=15, command=self.disari); self.cikar_d.pack(side="right", padx=(6, 0))
        for ad, f in (("Klasör Ekle…", self.klasor_sec), ("Dosya Ekle…", self.dosya_sec)): ttk.Button(ust, text=ad, command=f).pack(side="right", padx=(6, 0))
        self.durum = ttk.Label(p, style="Soluk.TLabel", padding=(14, 6)); self.durum.pack(side="bottom", fill="x")
        orta = ttk.Frame(p, padding=(12, 0)); orta.pack(fill="both", expand=True)
        self.yan = ttk.Frame(orta, width=300, padding=(14, 0, 0, 0)); self.yan.pack(side="right", fill="y"); self.yan.pack_propagate(False)
        self.on_resim = ttk.Label(self.yan, anchor="center"); self.on_resim.pack(fill="x")
        self.on_yazi = tk.Text(self.yan, wrap="word", bd=0, bg=ZEMIN, fg=MUREKKEP, font=(YAZI, 9), state="disabled", highlightthickness=0); self.on_yazi.pack(fill="both", expand=True)
        a = self.agac = ttk.Treeview(orta, columns=("boy", "saklanan", "kazanc"), selectmode="extended")
        for s, ad, w, y in (("#0", "Ad", 280, "w"), ("boy", "Boyut", 80, "e"), ("saklanan", "Sıkışmış", 80, "e"), ("kazanc", "Kazanç", 70, "e")): a.heading(s, text=ad, anchor=y); a.column(s, width=w, anchor=y, stretch=s == "#0")
        kaydir = ttk.Scrollbar(orta, command=a.yview); a.configure(yscrollcommand=kaydir.set); kaydir.pack(side="right", fill="y"); a.pack(fill="both", expand=True)

        self.karsilama = ttk.Frame(p); k = ttk.Frame(self.karsilama); k.place(relx=.5, rely=.47, anchor="center"); self.orta, self.ipucu = orta, ttk.Label(k, text=IPUCU, style="Soluk.TLabel", justify="center"); self.tanitim = ttk.Frame(k); self.tanitim.pack()
        ttk.Label(self.tanitim, image=self.logo).pack()
        ttk.Label(self.tanitim, text="Synax SMZ App'e hoş geldiniz", font=(YAZI, 20, "bold")).pack(pady=(4, 8))
        ttk.Label(self.tanitim, text=HAKKINDA, font=(YAZI, 11), wraplength=520, justify="center").pack()
        self.ipucu.pack(pady=(18, 0))

        a.bind("<<TreeviewSelect>>", lambda e: self.onizle()); a.bind("<Double-1>", lambda e: a.identify_row(e.y) and self.ac()); a.bind("<Return>", lambda e: self.ac())
        a.bind("<Delete>", lambda e: self.sil()); a.bind("<BackSpace>", lambda e: self.yukari()); a.bind("<Control-a>", lambda e: a.selection_set(a.get_children()))
        m = tk.Menu(p, tearoff=False)
        for ad, f in (("Aç", self.ac), ("Dışarı Çıkar…", self.disari), ("ZIP Olarak Ver…", self.zip_ver), ("Sil…", self.sil)): m.add_command(label=ad, command=f)
        def sag(e):
            if (i := a.identify_row(e.y)):
                if i not in a.selection(): a.selection_set(i)
                m.tk_popup(e.x_root, e.y_root)
        a.bind("<Button-3>", sag)
        cubuk = tk.Menu(p); y = tk.Menu(cubuk, tearoff=False); cubuk.add_cascade(label="Dosya", menu=y)
        for ad, f in (("ZIP İçe Aktar…", self.zip_al), ("ZIP Olarak Ver…", self.zip_ver)): y.add_command(label=ad, command=f)
        y = tk.Menu(cubuk, tearoff=False); y.add_command(label=AD + " Hakkında", command=lambda: messagebox.showinfo(AD, HAKKINDA, parent=p)); cubuk.add_cascade(label="Yardım", menu=y); p.configure(menu=cubuk)

        def birak(w):  # imlecin altındaki parça hangisiyse bırakmayı o alır
            w.drop_target_register(DND_FILES); w.dnd_bind("<<Drop>>", self._birakildi)
            for c in w.winfo_children():
                if not isinstance(c, tk.Menu): birak(c)
        birak(p); a.drag_source_register(1, DND_FILES); a.dnd_bind("<<DragInitCmd>>", self._surukle)

    # işler: depoyu değiştiren her şey tek işçide, sırayla
    def _isci(self):
        while True:
            f, bitince = self.sira.get()
            try: self.sonuc.put((bitince, f(), None))
            except Exception as h: self.sonuc.put((bitince, None, h))

    def is_ver(self, f, bitince=lambda s: None): self.suren += 1; self.sira.put((f, bitince))
    def yaz(self, s: str): self.sonuc.put((s, None, None))

    def _topla(self):
        try:
            while True:
                b, s, h = self.sonuc.get_nowait()
                if isinstance(b, str): self.durum["text"] = b; continue
                self.suren -= 1
                if h: self.yenile(); self.uyar(h)
                else: b(s)
        except queue.Empty: pass
        if self.kapaniyor and not self.suren: self._bitir()
        else: self.pencere.after(80, self._topla)

    def uyar(self, h): messagebox.showwarning("İşlem tamamlanamadı", str(h), parent=self.pencere)
    def kapat(self): self.kapaniyor = True; self.durum["text"] = "Sürmekte olan iş bitince kapanacak…"
    def _bitir(self): self.depo.kapat(); shutil.rmtree(self.gecici, ignore_errors=True); self.pencere.destroy()

    # görünüm
    def yenile(self, _=None):
        a, d = self.agac, self.depo; a.delete(*a.get_children()); l = d.icindekiler(self.klasor)
        for k in l:
            b, s = d.boylar(k.yol); a.insert("", "end", k.id, text="  " + k.ad, image=self.klasor_r if k.tur == "klasor" else self.dosya_r, values=(boy_yaz(b), boy_yaz(s), f"%{100 * (1 - s / b):.0f}" if b else ""))
        self.yol_yazi["text"] = self.klasor.replace("/", " › ") or "Tüm içerik"; self.geri.state(["!disabled" if self.klasor else "disabled"])
        self.cikar_d["text"] = "Tümünü Çıkar…"; self.cikar_d.state(["!disabled" if l else "disabled"])
        if l: self.karsilama.place_forget()
        else:
            self.karsilama.place(in_=self.orta, relwidth=1, relheight=1)
            if self.klasor: self.tanitim.pack_forget()
            else: self.tanitim.pack(before=self.ipucu)
        b, s = d.boylar(); self.durum["text"] = f"{boy_yaz(b)} → {boy_yaz(s)}, {boy_yaz(b - s)} kazanıldı" if b else "Boş"; self._goster(None, "")

    def secili(self) -> list[Kayit]: s = set(self.agac.selection()); return [k for k in self.depo.icindekiler(self.klasor) if k.id in s]
    def yukari(self):
        if self.klasor: self.klasor = self.klasor.rpartition("/")[0]; self.yenile()

    def _goster(self, resim, yazi):
        self.on_r = ImageTk.PhotoImage(resim) if resim else ""; self.on_resim["image"] = self.on_r
        self.on_yazi.configure(state="normal"); self.on_yazi.delete("1.0", "end"); self.on_yazi.insert("1.0", yazi); self.on_yazi.configure(state="disabled")

    def onizle(self):
        s = self.secili(); self.cikar_d["text"] = "Dışarı Çıkar…" if s else "Tümünü Çıkar…"
        if len(s) != 1 or s[0].tur != "dosya" or s[0].boy > 20_000_000: return self._goster(None, s[0].ad if len(s) == 1 else "")
        k = s[0]
        def oku():
            t = io.BytesIO(); self.depo._oku(k, t)
            try: r = Image.open(t, formats=("PNG", "JPEG", "GIF", "BMP", "WEBP", "TIFF")); r.thumbnail((280, 280)); return r.convert("RGBA"), k.ad
            except Exception: b = t.getvalue(); return None, b[:80_000].decode("utf-8", "replace")[:20_000] if utf8(b) and b else f"{k.ad}\n\nÖnizleme yok; çift tıklayınca kendi programında açılır."
        self.is_ver(oku, lambda r: [x.id for x in self.secili()] == [k.id] and self._goster(*r))

    def _kopya(self, k: Kayit) -> Path:
        g = Path(tempfile.mkdtemp(dir=self.gecici)) / k.ad; self.depo.cikar(k.yol, g); return g

    def ac(self):
        s = self.secili()
        if not s: return
        if s[0].tur == "klasor": self.klasor = s[0].yol; return self.yenile()
        def goster(p):
            if WIN: os.startfile(p)
            else:
                o = dict(os.environ)  # PyInstaller'ın kitaplık yolu dış programa geçmesin
                if "LD_LIBRARY_PATH_ORIG" in o: o["LD_LIBRARY_PATH"] = o["LD_LIBRARY_PATH_ORIG"]
                else: o.pop("LD_LIBRARY_PATH", None)
                subprocess.Popen(["xdg-open", str(p)], env=o)
        self.is_ver(lambda: self._kopya(s[0]), goster)

    # ekleme ve çıkarma
    def dosya_sec(self): self.ekle(filedialog.askopenfilenames(parent=self.pencere, title="Eklenecek dosyalar"))
    def klasor_sec(self): y = filedialog.askdirectory(parent=self.pencere, title="Eklenecek klasör", mustexist=True); self.ekle([y] if y else [])
    def _birakildi(self, e): self.ekle(self.pencere.tk.splitlist(e.data)); return COPY

    def ekle(self, yollar, cope=True):
        yollar = [Path(y) for y in yollar if self.gecici not in Path(y).parents]; klasor = self.klasor  # kendinden sürükleneni geri alma
        if not yollar: return
        def yap():
            hatalar = []
            for y in yollar:
                try: self.depo.ekle(y, klasor, lambda ad: self.yaz(f"Sıkıştırılıyor: {ad}"))
                except (Hata, OSError) as h: hatalar.append(f"{y.name}: {h}"); continue
                if cope:
                    try: send2trash(str(y))
                    except Exception: hatalar.append(f"{y.name}: içeri alındı, ama özgünü çöp kutusuna taşınamadı; yerinde duruyor.")
            if hatalar: raise Hata("\n".join(hatalar))
        self.is_ver(yap, self.yenile)

    def disari(self):
        s = self.secili() or self.depo.icindekiler(self.klasor); h = s and filedialog.askdirectory(parent=self.pencere, title="Nereye çıkarılsın?", mustexist=True)
        if not h: return
        def yap():
            for k in s: self.yaz(f"Çıkarılıyor: {k.ad}"); self.depo.cikar(k.yol, Path(h) / bos_ad(k.ad, lambda a: os.path.lexists(Path(h) / a)))
        self.is_ver(yap, self.yenile)

    def zip_al(self):
        klasor = self.klasor; y = filedialog.askopenfilename(parent=self.pencere, title="İçindekiler kasaya eklenecek ZIP", filetypes=[("ZIP", "*.zip")])
        if y: self.is_ver(lambda: self.depo.zip_al(Path(y), klasor, lambda ad: self.yaz(f"Sıkıştırılıyor: {ad}")), self.yenile)

    def zip_ver(self):
        s = self.secili() or self.depo.icindekiler(self.klasor)
        h = s and filedialog.asksaveasfilename(parent=self.pencere, title="Her bilgisayarda açılan standart ZIP", defaultextension=".zip", filetypes=[("ZIP", "*.zip")], initialfile=(Path(s[0].ad).stem if len(s) == 1 else "Synax SMZ") + ".zip")
        if h: self.yaz("ZIP hazırlanıyor…"); self.is_ver(lambda: self.depo.zip_ver([k.yol for k in s], Path(h)), self.yenile)

    def _surukle(self, e):
        # shortcut: öğe sürükleme başlarken açılır; çok büyük dosyada pencere bekler. Büyükler için "Dışarı Çıkar…" var.
        try: y = tuple(str(self._kopya(k)) for k in self.secili())
        except (Hata, OSError) as h: self.pencere.after_idle(self.uyar, h); return "break"
        return (COPY, DND_FILES, y) if y else "break"

    def sil(self):
        s = self.secili()
        if s and messagebox.askyesno("Kalıcı olarak sil", f"{len(s)} öğe kasadan kalıcı olarak silinsin mi? Geri alınamaz.", icon="warning", default="no", parent=self.pencere):
            self.is_ver(lambda: self.depo.sil([k.yol for k in s]), self.yenile)


def sinama(cikti: Path) -> None:
    """Paketin gerçekten çalıştığını gösterir: pencere, motor, ekleme, gezinme, önizleme, çıkarma."""
    with tempfile.TemporaryDirectory() as g_:
        g = Path(g_); d = g / "Ders Notları"; d.mkdir(); metin = "Şok, dokuların yetersiz perfüzyonudur; önce sıvı verilir.\n" * 200
        (d / "şok.txt").write_text(metin, encoding="utf-8"); shutil.copy(KAYNAK / "simge.png", d)
        u = Uygulama(g / "kasa"); p = u.pencere
        def bekle(kosul):
            import time; son = time.time() + 40
            while not kosul():
                if time.time() > son: raise SystemExit("zaman aşımı: " + u.durum["text"])
                p.update(); time.sleep(.02)
        def cek(ad):
            p.lift(); p.update(); x, y = p.winfo_rootx(), p.winfo_rooty()
            ImageGrab.grab((x, y, x + p.winfo_width(), y + p.winfo_height())).save(cikti / f"{ad}.png")
        bekle(lambda: u.logo and u.karsilama.winfo_ismapped()); cek("karsilama")
        u.ekle([d], cope=False); bekle(lambda: u.agac.get_children()); u.agac.selection_set(u.agac.get_children()); u.ac()
        assert u.klasor == "Ders Notları" and not u.karsilama.winfo_ismapped()
        u.agac.selection_set(next(k.id for k in u.depo.kayitlar if k.ad == "simge.png")); bekle(lambda: u.on_r); cek("icerik")
        k = u.depo.bul("Ders Notları/şok.txt"); assert k.yontem == "smz" and u._kopya(k).read_text(encoding="utf-8") == metin
        u.kapat(); bekle(lambda: u.kapaniyor and not u.gecici.exists())


def main() -> None:
    if WIN: import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
    if sys.argv[1:2] == ["--sinama"]: return sinama(Path(sys.argv[2]))
    yer = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
    try: u = Uygulama(yer / "Synax SMZ Kasa")
    except (Hata, OSError) as h:
        tk.Tk().withdraw(); messagebox.showerror(AD + " açılamadı", f"{h}\n\nProgramı Masaüstü gibi yazılabilir bir klasöre taşıyıp yeniden deneyin."); sys.exit(1)
    u.ekle(sys.argv[1:])  # simgenin üstüne bırakılanlar
    u.pencere.mainloop()


if __name__ == "__main__": main()
