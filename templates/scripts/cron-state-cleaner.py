#!/usr/bin/env python3
"""
OpenClaw Cron State Cleaner
Detects and clears stale cron job states where a job appears stuck in "running" status
due to hung agent sessions or missed timeout enforcement.

This script should be run periodically (e.g., hourly) as a cron job or systemd timer.
"""

import json
import sys
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta, timezone

# Configuration
CRON_JOBS_FILE = Path.home() / ".openclaw" / "cron" / "jobs.json"
STATE_CLEAR_LOG = Path.home() / ".openclaw" / "workspace" / "logs" / "cron-state-cleaner.log"
DRY_RUN = '--dry-run' in sys.argv

# Setup logging to file and stdout
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(STATE_CLEAR_LOG),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def load_cron_jobs() -> dict:
    """Load cron jobs from the jobs.json file."""
    if not CRON_JOBS_FILE.exists():
        logger.error(f"Cron jobs file not found: {CRON_JOBS_FILE}")
        return {}
    try:
        with open(CRON_JOBS_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to parse cron jobs: {e}")
        return {}

def save_cron_jobs(data: dict):
    """Save cron jobs back to file (with backup)."""
    if DRY_RUN:
        logger.info("[DRY RUN] Would save jobs.json")
        return
    try:
        # Create backup
        backup = CRON_JOBS_FILE.with_suffix('.json.bak')
        if CRON_JOBS_FILE.exists():
            CRON_JOBS_FILE.rename(backup)
        with open(CRON_JOBS_FILE, 'w') as f:
            json.dump(data, f, indent=2)
        logger.info(f"Saved cron jobs to {CRON_JOBS_FILE}")
    except Exception as e:
        logger.error(f"Failed to save cron jobs: {e}")

def is_job_stuck(job: dict, current_time_ms: int) -> bool:
    """
    Determine if a job appears to be stuck in a running state.
    
    A job is considered "stuck" if:
    - payload.timeoutSeconds is set
    - The last run exceeded timeoutSeconds without a terminal status (error/ok)
    - Or if there's evidence of a hung state in the job's state
    """
    payload = job.get('payload', {})
    timeout_seconds = payload.get('timeoutSeconds', 600)
    timeout_ms = timeout_seconds * 1000
    
    state = job.get('state', {})
    last_run_at = state.get('lastRunAtMs')
    last_status = state.get('lastRunStatus') or state.get('lastStatus')
    last_duration = state.get('lastDurationMs', 0)
    
    if last_run_at is None:
        return False  # Never run, not stuck
    
    # If last status is 'ok' or 'error', it's terminal, not stuck
    if last_status in ('ok', 'error'):
        return False
    
    # Check if duration exceeds timeout (clear indication of hang)
    if last_duration and last_duration > timeout_ms:
        logger.info(f"Job {job['id']} ({job['name']}): duration {last_duration}ms > timeout {timeout_ms}ms → STUCK")
        return True
    
    # Check if enough time has passed that the job should have finished
    elapsed = current_time_ms - last_run_at
    if elapsed > timeout_ms:
        logger.info(f"Job {job['id']} ({job['name']}): elapsed {elapsed}ms > timeout {timeout_ms}ms with status '{last_status}' → STUCK")
        return True
    
    return False

def clear_job_state(job: dict):
    """
    Clear the state of a stuck job so it can be scheduled again.
    
    This resets:
    - lastRunAtMs, lastRunStatus, lastStatus, lastDurationMs, lastError, etc.
    But preserves:
    - schedule, payload, enabled flag
    - nextRunAtMs (if set, keeps it; otherwise it will be computed on next tick)
    """
    job_id = job['id']
    job_name = job['name']
    
    # Preserve nextRunAtMs if it exists and is in the future
    next_run_at = job.get('state', {}).get('nextRunAtMs')
    
    # Reset state fields
    new_state = {}
    if next_run_at and next_run_at > int(time.time() * 1000):
        new_state['nextRunAtMs'] = next_run_at
    
    job['state'] = new_state
    logger.warning(f"Cleared state for job {job_id}: {job_name}")
    return True

def main():
    logger.info("=== OpenClaw Cron State Cleaner Started ===")
    if DRY_RUN:
        logger.info("Running in DRY-RUN mode — no changes will be written")
    
    current_time_ms = int(time.time() * 1000)
    logger.info(f"Current time (ms): {current_time_ms}")
    
    jobs_data = load_cron_jobs()
    if not jobs_data:
        logger.error("No cron jobs data loaded; exiting")
        return 1
    
    jobs = jobs_data.get('jobs', [])
    logger.info(f"Loaded {len(jobs)} cron jobs")
    
    stuck_jobs = []
    cleared_jobs = []
    
    for job in jobs:
        job_id = job.get('id')
        job_name = job.get('name', 'Unknown')
        if is_job_stuck(job, current_time_ms):
            stuck_jobs.append((job_id, job_name))
            if clear_job_state(job):
                cleared_jobs.append((job_id, job_name))
    
    if stuck_jobs:
        logger.warning(f"Found {len(stuck_jobs)} stuck job(s):")
        for job_id, job_name in stuck_jobs:
            logger.warning(f"  - {job_name} ({job_id})")
        
        save_cron_jobs(jobs_data)
        logger.info(f"Cleared state for {len(cleared_jobs)} job(s)")
    else:
        logger.info("No stuck jobs found")
    
    logger.info("=== Cron State Cleaner Finished ===")
    return 0

if __name__ == "__main__":
    sys.exit(main())
