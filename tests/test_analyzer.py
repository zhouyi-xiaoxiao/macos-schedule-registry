import os
import stat
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from macos_schedule_registry.analyzer import analyze
from macos_schedule_registry.models import ScheduleEntry

def entry(label, **kwargs): return ScheduleEntry(label=label, source="launchd", **kwargs)

class AnalyzerTests(unittest.TestCase):
    def test_duplicate_label(self):
        findings = analyze([entry("same"), entry("same")]); self.assertIn("duplicate-label", [f.code for f in findings])
    def test_stdout_stderr_collision(self):
        findings = analyze([entry("one", stdout_path="log.txt", stderr_path="log.txt")]); self.assertIn("stdout-stderr-collision", [f.code for f in findings])
    def test_duplicate_log(self):
        findings = analyze([entry("a", stdout_path="shared.log"), entry("b", stderr_path="shared.log")]); self.assertIn("duplicate-log-risk", [f.code for f in findings])
    def test_missing_absolute_target(self):
        findings = analyze([entry("one", program="/path/that/does/not/exist")]); self.assertIn("missing-target", [f.code for f in findings])
    def test_relative_target_is_not_filesystem_probe(self):
        findings = analyze([entry("one", program="tool-name")]); self.assertNotIn("missing-target", [f.code for f in findings])
    def test_missing_safeguards_lint(self):
        findings = analyze([entry("one")]); self.assertIn("launch-lint", [f.code for f in findings])
    def test_run_at_load_suppresses_lint(self):
        findings = analyze([entry("one", run_at_load=True)]); self.assertNotIn("launch-lint", [f.code for f in findings])
    def test_keepalive_suppresses_lint(self):
        findings = analyze([entry("one", keep_alive=True)]); self.assertNotIn("launch-lint", [f.code for f in findings])
    def test_throttle_suppresses_lint(self):
        findings = analyze([entry("one", throttle_interval=10)]); self.assertNotIn("launch-lint", [f.code for f in findings])
    def test_not_executable(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "script"; p.write_text("echo", encoding="utf-8"); findings = analyze([entry("one", program=str(p))]); self.assertIn("not-executable", [f.code for f in findings])
    def test_world_writable(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "script"; p.write_text("echo", encoding="utf-8"); p.chmod(stat.S_IRWXU | stat.S_IWOTH); findings = analyze([entry("one", program=str(p))]); self.assertIn("world-writable-target", [f.code for f in findings])
    def test_executable_target_clean(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "script"; p.write_text("echo", encoding="utf-8"); p.chmod(stat.S_IRWXU); findings = analyze([entry("one", program=str(p), run_at_load=True)]); self.assertNotIn("not-executable", [f.code for f in findings])
