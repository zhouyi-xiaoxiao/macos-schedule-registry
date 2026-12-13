import re
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

ROOT = Path(__file__).resolve().parents[1]
class HygieneTests(unittest.TestCase):
    def files(self): return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts]
    def test_no_absolute_user_paths(self):
        for path in self.files(): self.assertNotIn("/" + "Users/", path.read_text(encoding="utf-8", errors="ignore"), path.name)
    def test_no_synthetic_secret_shapes(self):
        pattern = re.compile(r"(?:AK" + "IA|" + "ghp" + r"_|sk-[A-Za-z0-9])")
        for path in self.files(): self.assertIsNone(pattern.search(path.read_text(encoding="utf-8", errors="ignore")), path.name)
    def test_citation_basics(self):
        text = (ROOT / "CITATION.cff").read_text(encoding="utf-8"); self.assertIn("cff-version: 1.2.0", text); self.assertIn("title:", text); self.assertIn("authors:", text)
    def test_fixture_count(self): self.assertGreaterEqual(len(list((ROOT / "examples/plists").glob("*.plist"))), 4)
