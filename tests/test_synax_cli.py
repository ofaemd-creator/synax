import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from synax import cli


class SynaxCliTests(unittest.TestCase):
    def test_list_ops(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["list-ops"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["language"], "SYNAX 2.0 (.sx)")
        self.assertIn("relu", data["builtins"])

    def test_check_and_run_showcase(self):
        sx_file = str(ROOT / "examples" / "synax_v1_showcase.sx")
        buf_check = io.StringIO()
        with redirect_stdout(buf_check):
            rc1 = cli.main(["check", sx_file])
        self.assertEqual(rc1, 0)
        c_data = json.loads(buf_check.getvalue())
        self.assertEqual(c_data["kernel"], "synax_v1_showcase")

        buf_run = io.StringIO()
        with redirect_stdout(buf_run):
            rc2 = cli.main(["run", sx_file, "--a", "90,85,70", "--b", "15,20,25"])
        self.assertEqual(rc2, 0)
        r_data = json.loads(buf_run.getvalue())
        self.assertEqual(r_data["status"], "ok")
        self.assertEqual(len(r_data["output"]), 3)


if __name__ == "__main__":
    unittest.main()
