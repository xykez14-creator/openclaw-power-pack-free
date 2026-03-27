# MEMORY.md - Long-term System Knowledge

## System Profile

**Host**: <your-hostname>
**Desktop Environment**: <e.g., KDE Plasma 6.x, GNOME, etc.>
**OS**: <Your OS/distribution>

### KDE-Specific Notes (if applicable)

- Always check KDE first in diagnostics (user preference).
- **Baloo (file indexing)**: If you see "org.kde.baloo not found" portal errors under Wayland, fix by creating a desktop file at `~/.local/share/applications/org.kde.baloo.desktop` and restarting services. Baloo should operate normally thereafter.

### Operational Context

- Session started via display manager (GDM/SDDM/LightDM)
- User has elevated privileges awareness
- System monitor and service management available via skills
- **Dev Team**:
  - 12+ specialist agents defined (see `AGENTS.md`)
  - Coordination policy: Agents orchestrate tasks with reviews (build → review → synthesize)
  - Agents include: ui-ux-designer, frontend-qa, learn, skill-stocktake, market-research, and more
  - Usage: Spawn agents on-demand with appropriate workflows
- **Weekly Maintenance** (customize as needed):
  - System Maintenance: [Day, Time] (script: `scripts/weekly-system-maintenance.sh`)
  - Security Maintenance: [Day, Time] (OpenClaw security script)
- **Documentation Consistency**:
  - Cron Documentation Consistency Check: Daily [Time] (script: `scripts/check-cron-doc-consistency.py`)
  - Verifies that `cron-jobs.md` matches actual OpenClaw cron configuration
  - Sends email alert if mismatches detected
  - Manual run: `openclaw-cron-check-docs`
- **Automated Data Feeds** (customize):
  - Example: Hourly feed from external service → local file
  - Change detection: Compares current output against history; send notifications only on changes
  - Output format: Remember to decode HTML entities (`html.unescape()`) in scrapers
- **Daily Health Checks**:
  - Cron: `0 8 * * * /home/<user>/.local/bin/health-check.py`
  - Logs: `~/.local/var/openclaw/health/health-YYYY-MM-DD.log`
  - Checks: system status, disk usage, package updates, failed services, journal errors, [desktop-specific services]
  - Script uses skills: system-monitor, disk-analyzer, package-manager, log-analyzer
- **Weekly Disk Audit**:
  - Cron: `0 3 * * 0 /home/<user>/.local/bin/disk-audit.py`
  - Logs: `~/.local/var/openclaw/audit/disk-audit-YYYY-MM-DD.log`
  - Reports top largest files (>1GB) and top-level disk usage
- **Daily Home Backup**:
  - Cron: `0 22 * * * /home/<user>/.local/bin/daily-backup.py`
  - Uses `backup-manager` skill, keeps last 7 daily backups
  - Excludes `.cache` and `Downloads`; named `home-daily`
- **Healthcheck Skill**:
  - Path: `skills/healthcheck/scripts/health.py`
  - Direct usage: `python health.py [--quick|--full|--kde|--audit] [--email]`
  - Provides structured health/security audit; exit codes for monitoring

---

### Model Management (Intelligent Model Assignment)

**model-checker skill** (installed by openclaw-power-pack):
- Automatically assigns optimal models based on task requirements, model capabilities, and availability.
- **Models registry**: `skills/model-checker/references/models.yaml`
- **Configuration**: `skills/model-checker/config.yaml` (weights: cost_efficiency 0.4, capability_fit 0.2, preference_bonus 0.1)
- **Integration**: Cron jobs and agents should use `cron_helpers.py`:
  ```python
  from cron_helpers import assign_and_spawn
  result = assign_and_spawn(
      agent_label="fullstack-builder",
      task_desc="Task description",
      task_prompt=prompt,
      estimated_input_tokens=5000,
      estimated_output_tokens=8000
  )
  ```
- **Scanning**: Daily scanner (via cron) discovers new free models and validates assignments.
- **OpenRouter API Key**: Set `OPENROUTER_API_KEY` env var or place in `~/.secrets/openrouter_api_key`

---

### Web Scraping Lessons

- **Always decode HTML entities**: Scraped text often contains entities (`&#039;`, `&quot;`, `&amp;`). Use `html.unescape()` (Python) or equivalent before storing/displaying. Apply to all crawlers/scrapers to avoid garbled output.

---

## Standard Project Automation Process

**Policy**: Every new project gets this automation baseline.

### Phase 1: Quick Wins
1. **RECOMMENDATIONS.md** — Structured improvement backlog (priority, status, auto-implement tag). Cron scans daily.
2. **Health checks** — Hourly endpoint monitoring (`/health`), email on failure only.
3. **Error pattern detection** — Scan logs every 30 min for ERROR/Exception/Traceback.

### Phase 2: Foundation
4. **QA pipeline** — Tests on schedule + on push.
5. **Self-healing** — Auto-restart, log rotation, stale data detection.
6. **Security scan** — Daily `sec-audit` agent sweep.

### Phase 3: Polish
7. **Weekly reports** — Test results, performance trends, cost breakdown.
8. **Agent orchestration** — Schedule OpenClaw specialists per project.
9. **Autonomous development (Autodev)** — Daily autodev agent implements PLAN.md items. **Must follow Autodev Agent Safety Standards**.
10. **Smart notifications** — Email on actionable events only; daily digest for non-urgent.

---

## Autodev Agent Safety Standards

**Policy**: All autonomous development cron agents must implement these safeguards.

### Required Safety Mechanisms

**1. Pre-run cleanup (Step 0)**
- Check for uncommitted changes: `git status --porcelain`
- If found, auto-stash: `"Auto-dev recovery: stash pre-existing changes"`
- Log warning; proceed with clean working directory.

**2. Failure traceability**
- Before critical ops (e.g., `git add`), snapshot modified files to `/tmp/<project>-dev-files.txt`
- On error: print recovery instructions (modified files, failed step, manual recovery)

**3. Conservative error handling**
- Never push if tests fail.
- Do not leave partial commits.
- On failure, best-effort cleanup (e.g., `git checkout -- <file>`) after logging.

**4. Email notifications**
- Include stash warnings and specific failure reasons.

### Template
```
## SAFETY CHECK (Step 0)
Check for uncommitted changes; stash if present.

[Standard steps...]

## FAILURE HANDLING
- Record /tmp/<project>-dev-files.txt before git add
- On error: print recovery instructions
```

---

## Documentation Maintenance Policies

### Cron Jobs Documentation
- **File**: `~/Documents/cron-jobs.md` (or your preferred location)
- **Rule**: Update this file immediately on any cron job create/edit/delete.
- **Style**: Layman's terms; label management ownership ([OpenClaw Managed], [User Crontab], [System]).

---

## Heartbeat Configuration (Optional)

If you want the COS to perform periodic health checks, configure `HEARTBEAT.md` with tasks to verify after 2:05 AM Manila:
- Check daily consolidation logs
- Verify daily notes exist
- Consider OpenClaw gateway restart

Respond with `HEARTBEAT_OK` when nothing needs attention.

---

*This template is part of openclaw-power-pack. Customize all placeholders (<...>) to your environment.*
