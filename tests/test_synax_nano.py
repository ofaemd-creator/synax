import re
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
NANO_SKILL_FILES = sorted(SKILLS_DIR.glob("synax-nano-*/SKILL.md"))
IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
FRONTMATTER_RE = re.compile(r"\A---\n([\s\S]*?)\n---\n")


class TestSynaxNanoSkills(unittest.TestCase):
    def test_at_least_ten_nano_skills_exist(self):
        self.assertGreaterEqual(len(NANO_SKILL_FILES), 10)

    def test_frontmatter_and_hygiene_rules(self):
        for skill_file in NANO_SKILL_FILES:
            folder_name = skill_file.parent.name
            text = skill_file.read_text(encoding="utf-8")
            lines = text.splitlines()

            with self.subTest(skill=folder_name):
                # 1. YAML frontmatter present with non-empty name & description
                m = FRONTMATTER_RE.match(text)
                self.assertIsNotNone(m, f"{skill_file}: missing YAML frontmatter")
                meta = yaml.safe_load(m.group(1))
                self.assertIsInstance(meta, dict, f"{skill_file}: invalid YAML mapping")
                name = str(meta.get("name") or "").strip()
                desc = str(meta.get("description") or "").strip()
                self.assertTrue(name, f"{skill_file}: empty name")
                self.assertTrue(desc, f"{skill_file}: empty description")

                # 2. name matches folder name
                self.assertEqual(name, folder_name, f"{skill_file}: name != folder name")

                # 3. Under 60 lines
                self.assertLess(len(lines), 60, f"{skill_file}: {len(lines)} lines (>= 60)")

                # 4. No 'replac' (case-insensitive)
                self.assertNotIn("replac", text.lower(), f"{skill_file}: forbidden 'replac' claim found")

                # 5. No unsourced '%' ratios
                self.assertNotIn("%", text, f"{skill_file}: unsourced '%' percentage found")

                # 6. No raw IPv4 address
                self.assertIsNone(IPV4_RE.search(text), f"{skill_file}: raw IPv4 address found")


if __name__ == "__main__":
    unittest.main()
