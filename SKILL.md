# openclaw-power-pack

A curated power pack of OpenClaw configurations: intelligent model management, dev team orchestration, autodev safety, and production cron patterns. Cross-platform ready.

## Metadata

- **Name:** openclaw-power-pack
- **Version:** 1.0.0
- **Author:** Xixin
- **License:** MIT
- **Homepage:** https://github.com/yourusername/openclaw-power-pack
- **Repository:** https://github.com/yourusername/openclaw-power-pack

## Description

This skill installs a comprehensive set of best-practice configurations and automation for OpenClaw. One-command setup produces a production-ready environment with:

- Intelligent model assignment (via model-checker)
- Pre-configured dev team agents and coordination policies
- Safety standards for autonomous development
- Production-grade cron job patterns with self-cleaning
- Documentation templates (MEMORY.md, TOOLS.md, AGENTS.md, HEARTBEAT.md, cron-jobs.md)
- Helper scripts: health checks, disk audits, daily backups, doc consistency checks

## Installation

```bash
openclaw skills install /path/to/openclaw-power-pack
```

Or from clawhub (when published):

```bash
openclaw skills install openclaw-power-pack
```

The installer will prompt for options and guide you through setup.

## What Gets Installed

- Configuration templates appended to `~/.openclaw/workspace/*.md`
- Scripts to `~/.local/bin`: health-check.py, disk-audit.py, daily-backup.py, check-cron-doc-consistency.py
- `model-checker` skill (if not already installed)
- Helper library `lib/cron_helpers.py`
- OpenClaw-managed cron jobs (configurable)
- Instructions for user crontab entries

## Uninstall

```bash
openclaw skills remove openclaw-power-pack
```

This removes installed sections and scripts, with backups.

## Compatibility

- **OS:** Linux (any distro), Windows (WSL), macOS
- **OpenClaw:** >= 0.1.0
- **Python:** 3.8+

## License

MIT
