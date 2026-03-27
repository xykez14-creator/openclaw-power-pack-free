#!/usr/bin/env python3
"""
Daily Health Check

Runs a comprehensive health audit using the installed healthcheck skill.

This script is part of the openclaw-power-pack. It should be installed to
~/.local/bin and executed daily via cron.

The healthcheck skill is expected to be available at:
~/.openclaw/workspace/skills/healthcheck/scripts/health.py

The script will run the health audit with the `--full` and `--email` flags
to generate a report and send email notifications if configured.
"""

import sys
import subprocess
import logging
from pathlib import Path
from datetime import datetime

# Configuration
WORKSPACE = Path.home() / ".openclaw" / "workspace"
HEALTHCHECK_SCRIPT = WORKSPACE / "skills" / "healthcheck" / "scripts" / "health.py"
LOG_FILE = WORKSPACE / "logs" / "health-check.log"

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
    logger.info("=== Daily Health Check started ===")

    if not HEALTHCHECK_SCRIPT.exists():
        logger.error(f"Healthcheck skill script not found: {HEALTHCHECK_SCRIPT}")
        logger.error("Please install the healthcheck skill before using this script.")
        return 1

    # Build command: use the same Python interpreter
    cmd = [sys.executable, str(HEALTHCHECK_SCRIPT), "--full", "--email"]

    logger.info(f"Running healthcheck: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        # Log stdout and stderr
        if result.stdout:
            logger.info("healthcheck output:\n" + result.stdout)
        if result.stderr:
            logger.warning("healthcheck stderr:\n" + result.stderr)

        if result.returncode == 0:
            logger.info("Healthcheck completed successfully.")
        else:
            logger.error(f"Healthcheck exited with non-zero status: {result.returncode}")
        return result.returncode
    except Exception as e:
        logger.exception(f"Failed to run healthcheck: {e}")
        return 1

    finally:
        logger.info("=== Daily Health Check finished ===")

if __name__ == "__main__":
    sys.exit(main())
