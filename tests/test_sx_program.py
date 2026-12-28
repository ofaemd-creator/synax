import os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "src"), str(KOK)]
from synax import program


@unittest.skipIf(os.name == "nt" or not (shutil.which("clang") or shutil.which("gcc")), "POSIX ve C derleyicisi gerekir")
class SxProgram(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.g = Path(t.name)

    def kos(self, kod, *arg):
        p = self.g / "t.sx"; p.write_text(kod, encoding="utf-8"); program.derle(p, self.g / "t")
        return subprocess.run([self.g / "t", *arg], capture_output=True, text=True, timeout=60)

    def govde(self, kod): return self.kos("fn main() {\n" + kod + "\n}")
    def cikti(self, kod, bek): r = self.govde(kod); self.assertEqual((r.stdout, r.stderr, r.returncode), (bek, "", 0))

    def test_synax2_dosyasina_karismaz(self):
        self.assertFalse(program.program_mu("// not\nsynax 2.0\nprogram a {\n  fn f() { return 1 }\n}"))
        self.assertFalse(program.program_mu("program a {\n  fn f() { return 1 }\n}"))
        self.assertTrue(program.program_mu("fn main() { print(1) }"))
        for f in (KOK / "programs").glob("*.sx"): self.assertTrue(program.program_mu(f.read_text(encoding="utf-8")), f)

    def test_dil(self):
        self.cikti('for i in 0..3 { if i == 1 { continue } print(i) }', "0\n2\n")
        self.cikti('var i = 10 while i > 0 { i -= 3 if i < 5 { break } } print(i)', "4\n")
        self.cikti('print(2 + 3 * 4, (2 + 3) * 4, 1 << 4 | 1, 7 & 3 == 3, -7 / 2)', "14 20 17 true -3\n")
        self.cikti('let l = [3, 1, 2] sort(l) for x in l { print(x) } print(len(l[1..]), pop(l))', "1\n2\n3\n2 3\n")
        self.cikti('var m: {int: [str]} = map() m[5] = ["a"] push(m[5], "b") print(join(m[5], "-"), has(m, 6))', "a-b false\n")
        self.cikti(r'print(int("42") + 1, float("1.5"), str(7) + "ş", trim(" a \n"), "\x41\"")', '43 1.5 7ş a A"\n')
        self.cikti('let a = 1 if true { let a = a + 1 print(a) } print(a)', "2\n1\n")
        self.cikti('for c in "ab" { print(c) } print("b" < "a", "ab" == "ab", find("şok", "k"))', "97\n98\nfalse true 3\n")
        self.cikti('var m: {int: int} = map() for i in 0..1000 { m[i * 7] = i } var t = 0 for k in m { t += m[k] } print(t, len(m))', "499500 1000\n")

    def test_soldan_saga(self):
        r = self.kos('fn y(l: [int], n: int) -> int { push(l, n) return n }\nfn f(a: int, b: int, c: int) -> int { return a - b - c }\n'
                     'fn main() { let l: [int] = [] let r = f(y(l, 1), y(l, 2), y(l, 3)) + y(l, 4) * y(l, 5) print(r, l[0], l[1], l[2], l[3], l[4]) }')
        self.assertEqual(r.stdout, "16 1 2 3 4 5\n")

    def test_yapi_ozyineleme_turkce_ad(self):
        r = self.kos('struct Düğüm { değer: int, alt: [Düğüm] }\nfn topla(d: Düğüm) -> int { var t = d.değer for a in d.alt { t += topla(a) } return t }\n'
                     'fn main(args: [str]) -> int { let k = Düğüm{değer: 1, alt: [Düğüm{değer: 5, alt: []}]} k.değer += 1 print(topla(k), args[0]) return 3 }', "ek")
        self.assertEqual((r.stdout, r.returncode), ("7 ek\n", 3))

    def test_calisma_hatalari(self):
        for kod, ileti in (("let l = [1]\nprint(l[1])", "t.sx:3: çalışma hatası: indeks 1"), ("var x = 9223372036854775807\nx += 1", "taşması"),
                           ("let z = 0 print(1 / z)", "sıfıra bölme"), ("let u: [u8] = [255] u[0] += 1", "u8 aralığı"), ('print("ab"[1..5])', "dilim"),
                           ('print(int("4x"))', "tamsayı değil"), ('print(read("/yok/dosya"))', "okunamadı"), ('panic("dur")', "dur"),
                           ("var m: {str: int} = map() print(m[\"a\"])", "anahtar yok"), ("print(int(1.0 / 0.0))", "sığmıyor"),
                           ("let l: [int] = fill(2305843009213693953, 0) print(len(l))", "bellek yetmedi")):
            r = self.govde(kod); self.assertEqual(r.returncode, 101, kod); self.assertIn(ileti, r.stderr)

    def test_derleme_hatalari(self):
        for kod, ileti in (('let x: int = "a"', "int bekleniyordu, str"), ("let x = 1 x = 2", "let ile tanımlı"), ("print(y)", "tanımsız ad"), ("1 + 2", "sonuçsuz"),
                           ("print(1 + 1.0)", "aynı tür"), ("let l = []", "türü yazılmalı"), ("break", "döngü dışında"), ("let a = 1 let a = 2", "zaten tanımlı"),
                           ("if 1 { }", "bool bekleniyordu"), ("print(1 < 2 < 3)", "zincirlenemez"), ("f()", "tanımsız fonksiyon"), ("let x = @", "beklenmeyen karakter"), ("let x: Yok = 1", "bilinmeyen tür")):
            with self.assertRaises(program.SxHatasi, msg=kod) as h: self.govde(kod)
            self.assertIn(ileti, str(h.exception)); self.assertRegex(str(h.exception), r"t\.sx:\d+: ")
        with self.assertRaisesRegex(program.SxHatasi, "her yolda"): self.kos("fn f(a: int) -> int { if a > 0 { return 1 } }\nfn main() { }")

    def test_dosya_ve_cekirdek(self):
        shutil.copy(KOK / "deploy/sovereign-llm/aktivasyon.sx", self.g)
        r = self.kos('use kernel "aktivasyon.sx"\nfn main(args: [str]) { mkdir(args[0] + "/a/b") write(args[0] + "/a/b/ş.txt", "x\\x00y") '
                     'for d in list_dir(args[0] + "/a/b") { print(d, len(read(args[0] + "/a/b/" + d))) } print(is_dir(args[0] + "/a"), exists("/yok")) '
                     'print(aktivasyon([2.0], [0.5])[0]) }', str(self.g))
        self.assertEqual(r.stdout, "ş.txt 3\ntrue false\n3.0\n", r.stderr)

    def test_indirgeyen_cekirdek(self):
        shutil.copy(KOK / "examples/dendritic_summation.sx", self.g)
        r = self.kos('use kernel "dendritic_summation.sx"\nfn main() { let a = fill(100, 0.5) print(len(dendritic_summation(a, a)), len(dendritic_summation([], []))) }')
        self.assertEqual(r.stdout, "1 0\n", r.stderr)

    def test_smz(self):
        smz = self.g / "smz"; program.derle(KOK / "programs/smz.sx", smz); d = self.g / "örnek"; (d / "alt").mkdir(parents=True); (d / "boş").mkdir()
        (d / "ders.txt").write_text("Şok, dokuların yetersiz perfüzyonudur. " * 300, encoding="utf-8"); (d / "alt/ikili").write_bytes(os.urandom(3000)); (d / "sıfır").touch()
        calis = lambda *a: subprocess.run([smz, *map(str, a)], capture_output=True, text=True, timeout=60)
        a = self.g / "a.smz"; r = calis("paketle", a, d); self.assertEqual(r.returncode, 0, r.stderr); self.assertLess(a.stat().st_size, 3600)
        r = calis("ac", a, self.g / "geri"); self.assertEqual(r.returncode, 0, r.stderr)
        harita = lambda k: {p.relative_to(k).as_posix(): p.read_bytes() if p.is_file() else None for p in k.rglob("*")}
        self.assertEqual(harita(d), harita(self.g / "geri" / "örnek"))
        self.assertIn("zaten var", calis("ac", a, self.g / "geri").stderr)
        v = bytearray(a.read_bytes()); v[40] ^= 1; (self.g / "b.smz").write_bytes(v); r = calis("ac", self.g / "b.smz", self.g / "x")
        self.assertIn("arşiv bozuk", r.stderr); self.assertFalse((self.g / "x").exists())
        v = bytearray(a.read_bytes()); v[9] = 255; (self.g / "b.smz").write_bytes(v)
        self.assertIn("imkânsız uzunluk", calis("ac", self.g / "b.smz", self.g / "x").stderr)
        # arşivdeki yol hedef klasörün dışına çıkamaz
        kaynak = (KOK / "programs/smz.sx").read_text(encoding="utf-8").replace("let ad = son_ad(y)", 'let ad = "../kaçak"').replace('if !guvenli(ad) { panic("arşive', 'if false { panic("arşive')
        self.assertIn('"../kaçak"', kaynak); k = self.g / "k.sx"; k.write_text(kaynak, encoding="utf-8"); program.derle(k, self.g / "k")
        subprocess.run([self.g / "k", "paketle", self.g / "k.smz", d / "ders.txt"], check=True, capture_output=True)
        self.assertIn("güvensiz yol", calis("ac", self.g / "k.smz", self.g / "x").stderr); self.assertFalse((self.g / "kaçak").exists())


class Synax2Sinir(unittest.TestCase):
    def test_python_icine_kacamaz(self):
        from synax.program_runtime import SynaxProgramRuntime, SynaxRuntimeError
        r = SynaxProgramRuntime(tempfile.gettempdir())
        for kod in ("().__class__.__base__.__subclasses__()", "fs._funcs", '"{0.__class__}".format(1)', "[x for x in [1]]", "str.mro()", 'f"{().__class__}"'):
            with self.assertRaises(SynaxRuntimeError, msg=kod): r.execute(f"print({kod})")
        self.assertEqual(r.execute('let a = [1, 2]\nprint(a[1] * 3, len(a), "x".upper())').outputs, ["6 2 X"])


if __name__ == "__main__":
    unittest.main()
