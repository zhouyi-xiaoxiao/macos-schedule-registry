import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from macos_schedule_registry.cli import main
from macos_schedule_registry.models import RegistrySnapshot, ScheduleEntry
from macos_schedule_registry.renderer import diff_snapshots, render_json, render_markdown

class RenderTests(unittest.TestCase):
    def setUp(self): self.entry = ScheduleEntry(label="org.example.demo", source="launchd", program="/usr/bin/true", cadence="every 5 minutes")
    def test_markdown(self):
        out = render_markdown(RegistrySnapshot([self.entry])); self.assertIn("# Schedule registry", out); self.assertIn("org.example.demo", out); self.assertIn("every 5 minutes", out)
    def test_json_roundtrip_shape(self):
        data = json.loads(render_json(RegistrySnapshot([self.entry]))); self.assertEqual(data["entries"][0]["label"], "org.example.demo")
    def test_diff_added(self):
        d = diff_snapshots(RegistrySnapshot([]), RegistrySnapshot([self.entry])); self.assertEqual(d["added"][0]["label"], "org.example.demo")
    def test_diff_removed(self):
        d = diff_snapshots(RegistrySnapshot([self.entry]), RegistrySnapshot([])); self.assertEqual(d["removed"][0]["label"], "org.example.demo")
    def test_diff_changed(self):
        newer = ScheduleEntry(label="org.example.demo", source="launchd", program="/usr/bin/true", cadence="every hour")
        self.assertEqual(len(diff_snapshots(RegistrySnapshot([self.entry]), RegistrySnapshot([newer]))["changed"]), 1)
    def run_cli(self, args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): rc = main(args)
        return rc, buf.getvalue()
    def test_help(self):
        with self.assertRaises(SystemExit) as cm: main(["--help"])
        self.assertEqual(cm.exception.code, 0)
    def test_demo(self):
        rc, out = self.run_cli(["demo"]); self.assertEqual(rc, 0); self.assertIn("demo.timer", out)
    def test_scan_markdown(self):
        rc, out = self.run_cli(["scan", "--plist-dir", "examples/plists", "--crontab", "examples/sample.crontab"]); self.assertEqual(rc, 0); self.assertIn("org.example.interval", out); self.assertIn("cron:2", out)
    def test_scan_json_output(self):
        rc, out = self.run_cli(["scan", "--plist-dir", "examples/plists", "--format", "json"]); self.assertEqual(rc, 0); self.assertGreater(len(json.loads(out)["entries"]), 0)
    def test_scan_to_file_and_diff(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "snapshot.json"; rc, out = self.run_cli(["scan", "--plist-dir", "examples/plists", "--format", "json", "--output", str(path)]); self.assertEqual(rc, 0); self.assertEqual(out, ""); rc, out = self.run_cli(["diff", str(path), str(path)]); self.assertEqual(rc, 0); self.assertEqual(json.loads(out), {"added": [], "changed": [], "removed": []})
    def test_lint(self):
        rc, out = self.run_cli(["lint", "--plist-dir", "examples/plists"]); self.assertEqual(rc, 0); self.assertIn("launch-lint", out)
