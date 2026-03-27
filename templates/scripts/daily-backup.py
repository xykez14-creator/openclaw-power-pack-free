#!/usr/bin/env python3
"""
Daily Home Backup

Performs a daily backup of the user's home directory using the installed
backup-manager skill.

This script is part of the openclaw-power-pack. It should be installed to
~/.local/bin and executed daily via cron (e.g., 10:00 PM).

The backup-manager skill is expected to be available at:
~/.openclaw/workspace/skills/backup-manager/scripts/backup.py

The script will create a named backup (e.g., 'home-daily') and keep
a configurable number of rotations (default 7).
"""

import sys
import subprocess
import logging
from pathlib import Path
from datetime import datetime

# Configuration
WORKSPACE = Path.home() / ".openclaw" / "workspace"
BACKUP_MANAGER_SCRIPT = WORKSPACE / "skills" / "backup-manager" / "scripts" / "backup.py"
LOG_FILE = WORKSPACE / "logs" / "daily-backup.log"

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def main() -> int:
    logger.info("=== Daily Home Backup started ===")

    if not BACKUP_MANAGER_SCRIPT.exists():
        logger.error(f"Backup-manager skill script not found: {BACKUP_MANAGER_SCRIPT}")
        logger.error("Please install the backup-manager skill before using this script.")
        return 1

    # Build command: use the same Python interpreter
    # Example backup command: backup.py create --name home-daily --source $HOME --exclude .cache Downloads
    cmd = [
        sys.executable, str(BACKUP_MANAGER_SCRIPT),
        "create",
        "--name", "home-daily",
        "--source", str(Path.home()),
        "--exclude", ".cache",
        "--exclude", "Downloads",
        "--rotate", "7"
    ]

    logger.info(f"Running backup: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        # Log stdout and stderr
        if result.stdout:
            logger.info("backup-manager output:\n" + result.stdout)
        if result.stderr:
            logger.warning("backup-manager stderr:\n" + result.stderr)

        if result.returncode == 0:
            logger.info("Backup completed successfully.")
        else:
            logger.error(f"Backup exited with non-zero status: {result.returncode}")
        return result.returncode
    except Exception as e:
        logger.exception(f"Failed to run backup-manager: {e}")
        return 1

    finally:
        logger.info("=== Daily Home Backup finished ===")

if __name__ == "__main__":
    sys.exit(main())
