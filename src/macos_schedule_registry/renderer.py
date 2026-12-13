"""Markdown, JSON, and snapshot-diff renderers."""
import json
from typing import Any, Dict, List, Tuple
from .models import RegistrySnapshot

def _cell(value: Any) -> str: return str(value if value not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")

def render_markdown(snapshot: RegistrySnapshot) -> str:
    lines = ["# Schedule registry", "", f"Entries: **{len(snapshot.entries)}**", "", "| Label | Source | Cadence | Target | Enabled | Logs |", "|---|---|---|---|---:|---|"]
    for e in sorted(snapshot.entries, key=lambda x: (x.source, x.label)):
        logs = ", ".join(x for x in (e.stdout_path, e.stderr_path) if x) or "—"
        lines.append("| " + " | ".join(_cell(x) for x in (e.label, e.source, e.cadence, e.target, "yes" if e.enabled else "no", logs)) + " |")
    if snapshot.findings:
        lines += ["", "## Findings", "", "| Severity | Code | Message | Labels |", "|---|---|---|---|"]
        for f in snapshot.findings: lines.append("| " + " | ".join(_cell(x) for x in (f.severity, f.code, f.message, ", ".join(f.labels))) + " |")
    return "\n".join(lines) + "\n"

def render_json(snapshot: RegistrySnapshot, indent: int = 2) -> str: return json.dumps(snapshot.to_dict(), indent=indent, sort_keys=True) + "\n"

def _entry_map(snapshot: RegistrySnapshot) -> Dict[Tuple[str, str], Dict[str, Any]]: return {(e.source, e.label): e.to_dict() for e in snapshot.entries}

def diff_snapshots(old: RegistrySnapshot, new: RegistrySnapshot) -> Dict[str, List[Dict[str, Any]]]:
    before, after = _entry_map(old), _entry_map(new)
    added = [after[k] for k in sorted(after.keys() - before.keys())]
    removed = [before[k] for k in sorted(before.keys() - after.keys())]
    changed = [{"key": list(key), "before": before[key], "after": after[key]} for key in sorted(before.keys() & after.keys()) if before[key] != after[key]]
    return {"added": added, "removed": removed, "changed": changed}
