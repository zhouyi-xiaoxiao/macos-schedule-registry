import plistlib
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from macos_schedule_registry.parsers import format_cadence, parse_crontab, parse_plist, parse_plist_dir

class ParserTests(unittest.TestCase):
    def plist(self, data):
        td = tempfile.TemporaryDirectory(); p = Path(td.name) / "job.plist"; p.write_bytes(plistlib.dumps(data)); self.addCleanup(td.cleanup); return p
    def test_interval(self):
        e = parse_plist(self.plist({"Label": "org.example.interval", "StartInterval": 300, "RunAtLoad": True, "ProgramArguments": ["/usr/bin/true"]}))
        self.assertEqual(e.cadence, "every 5 minutes"); self.assertEqual(e.cadence_seconds, 300); self.assertTrue(e.run_at_load)
    def test_interval_hours(self): self.assertEqual(format_cadence(7200), "every 2 hours")
    def test_interval_days(self): self.assertEqual(format_cadence(86400), "every 1 day")
    def test_interval_seconds(self): self.assertEqual(format_cadence(7), "every 7 seconds")
    def test_calendar_single(self):
        e = parse_plist(self.plist({"Label": "org.example.single", "StartCalendarInterval": {"Hour": 8, "Minute": 30}})); self.assertIn("Hour=8", e.cadence); self.assertIn("Minute=30", e.cadence)
    def test_calendar_list(self):
        e = parse_plist(self.plist({"Label": "org.example.list", "StartCalendarInterval": [{"Weekday": 1}, {"Weekday": 5}]})); self.assertIn("Weekday=1", e.cadence); self.assertIn("Weekday=5", e.cadence)
    def test_keepalive(self): self.assertEqual(parse_plist(self.plist({"KeepAlive": True})).cadence, "resident (KeepAlive)")
    def test_watch_paths_string(self):
        e = parse_plist(self.plist({"WatchPaths": "fixtures/input"})); self.assertEqual(e.watch_paths, ["fixtures/input"]); self.assertEqual(e.cadence, "when watched paths change")
    def test_watch_paths_list(self):
        e = parse_plist(self.plist({"WatchPaths": ["a", "b"]})); self.assertEqual(e.watch_paths, ["a", "b"])
    def test_program_and_arguments(self):
        e = parse_plist(self.plist({"Program": "/usr/bin/true", "ProgramArguments": ["--flag"]})); self.assertEqual(e.target, "/usr/bin/true"); self.assertEqual(e.arguments, ["--flag"])
    def test_label_fallback(self): self.assertEqual(parse_plist(self.plist({})).label, "job")
    def test_disabled(self): self.assertFalse(parse_plist(self.plist({"Disabled": True})).enabled)
    def test_paths_and_metadata(self):
        e = parse_plist(self.plist({"StandardOutPath": "out.log", "StandardErrorPath": "err.log", "WorkingDirectory": "fixtures", "ThrottleInterval": 9})); self.assertEqual(e.stdout_path, "out.log"); self.assertEqual(e.stderr_path, "err.log"); self.assertEqual(e.throttle_interval, 9)
    def test_invalid_resilience(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.plist"; p.write_text("not plist", encoding="utf-8"); entries, errors = parse_plist_dir(td); self.assertEqual(entries, []); self.assertEqual(len(errors), 1)
    def test_missing_directory(self):
        entries, errors = parse_plist_dir("does-not-exist"); self.assertFalse(entries); self.assertTrue(errors)
    def test_cron_five_fields(self):
        entries, errors = parse_crontab("*/5 * * * * /usr/bin/true --x\n"); self.assertFalse(errors); self.assertEqual(entries[0].label, "cron:1"); self.assertEqual(entries[0].program, "/usr/bin/true"); self.assertIn("*/5", entries[0].cadence)
    def test_cron_macros(self):
        entries, _ = parse_crontab("@daily /usr/bin/true\n@reboot /usr/bin/true\n"); self.assertEqual(entries[0].cadence, "every day"); self.assertEqual(entries[1].cadence, "at reboot")
    def test_cron_comments_blank(self): self.assertEqual(len(parse_crontab("# hi\n\n")[0]), 0)
    def test_cron_invalid(self):
        entries, errors = parse_crontab("0 0 * /usr/bin/true\n@daily\n"); self.assertEqual(len(entries), 0); self.assertEqual(len(errors), 2)
