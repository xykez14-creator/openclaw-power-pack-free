#!/usr/bin/env python3
"""
openclaw-power-pack uninstaller
Removes installed components (with user confirmation).
"""

import os
import sys
import json
import shutil
import datetime
import argparse
import subprocess
from pathlib import Path

WORKSPACE = Path.home() / ".openclaw" / "workspace"
LOG_FILE = WORKSPACE / "logs" / "openclaw-power-pack-uninstall.log"

MANAGED_FILES = [
    "MEMORY.md",
    "TOOLS.md",
    "AGENTS.md",
    "HEARTBEAT.md",
    "cron-jobs.md"
]

SCRIPTS_TO_REMOVE = [
    "health-check.py",
    "disk-audit.py",
    "daily-backup.py",
    "check-cron-doc-consistency.py"
]

# Section delimiters for template management (new BEGIN/END format)
SECTION_START = "\n\n# === openclaw-power-pack: BEGIN ===\n"
SECTION_END = "# === openclaw-power-pack: END ===\n"
# Old delimiter for backward compatibility
OLD_DELIMITER = "\n\n# === openclaw-power-pack section (do not edit manually) ===\n"


def log(message: str, dry_run: bool = False):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    prefix = "[DRY-RUN] " if dry_run else ""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {prefix}{message}\n")
    print(message)


def confirm(question: str, default: bool = False) -> bool:
    """Ask user for confirmation (used only in interactive mode)."""
    suffix = "[Y/n]" if default else "[y/N]"
    resp = input(f"{question} {suffix}: ").strip().lower()
    if not resp:
        return default
    return resp in ("y", "yes")


def backup_all(dry_run: bool = False, force: bool = False):
    """Create a timestamped backup of all managed files and scripts."""
    backup_dir = WORKSPACE / "backups" / f"openclaw-power-pack-uninstall-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    if dry_run:
        log(f"[DRY-RUN] Would create backup directory: {backup_dir}", dry_run)
        # List potential files
        for filename in MANAGED_FILES:
            path = WORKSPACE / filename
            if path.exists():
                log(f"[DRY-RUN] Would back up {filename}", dry_run)
        bin_dir = Path.home() / ".local" / "bin"
        for script in SCRIPTS_TO_REMOVE:
            path = bin_dir / script
            if path.exists():
                log(f"[DRY-RUN] Would back up script {script}", dry_run)
        skill_dir = WORKSPACE / "skills" / "model-checker"
        if skill_dir.exists():
            log(f"[DRY-RUN] Would back up model-checker skill", dry_run)
        return backup_dir

    # Actually create backup
    backup_dir.mkdir(parents=True, exist_ok=True)
    # Backup managed files
    for filename in MANAGED_FILES:
        src = WORKSPACE / filename
        if src.exists():
            dst = backup_dir / src
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            log(f"✓ Backed up {filename}")
    # Backup scripts
    bin_dir = Path.home() / ".local" / "bin"
    for script in SCRIPTS_TO_REMOVE:
        src = bin_dir / script
        if src.exists():
            dst = backup_dir / "scripts" / script
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            log(f"✓ Backed up script {script}")
    # Backup model-checker skill
    skill_src = WORKSPACE / "skills" / "model-checker"
    if skill_src.exists():
        dst = backup_dir / "skills" / "model-checker"
        try:
            shutil.copytree(skill_src, dst)
            log(f"✓ Backed up model-checker skill")
        except Exception as e:
            log(f"⚠ Failed to back up model-checker skill: {e}")
    return backup_dir


def remove_cron_jobs(dry_run: bool = False, force: bool = False):
    """Remove OpenClaw cron jobs created by this pack."""
    log("Scanning for cron jobs to remove...", dry_run)
    try:
        result = subprocess.run(
            ["cron", "list", "--json"],
            capture_output=True,
            text=True
        )
        jobs = json.loads(result.stdout)
        removed = 0
        for job in jobs:
            name = job.get("name", "")
            if name in [
                "Cron State Cleaner",
                "Daily Free Model Scanner (fallback)",
                "Daily Free Model Scanner & Assignments",
                "Daily QA Load Mitigation",
                "Cron Documentation Consistency Check",
                "Weekly Market Research Brief"
            ]:
                if dry_run:
                    log(f"[DRY-RUN] Would remove cron job: {name}", dry_run)
                    continue
                if not force and not confirm(f"Remove cron job: {name}?", default=True):
                    continue
                subprocess.run(["cron", "remove", job["id"]])
                log(f"✓ Removed cron job: {name}")
                removed += 1
        log(f"Removed {removed} cron jobs", dry_run)
    except Exception as e:
        log(f"Error listing/removing cron jobs: {e}", dry_run)


def remove_scripts(dry_run: bool = False, force: bool = False):
    """Remove installed scripts from ~/.local/bin."""
    bin_dir = Path.home() / ".local" / "bin"
    for script in SCRIPTS_TO_REMOVE:
        path = bin_dir / script
        if path.exists():
            if dry_run:
                log(f"[DRY-RUN] Would remove script {script}", dry_run)
                continue
            if not force and not confirm(f"Remove script {script}?", default=True):
                continue
            path.unlink()
            log(f"✓ Removed script: {script}")


def remove_templates(dry_run: bool = False, force: bool = False):
    """Remove power-pack sections from managed files or delete files if only our content."""
    for filename in MANAGED_FILES:
        path = WORKSPACE / filename
        if not path.exists():
            continue

        content = path.read_text()
        # Check for new format section (BEGIN/END)
        start_idx = content.find(SECTION_START)
        end_idx = content.find(SECTION_END)
        if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
            if dry_run:
                log(f"[DRY-RUN] Would remove power-pack section from {filename}", dry_run)
                continue
            # Remove section: keep content before START and after END
            new_content = content[:start_idx] + content[end_idx + len(SECTION_END):]
            if new_content.strip():
                path.write_text(new_content)
                log(f"✓ Removed power-pack section from {filename}")
            else:
                # File would be empty; ask to delete
                if not force and not confirm(f"{filename} would become empty after removal. Delete it?", default=False):
                    path.write_text("")
                    log(f"✓ Emptied {filename}")
                else:
                    path.unlink()
                    log(f"✓ Deleted {filename}")
            continue

        # Fallback: check for old single delimiter
        if OLD_DELIMITER in content:
            if dry_run:
                log(f"[DRY-RUN] Would remove power-pack section (old format) from {filename}", dry_run)
                continue
            parts = content.split(OLD_DELIMITER, 1)
            before = parts[0]
            if before.strip():
                path.write_text(before)
                log(f"✓ Removed power-pack section (old format) from {filename}")
            else:
                if not force and not confirm(f"{filename} appears to be entirely from power-pack (old format). Delete it?", default=False):
                    path.write_text("")
                    log(f"✓ Emptied {filename}")
                else:
                    path.unlink()
                    log(f"✓ Deleted {filename}")
            continue

        log(f"⚠ {filename} has no power-pack section (skipping)", dry_run)


def remove_skill(dry_run: bool = False, force: bool = False):
    """Remove model-checker skill if it was installed by us."""
    skill_dir = WORKSPACE / "skills" / "model-checker"
    if skill_dir.exists():
        if dry_run:
            log(f"[DRY-RUN] Would remove model-checker skill", dry_run)
            return
        if not force and not confirm("Remove model-checker skill?", default=False):
            return
        shutil.rmtree(skill_dir)
        log("✓ Removed model-checker skill")


def parse_args():
    parser = argparse.ArgumentParser(description='OpenClaw Power Pack Uninstaller')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without modifying the system')
    parser.add_argument('--non-interactive', action='store_true', help='Run without prompts, assume yes for removals')
    parser.add_argument('--keep-skill', action='store_true', help='Do not remove model-checker skill')
    return parser.parse_args()


def main():
    args = parse_args()
    dry_run = args.dry_run
    force = args.non_interactive  # auto-confirm if non-interactive

    log("="*60, dry_run)
    log("openclaw-power-pack uninstallation started", dry_run)
    log("="*60, dry_run)

    if dry_run:
        print("\nDRY-RUN mode: no changes will be made.")
    else:
        print("\nThis will remove openclaw-power-pack components:")
        print(" - Cron jobs (OpenClaw-managed)")
        print(" - Scripts in ~/.local/bin")
        print(" - Sections from MEMORY.md, TOOLS.md, AGENTS.md, HEARTBEAT.md, cron-jobs.md")
        print(" - Optionally: model-checker skill")
        print()
        if force:
            print("Running in non-interactive mode: proceeding with all removals.")
        else:
            if not confirm("Do you want to proceed?", default=False):
                log("Uninstallation cancelled by user")
                return 0

    try:
        # Pre-uninstall backup
        backup_dir = backup_all(dry_run, force)

        if not dry_run:
            log(f"Created backup at: {backup_dir}")
        else:
            log(f"[DRY-RUN] Backup would be created at: {backup_dir}", dry_run)

        # Removal steps
        remove_cron_jobs(dry_run, force)
        remove_scripts(dry_run, force)
        remove_templates(dry_run, force)
        if not args.keep_skill:
            remove_skill(dry_run, force)
        else:
            log("Skipping model-checker skill removal (--keep-skill)", dry_run)

        log("="*60, dry_run)
        if dry_run:
            log("Dry-run completed successfully! No changes were made.", dry_run)
        else:
            log("Uninstallation completed", dry_run)
        log("="*60, dry_run)
        if not dry_run:
            log("Note: Some changes may require manual cleanup.")
            log(f"Backup location: {backup_dir}")
        return 0

    except Exception as e:
        log(f"FATAL ERROR: {e}", dry_run)
        import traceback
        log(traceback.format_exc(), dry_run)
        return 1


if __name__ == "__main__":
    sys.exit(main())
