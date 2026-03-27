#!/usr/bin/env python3
"""
Weekly Disk Audit

Runs a disk usage analysis using the installed disk-analyzer skill.

This script is part of the openclaw-power-pack. It should be installed to
~/.local/bin and executed weekly via cron (e.g., Sundays at 3:00 AM).

The disk-analyzer skill is expected to be available at:
~/.openclaw/workspace/skills/disk-analyzer/scripts/analyze.py

The script will produce a report of large files and directory usage.
"""

import sys
import subprocess
import logging
from pathlib import Path
from datetime import datetime

# Configuration
WORKSPACE = Path.home() / ".openclaw" / "workspace"
DISK_ANALYZER_SCRIPT = WORKSPACE / "skills" / "disk-analyzer" / "scripts" / "analyze.py"
LOG_FILE = WORKSPACE / "logs" / "disk-audit.log"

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
    logger.info("=== Weekly Disk Audit started ===")

    if not DISK_ANALYZER_SCRIPT.exists():
        logger.error(f"Disk-analyzer skill script not found: {DISK_ANALYZER_SCRIPT}")
        logger.error("Please install the disk-analyzer skill before using this script.")
        return 1

    # Build command: use the same Python interpreter
    # The analyzer might accept arguments like --top 20 or --min-size 1GB
    cmd = [sys.executable, str(DISK_ANALYZER_SCRIPT), "--top", "20", "--min-size", "1GB"]

    logger.info(f"Running disk analysis: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        # Log stdout and stderr
        if result.stdout:
            logger.info("disk-analyzer output:\n" + result.stdout)
        if result.stderr:
            logger.warning("disk-analyzer stderr:\n" + result.stderr)

        if result.returncode == 0:
            logger.info("Disk analysis completed successfully.")
        else:
            logger.error(f"Disk analysis exited with non-zero status: {result.returncode}")
        return result.returncode
    except Exception as e:
        logger.exception(f"Failed to run disk-analyzer: {e}")
        return 1

    finally:
        logger.info("=== Weekly Disk Audit finished ===")

if __name__ == "__main__":
    sys.exit(main())
