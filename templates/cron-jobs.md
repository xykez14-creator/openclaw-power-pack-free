# system Cron Jobs - Plain English Guide

*Last updated: <today>*

This document explains all automated cron jobs in simple terms. Cron jobs are scheduled tasks that run automatically in the background.

---

## Overview

### OpenClaw-Managed Jobs (via Gateway)

| Job Name | Schedule | Purpose |
|-----------|----------|---------|
| Cron State Cleaner | Hourly | Cleans up stuck/crashed cron jobs |
| Daily Free Model Scanner (fallback) | Daily, 2:30 AM | Ensures model scanner runs reliably |
| Daily Free Model Scanner & Assignments | Daily, 2:45 AM | Finds free AI models & updates assignments |
| Daily QA Load Mitigation | Daily, 3:30 AM | Prevents QA agent from getting overloaded |
| <Optional: Gatekeep Daily Autodev> | Daily, 9:00 AM | Auto-develops Gatekeep project (if exists) |
| <Optional: Mission Control Daily Enhancement> | Daily, 11:00 AM | Auto-develops Mission Control dashboard (if exists) |
| Cron Documentation Consistency Check | Daily, 8:00 AM | Verifies cron-jobs.md matches actual cron configuration |
| Weekly Market Research Brief | Mondays, 9:00 AM | Scans for business opportunities |

### User Crontab Jobs (Direct crontab)

| Job | Schedule | Purpose |
|-----|----------|---------|
| Project Security Scan | Daily, 4:00 AM | Scans project for security vulnerabilities |
| Watchdog COS | Every minute | Monitors COS (Chief of Staff) availability |
| External Feed Fetch | Hourly | Fetches data from external services |
| Weekly System Maintenance | Sundays, 2:00 AM | System cleanup and updates |
| Weekly OpenClaw Maintenance | Mondays, 9:00 AM | OpenClaw-specific security and health checks |

**Total cron jobs tracked:** Varies based on your setup

---

## Job Details

### [OpenClaw Managed] 1. Cron State Cleaner (Hourly)

**Managed by:** OpenClaw Gateway

**When:** Every hour at minute 0 (e.g., 1:00, 2:00, 3:00...)

**What it does:** Checks all running cron jobs and automatically cleans up any that appear to be stuck or crashed. Think of it like a janitor that goes around checking if any automated tasks are hung and resets them.

**Why it matters:** Prevents cron jobs from piling up in a "stuck" state, which could waste resources or block new runs.

**Logs:** `~/.openclaw/workspace/logs/cron-state-cleaner.log`

---

### [OpenClaw Managed] 2. Daily Free Model Scanner (fallback)

**Managed by:** OpenClaw Gateway

**When:** Daily at 2:30 AM (your timezone)

**What it does:** This is a backup/wrapper job. Its job is to run the *Daily Free Model Scanner & Assignments* job using different AI models until one works. If the main job fails with the default model, this fallback tries stepfun, nemotron, gemini, hermes, and qwen in sequence until one succeeds.

**Why it matters:** Ensures critical daily model scanning completes even if some AI models are down or having issues.

**Note:** This is part of a redundancy system — it doesn't do the actual work, just makes sure the real job runs reliably.

---

### [OpenClaw Managed] 3. Daily Free Model Scanner & Assignments

**Managed by:** OpenClaw Gateway

**When:** Daily at 2:45 AM (your timezone)

**What it does:** Scans the OpenRouter AI model marketplace for newly available free models, updates the internal model registry, checks model health, and validates that agent assignments are using the best (usually free) models for each task.

**Why it matters:** Saves money by automatically promoting free models and ensures your automated agents always use optimal models. Includes daily report and health check.

**Logs:** `~/.openclaw/workspace/logs/`

**Notifications:** Sends email to `<YOUR_EMAIL>` with status (SUCCESS/FAILED) and summary.

**Example output:** "Found new free model: nemotron-3-super-120b; Assigned to 5 daily agents; Savings: ~$50/month"

---

### [OpenClaw Managed] 4. Daily QA Load Mitigation

**Managed by:** OpenClaw Gateway

**When:** Daily at 3:30 AM (your timezone)

**What it does:** Monitors active QA (Quality Assurance) agent sessions. If there are too many running QA tasks (≥5), it automatically downgrades non-critical QA jobs to use a cheaper/free model to prevent overload. Also sends an email report when it takes action.

**Why it matters:** Prevents the QA team from being overwhelmed and manages resource usage during busy periods.

**Logs:** `~/.openclaw/workspace/logs/qa-mitigation.log`

**Notifications:** Sends email when mitigation actions are taken.

**Self-removal:** If you create the file `~/.openclaw/workspace/.qa-overload-resolved`, this job will remove itself (no longer needed).

---

### [OpenClaw Managed] 5. Cron Documentation Consistency Check

**Managed by:** OpenClaw Gateway

**When:** Daily at 8:00 AM (your timezone)

**What it does:** Daily verification that this `cron-jobs.md` documentation matches the actual OpenClaw cron job configuration. Checks for missing jobs, extra jobs, and schedule mismatches. Runs the script `scripts/check-cron-doc-consistency.py`.

**Why it matters:** Prevents documentation drift. Ensures the plain-English guide stays accurate when cron jobs are modified. Sends email alert only if inconsistencies are found.

**Logs:** `~/.openclaw/workspace/logs/cron-doc-check.log`

**Notifications:** Email to `<YOUR_EMAIL>` with subject `[Cron] Documentation Inconsistency` when mismatches detected.

---

### [OpenClaw Managed] 6. Weekly Market Research Brief

**Managed by:** OpenClaw Gateway

**When:** Every Monday at 9:00 AM (your timezone)

**What it does:** Scans multiple tech/business platforms (Hacker News, Dev.to, npm registry, GitHub Trending) to discover new business opportunities. Analyzes stories, ranks them by demand/fit/speed, generates a brief, saves a detailed report, updates MEMORY.md with top opportunities, and emails you the top 5.

**Why it matters:** Keeps you informed about emerging monetization opportunities and tech trends. Helps decide what to build next.

**Report location:** `memory/market-briefs/YYYY-MM-DD.md`

**Notifications:** Weekly email with "Top 5 Opportunities" summary.

**Timeout:** 5 minutes (300 seconds)

---

### [User Crontab] 7. Watchdog COS

**Managed by:** Linux Crontab (user: <your-user>)

**When:** Every single minute

**What it does:** A "heartbeat" script that checks if the Chief of Staff (COS) agent system is responsive. If it finds the system is hung or dead, it attempts to restart the necessary services.

**Why it matters:** Ensures your AI team is always available to respond to requests.

**Logs:** `~/.openclaw/workspace/logs/watchdog-cos.log`

---

### [User Crontab] 8. External Feed Fetch (Example)

**Managed by:** Linux Crontab

**When:** Every hour at minute 0

**What it does:** Connects to an external service (e.g., Anikai.to, RSS feed, API) to fetch updates. Updates your local tracking list.

**Why it matters:** Keeps your data feeds up-to-date automatically.

**Implementation:** Create a wrapper script that:
- Fetches data
- Compares with history (store SHA256 hashes in `~/.local/var/openclaw/feed-history.txt`)
- Sends email only on changes (use `proton-mail` skill)
- Decodes HTML entities (`html.unescape()`)

**Logs:** `~/.openclaw/workspace/logs/feed-fetch.log`

---

### [User Crontab] 9. Weekly System Maintenance

**Managed by:** Linux Crontab

**When:** Sundays at 2:00 AM

**What it does:** Runs general Linux system maintenance — clears temp files, checks disk health, and rotates system logs.

**Why it matters:** Keeps the computer running fast and prevents "disk full" errors.

**Logs:** `~/.openclaw/workspace/logs/weekly-maintenance.log`

---

### [User Crontab] 10. Weekly OpenClaw Maintenance

**Managed by:** Linux Crontab

**When:** Mondays at 9:00 AM

**What it does:** Performs security and health audits specifically for the OpenClaw environment. It verifies that all agent skills are working and that there are no unauthorized access attempts.

**Why it matters:** Ensures the integrity and safety of your AI assistant environment.

**Logs:** `~/.openclaw/workspace/logs/security-maintenance.log`

---

## How to Manage Cron Jobs

- **List all jobs:** `cron list`
- **View a job:** `cron list` then note the `id`
- **Disable a job:** `cron update <id> '{"enabled": false}'`
- **Enable a job:** `cron update <id> '{"enabled": true}'`
- **Run a job now:** `cron run <id>`
- **See job history:** `cron runs <id>`
- **Remove a job:** `cron remove <id>`

---

## Notes

- All times are in **your local timezone** unless specified otherwise.
- Each job runs in isolation and doesn't interfere with others.
- Failures are logged; most jobs send email notifications on completion/failure.
- Model fallbacks (jobs 2 and 6) are part of a reliability strategy — they don't do actual work, just ensure the real job completes.
- This file should be updated whenever cron jobs are added, modified, or removed.

---

## Keeping This Document Updated

When you add, modify, or remove a cron job:

1. Update this file with the new/changed job details
2. Update the "Last updated" date at the top
3. Keep the layman's terms — avoid technical jargon where possible

---

## Questions?

Cron jobs are automated maintenance and development tasks that keep your system running smoothly and projects progressing without manual intervention. They're like having a team of invisible assistants working 24/7.

---

*This template is part of openclaw-power-pack. Customize schedules, descriptions, and add your own jobs.*
