"""SX program dili: `fn main` içeren .sx dosyalarını tür denetiminden geçirip C11 üzerinden makine koduna derler.

Tek `kernel` içeren dosyalar eskisi gibi synax_ir ile işlenir; programlar onları `use kernel "x.sx"` ile çağırır.
Dil tanımı: docs/SX_PROGRAM_DILI.md
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_RUNTIME = Path(__file__).with_name("runtime") / "sx_runtime.h"
_ANAHTAR = set("fn struct use kernel let var if else while for in return break continue true false".split())
_TOK = re.compile(r"""(?P<ws>[ \t\r\n]+|//[^\n]*)|(?P<float>\d[\d_]*\.\d+(?:[eE][+-]?\d+)?)|(?P<int>0x[0-9a-fA-F_]+|\d[\d_]*)
|(?P<str>"(?:[^"\\\n]|\\.)*")|(?P<char>'(?:[^'\\\n]|\\.)')|(?P<id>[^\W\d]\w*)
|(?P<op>->|\.\.|&&|\|\||[=!<>]=|<<=?|>>=?|[-+*/%&|^]=|[-+*/%&|^<>=!(){}\[\],:.])""", re.X)
_KACIS = {"n": 10, "t": 9, "r": 13, "0": 0, "\\": 92, '"': 34, "'": 39}
_ONCELIK = [("||",), ("&&",), ("==", "!=", "<", "<=", ">", ">="), ("|",), ("^",), ("&",), ("<<", ">>"), ("+", "-"), ("*", "/", "%")]
_AYAK = {"+": "add", "-": "sub", "*": "mul", "/": "div", "%": "mod", "<<": "shl", ">>": "shr"}
_DAR = {"u8": (1 << 8) - 1, "u16": (1 << 16) - 1, "u32": (1 << 32) - 1}


class SxHatasi(ValueError):
    pass


def program_mu(src: str) -> bool:
    """Dosya bir program mı (fn/struct/use), yoksa tek çekirdek mi?"""
    src = re.sub(r"//[^\n]*", "", src)
    if re.match(r"\s*(synax\s+2\.0\s+)?program\s+\w+\s*\{", src): return False  # SYNAX 2.0: program_runtime çalıştırır
    return bool(re.search(r"^\s*(fn|struct|use)\s", src, re.M))


def _ad(t) -> str:
    if isinstance(t, str): return t
    if t[0] == "list": return f"[{_ad(t[1])}]"
    if t[0] == "map": return f"{{{_ad(t[1])}: {_ad(t[2])}}}"
    return t[1]


def _c(ad: str) -> str:
    return "".join(ch if ch.isascii() else f"_{ord(ch):x}_" for ch in ad)


class Cozumleyici:
    def __init__(self, src: str, dosya: str):
        self.dosya, self.i, self.yapisiz, self.t = dosya, 0, False, []
        p, satir = 0, 1
        while p < len(src):
            m = _TOK.match(src, p)
            if not m: self.hata(satir, f"beklenmeyen karakter {src[p]!r}")
            if m.lastgroup != "ws": self.t.append((m.lastgroup, m.group(), satir))
            satir += m.group().count("\n"); p = m.end()
        self.t.append(("son", "dosya sonu", satir))

    def hata(self, satir, ileti): raise SxHatasi(f"{self.dosya}:{satir}: {ileti}")
    @property
    def satir(self): return self.t[self.i][2]
    def bak(self, *d): return self.t[self.i][0] in ("op", "id") and self.t[self.i][1] in d
    def al(self, *d):
        if self.bak(*d): self.i += 1; return self.t[self.i - 1][1]
    def iste(self, d): return self.al(d) or self.hata(self.satir, f"'{d}' bekleniyordu, '{self.t[self.i][1]}' bulundu")
    def isim(self):
        k, v, s = self.t[self.i]
        if k != "id" or v in _ANAHTAR: self.hata(s, f"ad bekleniyordu, '{v}' bulundu")
        self.i += 1; return v
    def metin(self):
        k, v, s = self.t[self.i]
        if k != "str": self.hata(s, "metin bekleniyordu")
        self.i += 1; return self.coz(v, s)

    def coz(self, v, s) -> bytes:
        def bir(m):
            k = m.group(1)
            if k[0] == "x": return bytes([int(k[1:], 16)])
            if k not in _KACIS: self.hata(s, f"bilinmeyen kaçış \\{k}")
            return bytes([_KACIS[k]])
        parca = re.split(r"(\\x[0-9a-fA-F]{2}|\\.)", v[1:-1])
        return b"".join(bir(re.match(r"\\(.*)", x)) if x.startswith("\\") else x.encode() for x in parca)

    def tur(self):
        if self.al("["): t = ("list", self.tur()); self.iste("]"); return t
        if self.al("{"):
            k = self.tur(); self.iste(":"); v = self.tur(); self.iste("}")
            if k not in ("int", "str"): self.hata(self.satir, "sözlük anahtarı int veya str olmalı")
            return ("map", k, v)
        a = self.isim()
        return a if a in ("int", "float", "bool", "str", *_DAR) else ("struct", a)

    def program(self):
        fn, yapi, cekirdek = {}, {}, {}
        if self.al("synax"): self.i += 1  # sürüm başlığı
        while self.t[self.i][0] != "son":
            s = self.satir
            if self.al("use"):
                self.iste("kernel"); y = self.metin().decode(); cekirdek[y] = s
            elif self.al("struct"):
                ad = self.isim(); self.iste("{"); alan = {}
                while not self.al("}"):
                    a = self.isim(); self.iste(":")
                    if a in alan: self.hata(s, f"'{a}' alanı iki kez tanımlı")
                    alan[a] = self.tur()
                    if not self.al(","): self.iste("}"); break
                if ad in yapi: self.hata(s, f"'{ad}' iki kez tanımlı")
                yapi[ad] = (s, alan)
            elif self.al("fn"):
                ad = self.isim(); self.iste("("); par = []
                while not self.al(")"):
                    p = self.isim(); self.iste(":"); par.append((p, self.tur()))
                    if not self.al(","): self.iste(")"); break
                don = self.tur() if self.al("->") else "void"
                if ad in fn: self.hata(s, f"'{ad}' iki kez tanımlı")
                fn[ad] = (s, par, don, self.blok())
            else: self.hata(s, f"fn, struct veya use bekleniyordu, '{self.t[self.i][1]}' bulundu")
        return fn, yapi, cekirdek

    def blok(self):
        self.iste("{"); eski, self.yapisiz = self.yapisiz, False; b = []
        while not self.al("}"): b.append(self.deyim())
        self.yapisiz = eski; return b

    def kosul(self):
        eski, self.yapisiz = self.yapisiz, True; e = self.ifade(); self.yapisiz = eski; return e

    def deyim(self):
        s = self.satir
        if k := self.al("let", "var"):
            ad = self.isim(); t = self.tur() if self.al(":") else None; self.iste("="); return (k, s, ad, t, self.ifade())
        if self.al("if"):
            k, b = self.kosul(), self.blok()
            d = ([self.deyim()] if self.bak("if") else self.blok()) if self.al("else") else []
            return ("if", s, k, b, d)
        if self.al("while"): return ("while", s, self.kosul(), self.blok())
        if self.al("for"):
            ad = self.isim(); self.iste("in"); a = self.kosul(); b = self.kosul() if self.al("..") else None
            return ("for", s, ad, a, b, self.blok())
        if self.al("return"):
            return ("return", s, None if self.bak("}") else self.ifade())
        if k := self.al("break", "continue"): return (k, s)
        e = self.ifade()
        if o := self.al("=", *(x + "=" for x in "+ - * / % & | ^ << >>".split())):
            if e[0] not in ("ad", "indeks", "alan"): self.hata(s, "buraya atama yapılamaz")
            return ("ata", s, e, o[:-1], self.ifade())
        return ("ifade", s, e)

    def ifade(self, d=0):
        if d == len(_ONCELIK): return self.tekli()
        a = self.ifade(d + 1)
        while True:
            s = self.satir; o = self.al(*_ONCELIK[d])
            if not o: return a
            a = ("ikili", s, o, a, self.ifade(d + 1))
            if d == 2 and self.bak(*_ONCELIK[2]): self.hata(s, "karşılaştırmalar zincirlenemez; && kullanın")

    def tekli(self):
        s = self.satir
        if o := self.al("-", "!"): return ("tekli", s, o, self.tekli())
        k, v, _ = self.t[self.i]
        if k in ("int", "float", "str", "char"):
            self.i += 1
            if k == "int":
                n = int(v.replace("_", ""), 0) if v[:2] == "0x" else int(v.replace("_", ""))
                if n >= 1 << 63: self.hata(s, "sayı 64 bitlik int'e sığmıyor")
                e = ("int", s, n)
            elif k == "float": e = ("float", s, v.replace("_", ""))
            else:
                b = self.coz(v, s)
                if k == "char" and len(b) != 1: self.hata(s, "tek tırnak yalnız bir bayt alır")
                e = ("str", s, b) if k == "str" else ("int", s, b[0])
        elif b := self.al("true", "false"): e = ("bool", s, b)
        elif self.al("("):
            eski, self.yapisiz = self.yapisiz, False; e = self.ifade(); self.yapisiz = eski; self.iste(")")
        elif self.al("["): e = ("liste", s, self.dizi("]"))
        else:
            ad = self.isim()
            if self.al("("): e = ("cagri", s, ad, self.dizi(")"))
            elif not self.yapisiz and self.bak("{"):
                self.i += 1; alan = {}
                while not self.al("}"):
                    a = self.isim(); self.iste(":")
                    if a in alan: self.hata(s, f"'{a}' iki kez verildi")
                    alan[a] = self.ifade()
                    if not self.al(","): self.iste("}"); break
                e = ("yapi", s, ad, alan)
            else: e = ("ad", s, ad)
        while True:
            s = self.satir
            if self.al("."): e = ("alan", s, e, self.isim())
            # satır başındaki '[' yeni deyimdir, indeks değil
            elif self.bak("[") and self.t[self.i - 1][2] == s:
                self.i += 1; eski, self.yapisiz = self.yapisiz, False
                a = ("int", s, 0) if self.bak("..") else self.ifade()
                if self.al(".."): e = ("dilim", s, e, a, None if self.bak("]") else self.ifade())
                else: e = ("indeks", s, e, a)
                self.yapisiz = eski; self.iste("]")
            else: return e

    def dizi(self, son):
        eski, self.yapisiz = self.yapisiz, False; r = []
        while not self.al(son):
            r.append(self.ifade())
            if not self.al(","): self.iste(son); break
        self.yapisiz = eski; return r


class Uretici:
    """Tür denetimi ve C üretimi. Her ifade (c_kodu, tür) verir."""

    def __init__(self, coz: Cozumleyici):
        self.hata = coz.hata; self.fn, self.yapi, use = coz.program()
        self.turler, self.n, self.kapsam, self.dongu, self.don = {}, 0, [], 0, "void"
        self.cekirdek, self.indirgeme = {}, {}
        for yol, s in use.items():
            p = Path(coz.dosya).parent / yol
            if not p.is_file(): self.hata(s, f"çekirdek bulunamadı: {p}")
            ad, kaynak, indirgeme = _cekirdek_c(p)
            if ad in self.fn or ad in self.cekirdek: self.hata(s, f"'{ad}' iki kez tanımlı")
            self.cekirdek[ad] = kaynak; self.indirgeme[ad] = indirgeme
        for ad in [*self.fn, *self.cekirdek]:
            if hasattr(self, "b_" + ad) or ad in self.yapi: self.hata(self.fn[ad][0] if ad in self.fn else 1, f"'{ad}' zaten yerleşik bir ad")

    def c(self, t) -> str:
        """C türü; kullanılan liste/sözlük türlerini kaydeder."""
        if isinstance(t, str): return {"int": "int64_t", "float": "double", "str": "sx_str", "u8": "uint8_t", "u16": "uint16_t", "u32": "uint32_t"}.get(t, t)
        return self.k(t) + "*"

    def k(self, t) -> str:
        if isinstance(t, str): return t
        if t[0] == "struct":
            if t[1] not in self.yapi: self.hata(self.satir, f"bilinmeyen tür '{t[1]}'")
            return "S_" + _c(t[1])
        ad = f"L_{self.k(t[1])}" if t[0] == "list" else f"M_{self.k(t[1])}_{self.k(t[2])}_"
        if t not in self.turler:
            if t[0] == "map": self.k(("list", t[1]))
            self.turler[t] = ad
        return ad

    def gec(self): self.n += 1; return f"g{self.n}"
    def uy(self, s, t, bek, ne):
        if t != bek: self.hata(s, f"{ne}: {_ad(bek)} bekleniyordu, {_ad(t)} bulundu")
    def oge(self, t): return "int" if t in _DAR else t
    def dar(self, kod, t, s):
        if t not in _DAR: return kod
        g = self.gec(); return f"({{int64_t {g}={kod}; if((uint64_t){g}>{_DAR[t]}u) sx_panic({s},\"değer {t} aralığı dışında: %lld\",(long long){g}); {g};}})"

    def ara(self, ad):
        for k in reversed(self.kapsam):
            if ad in k: return k[ad]

    def tanim(self, s, ad, t, degis):
        if ad in self.kapsam[-1]: self.hata(s, f"'{ad}' bu blokta zaten tanımlı")
        self.n += 1; c = f"u_{_c(ad)}_{self.n}"; self.kapsam[-1][ad] = (c, t, degis); return c

    def sirali(self, kodlar, turler, kur):
        """C argüman sırasını belirsiz bırakır; SX soldan sağa söz verir."""
        if len(kodlar) < 2 or not any("(" in k for k in kodlar): return kur(kodlar)
        g = [self.gec() for _ in kodlar]
        return "({" + "".join(f"{self.c(t)} {x}={k};" for x, k, t in zip(g, kodlar, turler)) + kur(g) + ";})"

    # -- ifadeler
    def e(self, d, bek=None):
        self.satir = d[1]; return getattr(self, "e_" + d[0])(d, bek)
    def deg(self, d, bek, ne):
        k, t = self.e(d, bek); self.uy(d[1], t, bek, ne); return k
    def e_int(self, d, _): return f"INT64_C({d[2]})", "int"
    def e_float(self, d, _): return d[2], "float"
    def e_bool(self, d, _): return d[2], "bool"
    def e_str(self, d, _): return 'SX_S("' + "".join(chr(b) if 32 <= b < 127 and b not in b'"\\?' else f"\\{b:03o}" for b in d[2]) + '")', "str"

    def e_ad(self, d, _):
        v = self.ara(d[2]) or self.hata(d[1], f"tanımsız ad '{d[2]}'"); return v[0], v[1]

    def e_tekli(self, d, _):
        k, t = self.e(d[3])
        if d[2] == "!": self.uy(d[1], t, "bool", "'!'"); return f"(!{k})", "bool"
        if t == "float": return f"(-{k})", t
        self.uy(d[1], t, "int", "'-'"); return f"sx_sub(0,{k},{d[1]})", t

    def islem(self, s, o, a, b, t, t2):
        if t != t2: self.hata(s, f"'{o}' iki yanda aynı tür ister: {_ad(t)} ve {_ad(t2)}; int(..), float(..) veya str(..) ile çevirin")
        if o in ("==", "!=", "<", "<=", ">", ">="):
            if t not in ("int", "float", "str", "bool") or t == "bool" and o not in ("==", "!="): self.hata(s, f"{_ad(t)} '{o}' ile karşılaştırılamaz")
            if t != "str": return f"({a}{o}{b})", "bool"
            return (f"({'!' if o == '!=' else ''}sx_eq_str({a},{b}))" if o in ("==", "!=") else f"(sx_cmp_str({a},{b}){o}0)"), "bool"
        if t == "str" and o == "+": return f"sx_cat({a},{b})", t
        if t == "float" and o in "+-*/": return f"({a}{o}{b})", t
        if t != "int": self.hata(s, f"'{o}' {_ad(t)} için tanımlı değil")
        return (f"sx_{_AYAK[o]}({a},{b},{s})" if o in _AYAK else f"({a}{o}{b})"), t

    def e_ikili(self, d, _):
        _, s, o, x, y = d
        if o in ("&&", "||"): return f"({self.deg(x, 'bool', o)}{o}{self.deg(y, 'bool', o)})", "bool"
        (a, t), (b, t2) = self.e(x), self.e(y); son = []
        def kur(g): k, r = self.islem(s, o, *g, t, t2); son.append(r); return k
        return self.sirali([a, b], [t, t2], kur), son[0]

    def e_liste(self, d, bek):
        bt = bek[1] if bek and bek[0] == "list" else None
        if not d[2]:
            if not bt: self.hata(d[1], "boş listenin türü yazılmalı: let x: [int] = []")
            return f"{self.k(bek)}_new(0)", bek
        og = [self.e(x, self.oge(bt) if bt else None) for x in d[2]]; bt = bt or og[0][1]; t = ("list", bt); g = self.gec()
        for x, (_, tx) in zip(d[2], og): self.uy(x[1], tx, self.oge(bt), "liste öğesi")
        return f"({{{self.c(t)} {g}={self.k(t)}_new({len(og)});" + "".join(f"{self.k(t)}_push({g},{self.dar(k, bt, d[1])});" for k, _ in og) + f"{g};}})", t

    def e_yapi(self, d, _):
        _, s, ad, ver = d
        if ad not in self.yapi: self.hata(s, f"bilinmeyen yapı '{ad}'")
        alan = self.yapi[ad][1]
        if fark := set(alan) ^ set(ver): self.hata(s, f"{ad}: eksik veya fazla alan: {', '.join(sorted(fark))}")
        t = ("struct", ad); g = self.gec()
        return f"({{{self.c(t)} {g}=sx_alloc(sizeof *{g});" + "".join(f"{g}->f_{_c(a)}={self.deg(x, alan[a], a)};" for a, x in ver.items()) + f"{g};}})", t

    def e_alan(self, d, _):
        k, t = self.e(d[2])
        if t[0] != "struct" or d[3] not in self.yapi[t[1]][1]: self.hata(d[1], f"{_ad(t)} içinde '{d[3]}' alanı yok")
        return f"{k}->f_{_c(d[3])}", self.yapi[t[1]][1][d[3]]

    def e_indeks(self, d, _):
        k, t = self.e(d[2]); s = d[1]
        if t != "str" and t[0] not in ("list", "map"): self.hata(s, f"{_ad(t)} indekslenemez")
        it = t[1] if t[0] == "map" else "int"; i = self.deg(d[3], it, "indeks")
        f = "sx_at" if t == "str" else f"*{self.k(t)}_at"
        return self.sirali([k, i], [t, it], lambda g: f"({f}({g[0]},{g[1]},{s}))"), "int" if t == "str" else self.oge(t[-1])

    def e_dilim(self, d, _):
        k, t = self.e(d[2]); s = d[1]
        if t != "str" and t[0] != "list": self.hata(s, f"{_ad(t)} dilimlenemez")
        a = self.deg(d[3], "int", "dilim"); b = self.deg(d[4], "int", "dilim") if d[4] else None; g, x = self.gec(), self.gec()
        f = "sx_slice" if t == "str" else self.k(t) + "_slice"
        return f"({{{self.c(t)} {g}={k}; int64_t {x}={a}; {f}({g},{x},{b or g + ('.n' if t == 'str' else '->n')},{s});}})", t

    def e_cagri(self, d, bek):
        _, s, ad, arg = d
        if hasattr(self, "b_" + ad): return getattr(self, "b_" + ad)(s, arg, bek)
        if ad in self.cekirdek:
            t = ("list", "float"); self.say(s, ad, arg, 2)
            return self.sirali([self.deg(x, t, ad) for x in arg], [t, t], lambda g: f"sx_kernel_call(sxk_{_c(ad)},{g[0]},{g[1]},{int(self.indirgeme[ad])},{s})"), t
        if ad not in self.fn: self.hata(s, f"tanımsız fonksiyon '{ad}'")
        _, par, don, _ = self.fn[ad]; self.say(s, ad, arg, len(par))
        return self.sirali([self.deg(x, t, f"{ad} '{p}'") for x, (p, t) in zip(arg, par)], [t for _, t in par], lambda g: f"f_{_c(ad)}({','.join(g)})"), don

    # -- yerleşikler
    def say(self, s, ad, arg, n):
        if len(arg) != n: self.hata(s, f"{ad} {n} değer alır, {len(arg)} verildi")
    def basit(self, s, ad, arg, turler, cf, don, satirli=True):
        self.say(s, ad, arg, len(turler)); k = [self.deg(x, t, ad) for x, t in zip(arg, turler)]
        return self.sirali(k, turler, lambda g: f"{cf}({','.join(g + [str(s)] * satirli)})"), don
    def yaz(self, s, arg, f):
        p = []
        for x in arg: p += ["sx_put(%s,%s);" % (f, self.metne(x))]
        return "({" + f"fputc(' ',{f});".join(p) + f"fputc('\\n',{f});}})", "void"
    def metne(self, x):
        k, t = self.e(x)
        if t not in ("int", "float", "bool", "str"): self.hata(x[1], f"{_ad(t)} metne çevrilemez")
        return f"sx_str_{t}({k})"
    def b_print(self, s, a, _): return self.yaz(s, a, "stdout")
    def b_eprint(self, s, a, _): return self.yaz(s, a, "stderr")
    def b_str(self, s, a, _): self.say(s, "str", a, 1); return self.metne(a[0]), "str"
    def b_int(self, s, a, _):
        self.say(s, "int", a, 1); k, t = self.e(a[0])
        if t not in ("int", "float", "str", "bool"): self.hata(s, f"{_ad(t)} int'e çevrilemez")
        return (f"((int64_t){k})" if t in ("int", "bool") else f"sx_{'f2i' if t == 'float' else 'int_str'}({k},{s})"), "int"
    def b_float(self, s, a, _):
        self.say(s, "float", a, 1); k, t = self.e(a[0])
        if t not in ("int", "float", "str"): self.hata(s, f"{_ad(t)} float'a çevrilemez")
        return (f"sx_float_str({k},{s})" if t == "str" else f"((double){k})"), "float"
    def b_len(self, s, a, _):
        self.say(s, "len", a, 1); k, t = self.e(a[0])
        if t == "str": return f"({k}).n", "int"
        if t[0] in ("list", "map"): return f"({k})->n", "int"
        self.hata(s, f"{_ad(t)} uzunluk taşımaz")
    def liste(self, s, ad, x):
        k, t = self.e(x)
        if t[0] != "list": self.hata(s, f"{ad} liste ister, {_ad(t)} verildi")
        return k, t
    def b_push(self, s, a, _):
        self.say(s, "push", a, 2); k, t = self.liste(s, "push", a[0]); o = self.oge(t[1]); v = self.deg(a[1], o, "push")
        return self.sirali([k, v], [t, o], lambda g: f"{self.k(t)}_push({g[0]},{self.dar(g[1], t[1], s)})"), "void"
    def b_pop(self, s, a, _):
        self.say(s, "pop", a, 1); k, t = self.liste(s, "pop", a[0]); return f"{self.k(t)}_pop({k},{s})", self.oge(t[1])
    def b_fill(self, s, a, bek):
        self.say(s, "fill", a, 2); n = self.deg(a[0], "int", "fill"); bt = bek[1] if bek and bek[0] == "list" else None
        v, t = self.e(a[1], self.oge(bt) if bt else None); bt = bt or t; self.uy(s, t, self.oge(bt), "fill"); lt = ("list", bt); self.k(lt)
        return self.sirali([n, v], ["int", t], lambda g: f"{self.k(lt)}_fill({g[0]},{self.dar(g[1], bt, s)},{s})"), lt
    def b_sort(self, s, a, _):
        self.say(s, "sort", a, 1); k, t = self.liste(s, "sort", a[0]); g = self.gec()
        if t[1] not in ("int", "float", "str"): self.hata(s, f"{_ad(t)} sıralanamaz")
        return f"({{{self.c(t)} {g}={k}; if({g}->n) qsort({g}->d,{g}->n,sizeof *{g}->d,sx_srt_{t[1]});}})", "void"
    def b_map(self, s, a, bek):
        self.say(s, "map", a, 0)
        if not bek or bek[0] != "map": self.hata(s, "sözlüğün türü yazılmalı: let m: {str: int} = map()")
        return f"{self.k(bek)}_new()", bek
    def b_has(self, s, a, _):
        self.say(s, "has", a, 2); k, t = self.e(a[0])
        if t[0] != "map": self.hata(s, "has sözlük ister")
        return self.sirali([k, self.deg(a[1], t[1], "has")], [t, t[1]], lambda g: f"{self.k(t)}_has({','.join(g)})"), "bool"
    def b_keys(self, s, a, _):
        self.say(s, "keys", a, 1); k, t = self.e(a[0])
        if t[0] != "map": self.hata(s, "keys sözlük ister")
        return f"{self.k(t)}_keys({k})", ("list", t[1])
    def b_panic(self, s, a, _): self.say(s, "panic", a, 1); g = self.gec(); return f"({{sx_str {g}={self.deg(a[0], 'str', 'panic')}; sx_panic({s},\"%.*s\",(int){g}.n,{g}.p);}})", "void"
    def b_exit(self, s, a, _): self.say(s, "exit", a, 1); return f"exit((int){self.deg(a[0], 'int', 'exit')})", "void"

    # -- deyimler
    def blok(self, b, girinti="  ", ek=None):
        self.kapsam.append(dict(ek or {})); r = "".join(girinti + self.d(x) + "\n" for x in b); self.kapsam.pop(); return "{\n" + r + girinti[2:] + "}"

    def d(self, x):
        k, s = x[0], self.__dict__.__setitem__("satir", x[1]) or x[1]
        if k in ("let", "var"):
            if x[3]: self.c(x[3]); kod = self.deg(x[4], x[3], f"'{x[2]}'"); t = x[3]
            else: kod, t = self.e(x[4])
            if t == "void" or t in _DAR: self.hata(s, f"'{x[2]}' {_ad(t)} türünde olamaz" + ("; u8/u16/u32 yalnız liste öğesidir" if t in _DAR else ""))
            return f"{self.c(t)} {self.tanim(s, x[2], t, k == 'var')}={kod};"
        if k == "ata": return self.ata(*x[1:])
        if k == "if":
            return f"if({self.deg(x[2], 'bool', 'if')}) {self.blok(x[3])}" + (f" else {self.blok(x[4])}" if x[4] else "")
        if k == "while":
            kos = self.deg(x[2], "bool", "while"); self.dongu += 1; b = self.blok(x[3]); self.dongu -= 1; return f"while({kos}) {b}"
        if k == "for": return self.for_(*x[1:])
        if k in ("break", "continue"):
            if not self.dongu: self.hata(s, f"{k} döngü dışında")
            return k + ";"
        if k == "return":
            if x[2] is None: self.uy(s, "void", self.don, "return"); return "return;"
            if self.don == "void": self.hata(s, "bu fonksiyon değer döndürmez")
            return f"return {self.deg(x[2], self.don, 'return')};"
        kod, t = self.e(x[2])
        if x[2][0] != "cagri": self.hata(s, "sonuçsuz ifade; bir çağrı ya da atama bekleniyordu")
        return kod + ";"

    def ata(self, s, h, o, v):
        if h[0] == "ad":
            c, t, degis = self.ara(h[2]) or self.hata(s, f"tanımsız ad '{h[2]}'")
            if not degis: self.hata(s, f"'{h[2]}' let ile tanımlı, değiştirilemez; var kullanın")
            k = self.deg(v, t, f"'{h[2]}'") if not o else None
            if o: b, t2 = self.e(v); k, r = self.islem(s, o, c, b, t, t2); self.uy(s, r, t, "atama")
            return f"{c}={k};"
        if h[0] == "alan":
            k, t = self.e_alan(h, None); g = self.gec(); on, yer = f"{self.c(t)}*{g}=&({k});", f"*{g}"; ham = t
        else:
            nk, nt = self.e(h[2])
            if nt[0] not in ("list", "map"): self.hata(s, f"{_ad(nt)} öğesi değiştirilemez")
            it = nt[1] if nt[0] == "map" else "int"; g, i = self.gec(), self.gec(); ham = nt[-1]; t = self.oge(ham)
            on = f"{self.c(nt)} {g}={nk}; {self.c(it)} {i}={self.deg(h[3], it, 'indeks')};"; yer = f"*{self.k(nt)}_at({g},{i},{s})"
        b, t2 = self.e(v, t); x = self.gec()
        if o: kod, t2 = self.islem(s, o, yer, x, t, t2)
        else: kod = x
        self.uy(s, t2, t, "atama"); kod = self.dar(kod, ham, s)
        if h[0] == "indeks" and nt[0] == "map": son = f"{self.k(nt)}_set({g},{i},{kod});"
        else: y = self.gec(); son = f"{self.c(t)} {y}={kod}; {yer}={y};"
        return f"{{{on} {self.c(t)} {x}={b}; {son}}}"

    def for_(self, s, ad, a, b, govde):
        self.dongu += 1; i = self.gec(); u = self.gec()
        if b is not None:
            x, y = self.deg(a, "int", "for"), self.deg(b, "int", "for"); self.kapsam.append({}); c = self.tanim(s, ad, "int", False)
            r = f"{{int64_t {i}={x},{u}={y}; for(;{i}<{u};{i}++){{const int64_t {c}={i}; {self.blok(govde)}}}}}"
        else:
            k, t = self.e(a)
            if t[0] == "map": k = f"{self.k(t)}_keys({k})"; t = ("list", t[1])
            if t != "str" and t[0] != "list": self.hata(s, f"{_ad(t)} üzerinde dönülemez")
            ot = "int" if t == "str" else self.oge(t[1]); self.kapsam.append({}); c = self.tanim(s, ad, ot, False)
            n, og = (f"{u}.n", f"(uint8_t){u}.p[{i}]") if t == "str" else (f"{u}->n", f"{u}->d[{i}]")
            r = f"{{{self.c(t)} {u}={k}; for(int64_t {i}=0;{i}<{n};{i}++){{{self.c(ot)} {c}={og}; {self.blok(govde)}}}}}"
        self.kapsam.pop(); self.dongu -= 1; return r

    def doner(self, b) -> bool:
        return any(x[0] == "return" or x[0] == "if" and x[4] and self.doner(x[3]) and self.doner(x[4])
                   or x[0] == "ifade" and x[2][0] == "cagri" and x[2][2] in ("panic", "exit") for x in b)

    def uret(self) -> str:
        if "main" not in self.fn: self.hata(1, "fn main() bulunamadı")
        s, par, don, _ = self.fn["main"]
        if [t for _, t in par] not in ([], [("list", "str")]) or don not in ("void", "int"): self.hata(s, "main() veya main(args: [str]) -> int olmalı")
        self.satir = 1; imza, govde = [], []
        for ad, (s, par, don, b) in self.fn.items():
            self.satir, self.don, self.kapsam = s, don, [{}]
            if don in _DAR or any(t in _DAR for _, t in par): self.hata(s, "u8/u16/u32 yalnız liste öğesidir; int kullanın")
            bas = f"static {self.c(don)} f_{_c(ad)}({','.join(f'{self.c(t)} {self.tanim(s, p, t, False)}' for p, t in par) or 'void'})"
            if don != "void" and not self.doner(b): self.hata(s, f"'{ad}' her yolda değer döndürmüyor")
            imza.append(bas + ";"); govde.append(bas + self.blok(b))
        yapilar = []
        for ad, (s, alan) in self.yapi.items():
            self.satir = s
            if not alan: self.hata(s, f"'{ad}' yapısı boş")
            if any(t in _DAR for t in alan.values()): self.hata(s, "u8/u16/u32 yalnız liste öğesidir; int kullanın")
            yapilar.append(f"struct S_{_c(ad)}{{{''.join(f'{self.c(t)} f_{_c(a)};' for a, t in alan.items())}}};")
        hazir = {("list", "str"), ("list", "u8"), ("list", "float")}
        yeni = {t: a for t, a in self.turler.items() if t not in hazir}
        c = ["#define _DEFAULT_SOURCE", _RUNTIME.read_text(encoding="utf-8")]
        c += [f"typedef struct S_{_c(a)} S_{_c(a)};" for a in self.yapi] + [f"typedef struct {a} {a};" for a in yeni.values()]
        for t, a in sorted(yeni.items(), key=lambda x: x[0][0] == "map"):
            c.append(f"SX_LIST({a},{self.c(t[1])})" if t[0] == "list" else f"SX_MAP({a},{self.c(t[1])},{self.c(t[2])},sx_hash_{t[1]},sx_eq_{t[1]},{self.k(('list', t[1]))})")
        c += yapilar + [f"void sxk_{_c(a)}(const float*,const float*,float*,size_t);" for a in self.cekirdek] + imza + govde
        cag = "f_main(a)" if self.fn["main"][1] else "f_main()"
        c.append("int main(int n,char**v){sx_file=SX_DOSYA; L_str*a=L_str_new(n); for(int i=1;i<n;i++) L_str_push(a,(sx_str){v[i],(int64_t)strlen(v[i])}); "
                 + (f"return (int){cag};" if self.fn["main"][2] == "int" else f"{cag}; return 0;") + "}")
        return "\n".join(c)


_S = "str"; _LS = ("list", "str"); _B = ("list", "u8")
for _a, (_t, _f, _r, _l) in {
    "read": ([_S], "sx_read", _S, 1), "write": ([_S, _S], "sx_write", "void", 1), "exists": ([_S], "sx_exists", "bool", 1),
    "is_dir": ([_S], "sx_is_dir", "bool", 1), "is_link": ([_S], "sx_is_link", "bool", 1), "mkdir": ([_S], "sx_mkdir", "void", 1), "list_dir": ([_S], "sx_list_dir", _LS, 1),
    "rename": ([_S, _S], "sx_rename", "void", 1), "split": ([_S, _S], "sx_split", _LS, 1), "join": ([_LS, _S], "sx_join", _S, 0),
    "find": ([_S, _S], "sx_find", "int", 0), "trim": ([_S], "sx_trim", _S, 0), "chr": (["int"], "sx_chr", _S, 1),
    "bytes": ([_S], "sx_bytes", _B, 0), "text": ([_B], "sx_text", _S, 0), "clock": ([], "sx_clock", "float", 0),
    **{x: (["float"], x, "float", 0) for x in ("sqrt", "floor", "ceil", "exp", "log", "sin", "cos")}, "pow": (["float", "float"], "pow", "float", 0),
}.items():
    setattr(Uretici, "b_" + _a, lambda self, s, a, _, ad=_a, t=_t, f=_f, r=_r, l=_l: self.basit(s, ad, a, t, f, r, bool(l)))


def _cekirdek_c(yol: Path):
    """Çekirdeğin doğrulanmış skaler C'si; sembolleri program içinde çakışmasın diye yeniden adlandırılır."""
    kok = str(Path(__file__).resolve().parents[2])
    if kok not in sys.path: sys.path.insert(0, kok)
    from synaxc import SynaxCodeGenerator
    from synax.parser import lower_to_synax_ir
    ir = lower_to_synax_ir(yol.read_text(encoding="utf-8")); ad = _c(ir.name)
    return ir.name, f"#define synax_kernel sxk_{ad}\n#define synax_kernel_tracked sxkt_{ad}\n" + SynaxCodeGenerator.emit_scalar_variant(ir), bool(ir.is_reduction)


def c_uret(yol: Path) -> tuple[str, dict]:
    u = Uretici(Cozumleyici(yol.read_text(encoding="utf-8"), str(yol))); return u.uret(), u.cekirdek


def derle(yol: Path, cikti: Path) -> None:
    kod, cekirdek = c_uret(yol)
    # Windows'ta clang MSVC hedeflidir; çalışma zamanı mingw gcc ister
    cc = next(filter(None, map(shutil.which, ("gcc", "clang") if os.name == "nt" else ("clang", "gcc"))), None)
    if not cc: raise SxHatasi("clang veya gcc bulunamadı")
    with tempfile.TemporaryDirectory() as g:
        dosyalar = []
        for i, k in enumerate([kod, *cekirdek.values()]):
            p = Path(g) / f"{i}.c"; p.write_text(k, encoding="utf-8"); dosyalar.append(str(p))
        tirnak = str(yol).replace("\\", "\\\\").replace('"', '\\"')
        r = subprocess.run([cc, "-std=gnu11", "-O2", "-w", "-ffp-contract=off", f'-DSX_DOSYA="{tirnak}"', *shlex.split(os.environ.get("SX_CFLAGS", "")), *dosyalar, "-lm", "-o", str(cikti)], capture_output=True, text=True)
        if r.returncode: raise SxHatasi(f"derleyici iç hatası, lütfen bildirin:\n{r.stderr[:2000]}")


def calistir(yol: Path, arg: list[str]) -> int:
    with tempfile.TemporaryDirectory() as g:
        ikili = Path(g) / "program"; derle(yol, ikili)
        return subprocess.run([str(ikili), *arg]).returncode


def komut(ad: str, argv: list[str]) -> int | None:
    """`synax run|check|build` için program dosyalarını işler; dosya tek çekirdekse None döner."""
    if not argv or not argv[0].endswith(".sx") or not Path(argv[0]).is_file(): return None
    yol = Path(argv[0])
    if not program_mu(yol.read_text(encoding="utf-8")): return None
    try:
        if ad == "run": return calistir(yol, argv[1:])
        if ad == "check": c_uret(yol); print(f"✓ {yol}: tür denetimi temiz"); return 0
        if argv[1:] and (len(argv) != 3 or argv[1] != "-o"): raise SxHatasi("kullanım: synax build dosya.sx [-o çıktı]")
        cikti = Path(argv[2]) if argv[1:] else Path(yol.stem)
        derle(yol, cikti); print(f"✓ {cikti}"); return 0
    except SxHatasi as e: print(e, file=sys.stderr); return 1
