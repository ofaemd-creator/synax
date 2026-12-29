import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from synax import cli
from synax.program_runtime import SynaxProgramRuntime, SynaxRuntimeError, emit_polyglot


class SynaxV2RuntimeTests(unittest.TestCase):
    def test_loops_functions_and_immutability(self):
        src = """
        synax 2.0
        program loop_test {
          fn sum_to(n) {
            mut acc = 0
            for i in 1..n {
              acc = acc + i
            }
            return acc
          }
          let total = sum_to(6)
          mut k = 0
          while k < 4 {
            k = k + 1
          }
          if total == 15 {
            print("SUM_OK", total, k)
          } else {
            print("SUM_FAIL")
          }
          return total + k
        }
        """
        with tempfile.TemporaryDirectory() as tmp:
            res = SynaxProgramRuntime(workspace_root=tmp).execute(src)
            self.assertEqual(res.program_name, "loop_test")
            self.assertEqual(res.return_value, 19)
            self.assertEqual(res.outputs, ["SUM_OK 15 4"])

            bad_src = "synax 2.0\nprogram imm {\n  let x = 10\n  x = 20\n}"
            with self.assertRaises(SynaxRuntimeError):
                SynaxProgramRuntime(workspace_root=tmp).execute(bad_src)

    def test_sandboxed_fs_smz_and_polyglot(self):
        src = """
        synax 2.0
        program io_smz_test {
          let raw = "SYNAX 2.0 sikistirma ve sinaptik bellek testi " + "abc "
          let packed = smz.zip(raw)
          let unpacked = smz.unzip(packed)
          fs.write("sub/not.txt", unpacked)
          fs.append("sub/not.txt", "|EK")
          let read_back = fs.read("sub/not.txt")
          let arch = smz.pack_zip("sub", "paket.zip")
          let mem = smz.remember("SYNAX 2.0 dosya ve zip motoru calisiyor", "Sistem")
          let hits = smz.recall("dosya zip motoru")
          let py_out = poly.emit("python", "veri_filtre", "Test")
          print(fs.exists("sub/not.txt"), arch["files"], len(hits) > 0, "def veri_filtre" in py_out)
          return read_back
        }
        """
        with tempfile.TemporaryDirectory() as tmp:
            res = SynaxProgramRuntime(workspace_root=tmp).execute(src)
            self.assertTrue(res.return_value.endswith("|EK"))
            self.assertEqual(res.outputs, ["True 1 True True"])
            self.assertTrue((Path(tmp) / "paket.zip").exists())

            escape_src = 'synax 2.0\nprogram esc {\n  fs.read("../etc/passwd")\n}'
            with self.assertRaises(SynaxRuntimeError):
                SynaxProgramRuntime(workspace_root=tmp).execute(escape_src)

    def test_polyglot_emit_all_languages_and_cli(self):
        for lang, marker in [
            ("python", "def demo_mod"),
            ("c", "void demo_mod"),
            ("java", "public class DemoMod"),
            ("html", "<!DOCTYPE html>"),
            ("react", "export function DemoMod"),
        ]:
            code = emit_polyglot(lang, "demo_mod", "Test")
            self.assertIn(marker, code)

        with tempfile.TemporaryDirectory() as tmp:
            prog_path = Path(tmp) / "app.sx"
            prog_path.write_text((ROOT / "examples" / "programs" / "synax_v2_program.sx").read_text(encoding="utf-8"), encoding="utf-8")

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli.main(["run", str(prog_path), "--workspace", tmp])
            self.assertEqual(rc, 0)
            data = json.loads(buf.getvalue())
            self.assertEqual(data["mode"], "synax_2_program")
            self.assertEqual(data["return_value"], 30)

            buf_emit = io.StringIO()
            with redirect_stdout(buf_emit):
                rc_emit = cli.main(["emit", str(prog_path), "--lang", "react"])
            self.assertEqual(rc_emit, 0)
            self.assertIn("export function SynaxV2Showcase", buf_emit.getvalue())


if __name__ == "__main__":
    unittest.main()
