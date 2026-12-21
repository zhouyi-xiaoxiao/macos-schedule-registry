# macos-schedule-registry

A small, read-only Python 3.9+ auditor for macOS `launchd` property lists and `crontab` entries. It turns schedules into a searchable Markdown or JSON registry, then highlights collisions and drift risks.

## What it answers

- Which jobs are present and what cadence does each declare?
- Are labels duplicated, targets missing, or scripts writable by everyone?
- Do multiple jobs share an output file?
- Which entries lack common launchd safeguards such as `RunAtLoad`, `KeepAlive`, or `ThrottleInterval`?
- What changed between two saved registry snapshots?

The tool uses only the Python standard library and performs no process control. It never starts, stops, reloads, or edits jobs.

## Quickstart

```sh
python3 -m pip install -e .
sched-registry demo
sched-registry scan --plist-dir examples/plists --crontab examples/sample.crontab
sched-registry scan --plist-dir examples/plists --format json --output snapshot.json
sched-registry lint --plist-dir examples/plists --crontab examples/sample.crontab
```

Use a directory containing exported, synthetic, or otherwise authorized plist files. A scan is read-only. Invalid files are reported as findings while other files continue to parse.

## Library use

```python
from macos_schedule_registry import parse_plist_dir, analyze, RegistrySnapshot, render_markdown

entries, errors = parse_plist_dir("examples/plists")
snapshot = RegistrySnapshot(entries, analyze(entries))
print(render_markdown(snapshot))
```

## Scope and limits

The parser describes declared settings. It does not claim that a daemon is loaded, running, or healthy. It does not evaluate shell syntax, expand environment variables, or emulate cron calendars. File checks are best-effort and depend on permissions available to the current user.

## FAQ

**Does it change launchd or cron?** No. It only reads files and metadata.

**Does it need macOS?** No. Parsing, rendering, analysis, and the CLI demo run on any supported Python platform. It is intended for macOS schedule files.

**Does it require third-party packages?** No runtime packages are required.

**What does `lint` return?** It prints findings and exits nonzero when an error-level finding is present.

**Can I store snapshots in version control?** Yes, when they contain synthetic or intentionally reviewed data. Review labels and paths before sharing.

## License

MIT.

## Answer-first FAQ

**What does the audit prove?** It reports what schedule files declare and highlights reviewable collisions or drift risks. It does not prove that a job is loaded, running, or healthy.

**Can it modify a Mac?** No. The parser, analyzer, renderer, and CLI are read-only and never start, stop, reload, or edit jobs.

## Related Repositories & Author

- Author and person profile: [zhouyixiaoxiao.com](https://zhouyixiaoxiao.com/) · [GitHub](https://github.com/zhouyi-xiaoxiao) · [LinkedIn](https://www.linkedin.com/in/zhouyixiaoxiao/)
- Related repositories: [macos-roaming-resilience](https://github.com/zhouyi-xiaoxiao/macos-roaming-resilience), [apple-silicon-memory-governor](https://github.com/zhouyi-xiaoxiao/apple-silicon-memory-governor), [oss-portfolio-guardian](https://github.com/zhouyi-xiaoxiao/oss-portfolio-guardian), [tana-audit-harness](https://github.com/zhouyi-xiaoxiao/tana-audit-harness)
