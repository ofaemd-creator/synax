import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from synax.smz_folder_app import SMZVaultArchive


class SMZFolderAppTests(unittest.TestCase):
    def test_add_browse_preview_extract_and_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            arch = tmp_p / "test.smz.zip"
            vault = SMZVaultArchive(arch)

            res = vault.add_bytes([
                ("belgeler/not.txt", ("SYNAX sıkıştırılmış klasör testi.\n" * 20).encode("utf-8")),
                ("gorsel/ikon.svg", b'<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"></svg>'),
            ])
            self.assertEqual(res["added"], 2)
            self.assertGreater(res["stats"]["saved_pct"], 50.0)

            root_listing = vault.list_dir("")
            names = [i["name"] for i in root_listing["items"]]
            self.assertEqual(names, ["belgeler", "gorsel"])

            sub = vault.list_dir("belgeler")
            self.assertEqual(sub["items"][0]["name"], "not.txt")

            raw, mime = vault.read_file_bytes("gorsel/ikon.svg")
            self.assertIn(b"<svg", raw)
            self.assertIn("svg", mime)

            out_dir = tmp_p / "extracted"
            ext = vault.extract("belgeler/not.txt", out_dir)
            self.assertEqual(ext["extracted"], 1)
            self.assertTrue((out_dir / "not.txt").exists())

            vault.delete("gorsel")
            after = [i["name"] for i in vault.list_dir("")["items"]]
            self.assertEqual(after, ["belgeler"])


if __name__ == "__main__":
    unittest.main()
