"""Static collision and hygiene analysis for schedule entries."""
import stat
from collections import defaultdict
from pathlib import Path
from typing import Iterable, List
from .models import ScheduleEntry, ScheduleFinding

def _finding(severity, code, message, labels, **details): return ScheduleFinding(severity, code, message, list(labels), details)

def analyze(entries: Iterable[ScheduleEntry]) -> List[ScheduleFinding]:
    rows, findings = list(entries), []
    by_label = defaultdict(list)
    for entry in rows: by_label[entry.label].append(entry)
    for label, group in by_label.items():
        if len(group) > 1: findings.append(_finding("error", "duplicate-label", f"label {label!r} appears more than once", [label]))
    by_log = defaultdict(list)
    for entry in rows:
        for kind, value in (("stdout", entry.stdout_path), ("stderr", entry.stderr_path)):
            if value: by_log[value].append((entry, kind))
        if entry.stdout_path and entry.stderr_path and entry.stdout_path == entry.stderr_path:
            findings.append(_finding("warning", "stdout-stderr-collision", f"stdout and stderr share {entry.stdout_path!r}", [entry.label]))
        target = entry.target
        if target and target.startswith(("/", "./", "../")) and not Path(target).exists():
            findings.append(_finding("warning", "missing-target", f"executable target does not exist: {target}", [entry.label], target=target))
        if target and target.startswith(("/", "./", "../")) and Path(target).exists():
            try:
                mode = Path(target).stat().st_mode
                if not (mode & stat.S_IXUSR): findings.append(_finding("warning", "not-executable", f"target is not executable: {target}", [entry.label]))
                if mode & stat.S_IWOTH: findings.append(_finding("error", "world-writable-target", f"target is world-writable: {target}", [entry.label]))
            except OSError as exc: findings.append(_finding("warning", "target-stat-failed", f"could not inspect target: {exc}", [entry.label]))
        if not entry.run_at_load and not entry.keep_alive and entry.throttle_interval is None:
            findings.append(_finding("info", "launch-lint", "no RunAtLoad, KeepAlive, or ThrottleInterval safeguard is declared", [entry.label]))
    for path, owners in by_log.items():
        labels = [item[0].label for item in owners]
        if len(labels) > 1: findings.append(_finding("warning", "duplicate-log-risk", f"multiple schedules write {path!r}", labels, path=path))
    return findings

def lint(entries: Iterable[ScheduleEntry]) -> List[ScheduleFinding]: return analyze(entries)
