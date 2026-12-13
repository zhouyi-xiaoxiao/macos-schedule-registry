"""Command-line interface for sched-registry."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from .analyzer import analyze
from .models import RegistrySnapshot, ScheduleFinding, ScheduleEntry
from .parsers import parse_crontab, parse_plist_dir
from .renderer import diff_snapshots, render_json, render_markdown

def _snapshot(plist_dir=None, crontab=None):
    entries, errors = parse_plist_dir(plist_dir) if plist_dir else ([], [])
    if crontab:
        try: cron_entries, cron_errors = parse_crontab(Path(crontab).read_text(encoding="utf-8"))
        except OSError as exc: cron_entries, cron_errors = [], [str(exc)]
        entries.extend(cron_entries); errors.extend(cron_errors)
    findings = analyze(entries) + [ScheduleFinding("warning", "parse-error", error) for error in errors]
    return RegistrySnapshot(entries, findings, datetime.now(timezone.utc).isoformat(), [str(plist_dir)] if plist_dir else [], str(crontab) if crontab else None)

def _load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return RegistrySnapshot([ScheduleEntry(**x) for x in data.get("entries", [])], [ScheduleFinding(**x) for x in data.get("findings", [])], data.get("generated_at"), data.get("source_dirs", []), data.get("crontab_path"))

def demo():
    import plistlib
    with TemporaryDirectory() as td:
        path = Path(td) / "demo.plist"
        path.write_bytes(plistlib.dumps({"Label": "demo.timer", "ProgramArguments": ["/usr/bin/true"], "StartInterval": 300, "RunAtLoad": True}))
        print(render_markdown(_snapshot(td)), end="")
    return 0

def main(argv=None):
    parser = argparse.ArgumentParser(prog="sched-registry", description="Read-only launchd and crontab schedule auditor")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="scan plist directory and optional crontab"); scan.add_argument("--plist-dir", type=Path); scan.add_argument("--crontab", type=Path); scan.add_argument("--format", choices=("markdown", "json"), default="markdown"); scan.add_argument("--output", type=Path)
    diff = sub.add_parser("diff", help="diff two JSON snapshots"); diff.add_argument("old", type=Path); diff.add_argument("new", type=Path)
    lint = sub.add_parser("lint", help="scan and return nonzero when errors are found"); lint.add_argument("--plist-dir", type=Path); lint.add_argument("--crontab", type=Path); lint.add_argument("--format", choices=("text", "json"), default="text")
    sub.add_parser("demo", help="render a synthetic example")
    args = parser.parse_args(argv)
    if args.command == "demo": return demo()
    if args.command in ("scan", "lint"):
        snap = _snapshot(args.plist_dir, args.crontab)
        if args.command == "scan": output = render_json(snap) if args.format == "json" else render_markdown(snap)
        elif args.format == "json": output = json.dumps([f.to_dict() for f in snap.findings], indent=2) + "\n"
        else: output = "\n".join(f"{f.severity}: {f.code}: {f.message}" for f in snap.findings) + ("\n" if snap.findings else "")
        if getattr(args, "output", None): args.output.write_text(output, encoding="utf-8")
        else: print(output, end="")
        return 1 if args.command == "lint" and any(f.severity == "error" for f in snap.findings) else 0
    if args.command == "diff": print(json.dumps(diff_snapshots(_load(args.old), _load(args.new)), indent=2, sort_keys=True)); return 0
    return 2

if __name__ == "__main__": sys.exit(main())
