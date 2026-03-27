#!/usr/bin/env python3
"""
openclaw-power-pack installer
Sets up optimized OpenClaw configurations with one command.
"""

import os
import sys
import json
import shutil
import datetime
import argparse
import subprocess
from pathlib import Path

# Configuration
WORKSPACE = Path.home() / ".openclaw" / "workspace"
TEMPLATES_DIR = Path(__file__).parent / "templates"
LOG_FILE = WORKSPACE / "logs" / "openclaw-power-pack-install.log"

# Section delimiters for template management (new BEGIN/END format for safe replacement)
SECTION_START = "\n\n# === openclaw-power-pack: BEGIN ===\n"
SECTION_END = "# === openclaw-power-pack: END ===\n"
# Old delimiter for backward compatibility (single delimiter)
OLD_DELIMITER = "\n\n# === openclaw-power-pack section (do not edit manually) ===\n"

def is_arch_linux() -> bool:
    """Check if the system is Arch Linux or derivative."""
    try:
        with open("/etc/os-release") as f:
            for line in f:
                if line.startswith("ID="):
                    distro_id = line.strip().split("=")[1].strip().strip('"')
                    return distro_id in ("arch", "manjaro", "endeavouros")
    except FileNotFoundError:
        pass
    return False


# Files we manage (will append, not replace)
MANAGED_FILES = [
    "MEMORY.md",
    "TOOLS.md",
    "AGENTS.md",
    "HEARTBEAT.md",
    "cron-jobs.md"
]

# Scripts to install to ~/.local/bin
SCRIPTS_TO_INSTALL = [
    "health-check.py",
    "disk-audit.py",
    "daily-backup.py",
    "check-cron-doc-consistency.py"
]

# Cron jobs to create (OpenClaw-managed)
CRON_JOBS = [
    {
        "name": "Cron State Cleaner",
        "schedule": {"kind": "cron", "expr": "0 * * * *", "tz": "Asia/Manila"},
        "payload": {"kind": "systemEvent", "text": "cron state cleaner"},
        "sessionTarget": "main"
    },
    {
        "name": "Daily Free Model Scanner (fallback)",
        "schedule": {"kind": "cron", "expr": "30 2 * * *", "tz": "Asia/Manila"},
        "payload": {"kind": "systemEvent", "text": "Daily Free Model Scanner fallback triggered"},
        "sessionTarget": "main"
    },
    {
        "name": "Daily Free Model Scanner & Assignments",
        "schedule": {"kind": "cron", "expr": "45 2 * * *", "tz": "Asia/Manila"},
        "payload": {"kind": "systemEvent", "text": "Daily Free Model Scanner & Assignments starting"},
        "sessionTarget": "main"
    },
    {
        "name": "Daily QA Load Mitigation",
        "schedule": {"kind": "cron", "expr": "30 3 * * *", "tz": "Asia/Manila"},
        "payload": {"kind": "systemEvent", "text": "Daily QA Load Mitigation"},
        "sessionTarget": "main"
    },
    {
        "name": "Cron Documentation Consistency Check",
        "schedule": {"kind": "cron", "expr": "0 8 * * *", "tz": "Asia/Manila"},
        "payload": {"kind": "systemEvent", "text": "Cron Documentation Consistency Check"},
        "sessionTarget": "main"
    },
    {
        "name": "Weekly Market Research Brief",
        "schedule": {"kind": "cron", "expr": "0 9 * * 1", "tz": "Asia/Manila"},
        "payload": {"kind": "systemEvent", "text": "Weekly Market Research Brief"},
        "sessionTarget": "main"
    }
]


def get_user_crontab_entries(home_dir: Path = None) -> list:
    """Return list of user crontab entry strings with home directory substitution."""
    if home_dir is None:
        home_dir = Path.home()
    home_str = str(home_dir)
    return [
        "# Mission Control Security Scan",
        f"0 4 * * * {home_str}/.local/bin/security-scan-wrapper.py  # Placeholder",
        "# Watchdog COS",
        f"* * * * * {home_str}/.local/bin/watchdog-cos.sh  # Placeholder",
        "# Anime Releases Fetch",
        f"0 * * * * {home_str}/.local/bin/anime-fetch-wrapper.py  # Placeholder",
        "# Weekly System Maintenance",
        f"0 2 * * 0 {home_str}/.local/bin/weekly-system-maintenance.sh",
        "# Weekly OpenClaw Maintenance",
        f"0 9 * * 1 {home_str}/.local/bin/weekly-openclaw-maintenance.sh"
    ]


def log(message: str, dry_run: bool = False):
    """Write to install log, optionally indicating dry-run."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    prefix = "[DRY-RUN] " if dry_run else ""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {prefix}{message}\n")
    print(message)


def backup_file(path: Path) -> Path | None:
    """Create a timestamped backup of a file. Returns backup path or None."""
    if not path.exists():
        return None
    backup_path = path.with_name(
        f"{path.name}.backup-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    )
    shutil.copy2(path, backup_path)
    return backup_path


def check_prerequisites(dry_run: bool = False):
    """Verify OpenClaw environment is ready."""
    log("Checking prerequisites...", dry_run)

    if not WORKSPACE.exists():
        log(f"ERROR: Workspace not found at {WORKSPACE}", dry_run)
        return False

    # Check if cron command is available
    try:
        subprocess.run(["cron", "status"], capture_output=True, check=True)
        log("✓ OpenClaw cron is available", dry_run)
    except Exception as e:
        log(f"ERROR: OpenClaw cron not accessible: {e}", dry_run)
        return False

    # Check if ~/.local/bin exists
    bin_dir = Path.home() / ".local" / "bin"
    if not bin_dir.exists():
        log(f"Creating ~/.local/bin directory", dry_run)
        if not dry_run:
            bin_dir.mkdir(parents=True, exist_ok=True)
        else:
            log(f"[DRY-RUN] Would create directory: {bin_dir}", dry_run)

    # Arch Linux detection (informational)
    if is_arch_linux():
        log("✓ Detected Arch Linux distribution", dry_run)
    else:
        log("⚠ WARNING: Non-Arch system detected. Some components are optimized for Arch Linux and may require adjustments (e.g., package-manager skill usage). Review health-check and other scripts for compatibility.", dry_run)

    log("✓ Prerequisites satisfied", dry_run)
    return True


def prompt_wizard_selection(backup: bool, email: str, telegram_id: str) -> dict:
    """Interactive wizard for granular job and script selection."""
    print("\n" + "-"*60)
    print("Configuration Wizard: Select specific cron jobs to install")
    print("-"*60)

    # Start with the full list of available cron jobs
    selected_jobs = []
    print("\nAvailable cron jobs:")
    for idx, job in enumerate(CRON_JOBS, 1):
        default_mark = ""  # All optional in wizard
        print(f"  [{idx}] {job['name']} {default_mark}")
    print("  [ ] Done (proceed to script selection)")

    while True:
        choice = input("\nSelect job number to toggle (or press Enter to finish): ").strip()
        if not choice:
            if selected_jobs:
                confirm = input(f"You've selected {len(selected_jobs)} job(s). Is this correct? [Y/n]: ").strip().lower()
                if confirm in ("", "y", "yes"):
                    break
            else:
                print("No cron jobs selected. You can still select scripts or just install templates.")
                break
        try:
            num = int(choice)
            if 1 <= num <= len(CRON_JOBS):
                job = CRON_JOBS[num-1]
                if job in selected_jobs:
                    selected_jobs.remove(job)
                    print(f"Removed: {job['name']}")
                else:
                    selected_jobs.append(job)
                    print(f"Added: {job['name']}")
                print(f"Selected: {len(selected_jobs)} job(s)")
            else:
                print("Invalid number.")
        except ValueError:
            print("Please enter a number or press Enter to finish.")

    # Script selection (all or individual)
    print("\n" + "-"*60)
    print("Script Installation")
    print("-"*60)
    print("\nAvailable helper scripts:")
    for idx, script in enumerate(SCRIPTS_TO_INSTALL, 1):
        print(f"  [{idx}] {script}")
    print("  [A] Install all scripts (default)")
    print("  [N] Install none")

    script_choice = input("\nChoice [A/N or numbers]: ").strip().upper()
    selected_scripts = []
    if script_choice == "A":
        selected_scripts = SCRIPTS_TO_INSTALL[:]
    elif script_choice == "N":
        selected_scripts = []
    else:
        # Parse comma-separated numbers
        try:
            nums = [int(x.strip()) for x in script_choice.split(",")]
            for n in nums:
                if 1 <= n <= len(SCRIPTS_TO_INSTALL):
                    selected_scripts.append(SCRIPTS_TO_INSTALL[n-1])
        except Exception:
            print("Invalid selection, defaulting to all scripts.")
            selected_scripts = SCRIPTS_TO_INSTALL[:]

    # Assemble results
    return {
        "install_cron": len(selected_jobs) > 0,
        "cron_jobs_selected": selected_jobs,
        "scripts_selected": selected_scripts,
        "components": "wizard"
    }


def prompt_choices():
    """Interactive prompts for installation options."""
    print("\n" + "="*60)
    print("openclaw-power-pack Installation Options")
    print("="*60)

    # Install cron jobs?
    install_cron = input("\nInstall recommended cron jobs? [Y/n]: ").strip().lower()
    install_cron = install_cron in ("", "y", "yes")

    # Backup existing files?
    backup = input("\nBackup existing files before overwriting? [Y/n]: ").strip().lower()
    backup = backup in ("", "y", "yes")

    # Which components?
    print("\nWhich components to install?")
    print("  [A] All (default)")
    print("  [M] Model manager only (model-checker + helpers)")
    print("  [C] Cron patterns only (scripts + cron jobs)")
    print("  [S] Skip cron jobs (templates only)")
    print("  [W] Wizard — select specific jobs and scripts")
    component_choice = input("\nChoice [A/M/C/S/W]: ").strip().upper()
    component_map = {
        "A": "all",
        "M": "model",
        "C": "cron",
        "S": "templates",
        "W": "wizard"
    }
    components = component_map.get(component_choice, "all")

    # Email and Telegram
    email = input("\nYour email for notifications? (leave empty to skip): ").strip()
    telegram_id = input("Your Telegram chat ID? (leave empty to skip): ").strip()

    result = {
        "install_cron": install_cron,
        "backup": backup,
        "components": components,
        "email": email,
        "telegram_id": telegram_id
    }

    # If wizard mode selected, prompt for granular choices
    if components == "wizard":
        result.update(prompt_wizard_selection(backup, email, telegram_id))

    return result


def copy_templates(options, dry_run: bool = False):
    """Copy template files to workspace with smart merge/backup logic."""
    log("Copying template files...", dry_run)

    for filename in MANAGED_FILES:
        src = TEMPLATES_DIR / filename
        dst = WORKSPACE / filename

        if not src.exists():
            log(f"⚠ Template not found: {src.name} (skipping)", dry_run)
            continue

        # Read template content
        with open(src) as f:
            content = f.read()

        # Replace placeholders
        replacements = {
            "<YOUR_EMAIL>": options["email"] or "",
            "<YOUR_TELEGRAM_CHAT_ID>": options["telegram_id"] or "",
            "/home/xixin/": os.path.expanduser("~") + "/",
            "xykez77@proton.me": options["email"] or "YOUR_EMAIL@example.com",
            "6863109165": options["telegram_id"] or "YOUR_TELEGRAM_CHAT_ID"
        }
        for old, new in replacements.items():
            content = content.replace(old, new)

        if dry_run:
            if not dst.exists():
                log(f"[DRY-RUN] Would create {filename}", dry_run)
            else:
                log(f"[DRY-RUN] Would update {filename} (smart merge)", dry_run)
            continue

        if not dst.exists():
            # Fresh file: write wrapped in delimiters
            full_content = SECTION_START + content + SECTION_END
            dst.write_text(full_content)
            log(f"✓ Created {filename}")
        else:
            existing = dst.read_text()
            # Try to find existing section (new BEGIN/END format)
            start_idx = existing.find(SECTION_START)
            end_idx = existing.find(SECTION_END)
            if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
                # Existing section found: replace it
                if options["backup"]:
                    backup_path = backup_file(dst)
                head = existing[:start_idx]
                tail = existing[end_idx + len(SECTION_END):]
                new_full = head + SECTION_START + content + SECTION_END + tail
                dst.write_text(new_full)
                log(f"✓ Updated {filename}" + (f" (backup: {backup_path.name})" if options.get("backup") and backup_path else ""))
            else:
                # Check for old single delimiter (backward compatibility)
                if OLD_DELIMITER in existing:
                    if options["backup"]:
                        backup_path = backup_file(dst)
                    # Split at old delimiter: keep everything before it
                    parts = existing.split(OLD_DELIMITER, 1)
                    head = parts[0]
                    new_full = head + SECTION_START + content + SECTION_END
                    dst.write_text(new_full)
                    log(f"✓ Updated {filename} (migrated from old format)" + (f" (backup: {backup_path.name})" if options.get("backup") and backup_path else ""))
                else:
                    # No existing section: append
                    if options["backup"]:
                        backup_path = backup_file(dst)
                    new_full = existing + SECTION_START + content + SECTION_END
                    dst.write_text(new_full)
                    log(f"✓ Added {filename}" + (f" (backup: {backup_path.name})" if options.get("backup") and backup_path else ""))


def install_scripts(options, dry_run: bool = False):
    """Copy script files to ~/.local/bin."""
    log("Installing scripts to ~/.local/bin...", dry_run)
    bin_dir = Path.home() / ".local" / "bin"

    # Determine which scripts to install
    scripts_to_install = []
    if options["components"] == "wizard":
        scripts_to_install = options.get("scripts_selected", [])
    else:
        # all, cron, or model: all scripts are installed
        scripts_to_install = SCRIPTS_TO_INSTALL

    for script in scripts_to_install:
        src = TEMPLATES_DIR / "scripts" / script
        dst = bin_dir / script

        if not src.exists():
            log(f"⚠ Script not found: {script} (skipping)", dry_run)
            continue

        if dry_run:
            log(f"[DRY-RUN] Would copy {script} to {dst} and make executable", dry_run)
            continue

        shutil.copy2(src, dst)
        # Make executable
        dst.chmod(0o755)
        log(f"✓ Installed {script}")


def install_skill_dependencies(dry_run: bool = False):
    """Install model-checker skill if not present."""
    log("Checking for model-checker skill...", dry_run)
    skills_dir = WORKSPACE / "skills"

    if not (skills_dir / "model-checker").exists():
        log("model-checker not found. Copying bundled version...", dry_run)
        src = TEMPLATES_DIR / "skills" / "model-checker"
        dst = skills_dir / "model-checker"
        if dst.exists():
            if options["backup"]:
                backup_file(dst)
            if dry_run:
                log(f"[DRY-RUN] Would remove existing model-checker at {dst} and copy bundled", dry_run)
            else:
                shutil.rmtree(dst)
                shutil.copytree(src, dst)
                log("✓ Installed model-checker skill")
        else:
            if dry_run:
                log(f"[DRY-RUN] Would copy bundled model-checker to {dst}", dry_run)
            else:
                shutil.copytree(src, dst)
                log("✓ Installed model-checker skill")
    else:
        log("✓ model-checker already installed (skipping)", dry_run)


def setup_cron_jobs(options, dry_run: bool = False):
    """Create OpenClaw-managed cron jobs."""
    if not options["install_cron"]:
        log("Skipping cron job installation (user choice)", dry_run)
        return []

    log("Setting up cron jobs...", dry_run)
    job_ids_created = []

    # Determine which jobs to install
    jobs_to_install = []
    if options["components"] == "wizard":
        jobs_to_install = options.get("cron_jobs_selected", [])
    else:
        # all, cron: install all
        jobs_to_install = CRON_JOBS

    for job_def in jobs_to_install:
        # Check if job already exists by name
        if not dry_run:
            try:
                result = subprocess.run(
                    ["cron", "list", "--json"],
                    capture_output=True,
                    text=True
                )
                jobs = json.loads(result.stdout)
                existing = any(job.get("name") == job_def["name"] for job in jobs)
                if existing:
                    log(f"⚠ Cron job already exists: {job_def['name']} (skipping)")
                    continue
            except Exception:
                pass  # If list fails, try to add anyway

        # Add job
        job_payload = {
            "name": job_def["name"],
            "schedule": job_def["schedule"],
            "payload": job_def["payload"],
            "sessionTarget": job_def["sessionTarget"],
            "enabled": True
        }

        if dry_run:
            log(f"[DRY-RUN] Would create cron job: {job_def['name']}", dry_run)
            continue

        result = subprocess.run(
            ["cron", "add", json.dumps(job_payload)],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            log(f"✓ Created cron job: {job_def['name']}")
            # Extract job ID from output if available
            try:
                job_data = json.loads(result.stdout.strip().splitlines()[-1])
                job_ids_created.append(job_data.get("id", "unknown"))
            except Exception:
                pass
        else:
            log(f"✗ Failed to create cron job: {job_def['name']}")
            log(f"  Error: {result.stderr}")

    return job_ids_created


def print_user_crontab_instructions(dry_run: bool = False):
    """Print instructions for user crontab entries."""
    entries = get_user_crontab_entries()
    print("\n" + "="*60)
    print("USER CRONTAB SETUP (Manual)")
    print("="*60)
    print("\nThe following cron jobs should be added to your user crontab.")
    print("Run: crontab -e")
    print("Then paste these lines:\n")
    for line in entries:
        print(line)
    print("\nNote: These are NOT added automatically because they")
    print("      require user crontab access which may vary by system.")
    if dry_run:
        print("\n[DRY-RUN] Would display the above instructions to the user.")


def parse_args():
    parser = argparse.ArgumentParser(description='OpenClaw Power Pack Installer')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without modifying the system')
    parser.add_argument('--non-interactive', action='store_true', help='Run without prompts, use defaults or environment variables')
    parser.add_argument('--components', choices=['all', 'model', 'cron', 'templates'], default='all', help='Which components to install')
    parser.add_argument('--email', default=os.getenv('OPENCLAW_POWER_PACK_EMAIL', ''), help='Email for notifications')
    parser.add_argument('--telegram-id', dest='telegram_id', default=os.getenv('OPENCLAW_POWER_PACK_TELEGRAM_ID', ''), help='Telegram chat ID')
    parser.add_argument('--backup', action='store_true', default=None, help='Backup existing files before overwriting (default: True)')
    parser.add_argument('--no-backup', action='store_false', dest='backup', help='Do not backup existing files')
    return parser.parse_args()


def main():
    global options
    args = parse_args()

    # If non-interactive, build options from args; else prompt
    if args.non_interactive:
        options = {
            "install_cron": args.components in ('all', 'cron'),
            "backup": args.backup if args.backup is not None else True,
            "components": args.components,
            "email": args.email,
            "telegram_id": args.telegram_id
        }
    else:
        options = prompt_choices()
        # If any args were explicitly provided, they override interactive prompts? (optional)
        # For simplicity, interactive mode ignores command-line flags except --dry-run.

    log("="*60, args.dry_run)
    log("openclaw-power-pack installation started", args.dry_run)
    log("="*60, args.dry_run)
    log(f"Options: {json.dumps(options, indent=2)}", args.dry_run)
    if args.dry_run:
        log("DRY-RUN mode enabled: no changes will be made", args.dry_run)

    if not check_prerequisites(args.dry_run):
        log("Installation aborted: prerequisites failed", args.dry_run)
        return 1

    try:
        # Install based on component choice
        if options["components"] in ("all", "model"):
            install_skill_dependencies(args.dry_run)

        if options["components"] in ("all", "templates", "wizard"):
            copy_templates(options, args.dry_run)

        if options["components"] in ("all", "cron", "wizard"):
            install_scripts(options, args.dry_run)
            job_ids = setup_cron_jobs(options, args.dry_run)
            print_user_crontab_instructions(args.dry_run)

        log("="*60, args.dry_run)
        if args.dry_run:
            log("Dry-run completed successfully! No changes were made.", args.dry_run)
        else:
            log("Installation completed successfully!", args.dry_run)
        log("="*60, args.dry_run)
        if not args.dry_run:
            log("\nNext steps:")
            log("1. Review MEMORY.md and customize to your needs")
            log("2. Check cron-jobs.md for explanations of all jobs")
            log("3. Ensure ~/.local/bin is in your PATH")
            log("4. Review cron list: `cron list`")
            log("5. If you use KDE, read the Baloo fix in MEMORY.md")
            log(f"\nLog file: {LOG_FILE}")
        else:
            log("[DRY-RUN] No further actions required.", args.dry_run)

        return 0

    except Exception as e:
        log(f"FATAL ERROR: {e}", args.dry_run)
        import traceback
        log(traceback.format_exc(), args.dry_run)
        return 1


if __name__ == "__main__":
    sys.exit(main())
