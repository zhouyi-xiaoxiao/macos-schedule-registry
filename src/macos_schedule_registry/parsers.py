"""Read-only parsers for launchd property lists and crontab text."""
import os
import plistlib
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union
from .models import ScheduleEntry

def _bool(value: Any) -> bool:
    return bool(value) if isinstance(value, (bool, int)) else str(value).lower() in {"1", "true", "yes"}

def _calendar_text(value: Any) -> str:
    parts = []
    for item in value if isinstance(value, list) else [value]:
        if not isinstance(item, dict): continue
        names = [("Weekday", "Weekday"), ("Month", "Month"), ("Day", "Day"), ("Hour", "Hour"), ("Minute", "Minute"), ("Second", "Second")]
        bits = [f"{label}={item[key]}" for key, label in names if key in item]
        parts.append(", ".join(bits) or "calendar event")
    return "calendar: " + "; ".join(parts) if parts else "calendar event"

def format_cadence(interval: Optional[int] = None, calendar: Any = None, keep_alive: bool = False, watch_paths: Optional[Iterable[str]] = None) -> str:
    """Return a compact human-readable cadence description."""
    if interval is not None:
        try: seconds = int(interval)
        except (TypeError, ValueError): seconds = 0
        if seconds > 0:
            for size, name in ((86400, "day"), (3600, "hour"), (60, "minute")):
                if seconds % size == 0:
                    count = seconds // size
                    return f"every {count} {name}{'' if count == 1 else 's'}"
            return f"every {seconds} seconds"
    if calendar is not None: return _calendar_text(calendar)
    if keep_alive: return "resident (KeepAlive)"
    if watch_paths: return "when watched paths change"
    return "unspecified"

def _parse_schedule(data: Dict[str, Any]) -> Tuple[str, Optional[int], Dict[str, Any]]:
    interval, calendar = data.get("StartInterval"), data.get("StartCalendarInterval")
    keep, watches = _bool(data.get("KeepAlive")), data.get("WatchPaths") or []
    if isinstance(watches, str): watches = [watches]
    cadence, seconds = format_cadence(interval, calendar, keep, watches), None
    try:
        if interval is not None and int(interval) > 0: seconds = int(interval)
    except (TypeError, ValueError): pass
    raw = {key: data[key] for key in ("StartInterval", "StartCalendarInterval", "KeepAlive", "WatchPaths", "RunAtLoad", "ThrottleInterval") if key in data}
    return cadence, seconds, raw

def _string(value: Any) -> Optional[str]: return str(value) if value is not None else None

def parse_plist(path: Union[os.PathLike, str]) -> ScheduleEntry:
    """Parse one plist without executing or modifying anything."""
    p = Path(path)
    with p.open("rb") as fh: data = plistlib.load(fh)
    if not isinstance(data, dict): raise ValueError("plist root must be a dictionary")
    label, args = str(data.get("Label") or p.stem), data.get("ProgramArguments") or []
    if isinstance(args, str): args = [args]
    args = [str(x) for x in args]
    program = _string(data.get("Program"))
    watches = data.get("WatchPaths") or []
    if isinstance(watches, str): watches = [watches]
    cadence, seconds, raw = _parse_schedule(data)
    throttle = int(data["ThrottleInterval"]) if str(data.get("ThrottleInterval", "")).isdigit() else None
    return ScheduleEntry(label=label, source="launchd", path=str(p), program=program, arguments=args,
        cadence=cadence, cadence_seconds=seconds, enabled=not _bool(data.get("Disabled")),
        run_at_load=_bool(data.get("RunAtLoad")), keep_alive=_bool(data.get("KeepAlive")),
        throttle_interval=throttle, watch_paths=[str(x) for x in watches],
        stdout_path=_string(data.get("StandardOutPath")), stderr_path=_string(data.get("StandardErrorPath")),
        working_directory=_string(data.get("WorkingDirectory")), raw_schedule=raw,
        metadata={"keys": sorted(str(k) for k in data)})

def parse_plist_dir(directory: Union[os.PathLike, str]) -> Tuple[List[ScheduleEntry], List[str]]:
    """Parse plist files in a directory, returning entries and non-fatal errors."""
    entries, errors, p = [], [], Path(directory)
    if not p.exists(): return entries, [f"directory does not exist: {p}"]
    for path in sorted(p.glob("*.plist")):
        try: entries.append(parse_plist(path))
        except (OSError, ValueError, plistlib.InvalidFileException, UnicodeError) as exc: errors.append(f"{path.name}: {exc}")
    return entries, errors

def parse_crontab(text: str, source: str = "crontab") -> Tuple[List[ScheduleEntry], List[str]]:
    entries, errors = [], []
    for number, original in enumerate(text.splitlines(), 1):
        line = original.strip()
        if not line or line.startswith("#"): continue
        if line.startswith("@"):
            fields = line.split(None, 1)
            if len(fields) != 2: errors.append(f"line {number}: missing command"); continue
            spec, command = fields; cadence = {"@reboot": "at reboot", "@hourly": "every hour", "@daily": "every day", "@weekly": "every week", "@monthly": "every month", "@yearly": "every year"}.get(spec, spec); raw_fields = [spec]
        else:
            fields = line.split(None, 5)
            if len(fields) != 6: errors.append(f"line {number}: expected five schedule fields and a command"); continue
            raw_fields, command = fields[:5], fields[5]; cadence = "cron " + " ".join(raw_fields)
        args = command.split()
        entries.append(ScheduleEntry(label=f"cron:{number}", source=source, program=args[0] if args else None, arguments=args, cadence=cadence, raw_schedule={"expression": " ".join(raw_fields), "line": number}, metadata={"line": number, "command": command}))
    return entries, errors

def read_crontab(path: Union[os.PathLike, str]) -> Tuple[List[ScheduleEntry], List[str]]:
    try: return parse_crontab(Path(path).read_text(encoding="utf-8"), source="crontab")
    except OSError as exc: return [], [str(exc)]
