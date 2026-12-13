"""A read-only launchd and crontab schedule registry."""
from .models import RegistrySnapshot, ScheduleEntry, ScheduleFinding
from .parsers import format_cadence, parse_crontab, parse_plist, parse_plist_dir, read_crontab
from .analyzer import analyze, lint
from .renderer import diff_snapshots, render_json, render_markdown
__version__ = "0.1.0"
__all__ = ["RegistrySnapshot", "ScheduleEntry", "ScheduleFinding", "format_cadence", "parse_crontab", "parse_plist", "parse_plist_dir", "read_crontab", "analyze", "lint", "diff_snapshots", "render_json", "render_markdown"]
