"""Data models for schedule registry snapshots."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

@dataclass
class ScheduleEntry:
    label: str
    source: str
    path: Optional[str] = None
    program: Optional[str] = None
    arguments: List[str] = field(default_factory=list)
    cadence: str = "unspecified"
    cadence_seconds: Optional[int] = None
    enabled: bool = True
    run_at_load: bool = False
    keep_alive: bool = False
    throttle_interval: Optional[int] = None
    watch_paths: List[str] = field(default_factory=list)
    stdout_path: Optional[str] = None
    stderr_path: Optional[str] = None
    working_directory: Optional[str] = None
    raw_schedule: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def target(self) -> Optional[str]:
        return self.program or (self.arguments[0] if self.arguments else None)

    def to_dict(self) -> Dict[str, Any]:
        return {"label": self.label, "source": self.source, "path": self.path,
                "program": self.program, "arguments": list(self.arguments),
                "cadence": self.cadence, "cadence_seconds": self.cadence_seconds,
                "enabled": self.enabled, "run_at_load": self.run_at_load,
                "keep_alive": self.keep_alive, "throttle_interval": self.throttle_interval,
                "watch_paths": list(self.watch_paths), "stdout_path": self.stdout_path,
                "stderr_path": self.stderr_path, "working_directory": self.working_directory,
                "raw_schedule": self.raw_schedule, "metadata": self.metadata}

@dataclass
class ScheduleFinding:
    severity: str
    code: str
    message: str
    labels: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {"severity": self.severity, "code": self.code, "message": self.message,
                "labels": list(self.labels), "details": self.details}

@dataclass
class RegistrySnapshot:
    entries: List[ScheduleEntry] = field(default_factory=list)
    findings: List[ScheduleFinding] = field(default_factory=list)
    generated_at: Optional[str] = None
    source_dirs: List[str] = field(default_factory=list)
    crontab_path: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {"generated_at": self.generated_at, "source_dirs": self.source_dirs,
                "crontab_path": self.crontab_path,
                "entries": [e.to_dict() for e in self.entries],
                "findings": [f.to_dict() for f in self.findings]}
