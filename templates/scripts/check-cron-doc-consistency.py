#!/usr/bin/env python3
"""
Daily Cron Documentation Consistency Check
Verifies that cron-jobs.md matches the actual OpenClaw cron configuration.
"""

import json
import re
import sys
import subprocess
from pathlib import Path
from datetime import datetime

# Paths
CRON_JOBS_DOC = Path('/home/xixin/Documents/cron-jobs.md')
CRON_LIST_CMD = ['openclaw', 'cron', 'list']

def run_cron_list():
    """Fetch the current cron job list from OpenClaw Gateway using JSON output."""
    try:
        result = subprocess.run(CRON_LIST_CMD + ['--json'], capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Failed to run 'openclaw cron list --json': {e}")
        print(f"stderr: {e.stderr}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON from cron list: {e}")
        print(f"Output: {result.stdout}")
        sys.exit(1)

def parse_cron_jobs_md():
    """
    Parse cron-jobs.md and extract the job details from the overview table.
    Returns a dict: {job_name: {schedule, purpose}}
    """
    if not CRON_JOBS_DOC.exists():
        print(f"ERROR: Documentation file not found: {CRON_JOBS_DOC}")
        sys.exit(1)

    content = CRON_JOBS_DOC.read_text()
    jobs = {}

    # Find the OpenClaw-Managed Jobs section table
    # Pattern: lines with | Job Name | Schedule | Purpose |
    table_started = False
    for line in content.splitlines():
        if '| Job Name | Schedule | Purpose |' in line:
            table_started = True
            continue
        if table_started:
            # Stop at the end of the table (empty line or next section header)
            if not line.strip() or line.startswith('###'):
                break
            if line.startswith('|'):
                # Skip separator lines (|---|---|...)
                if re.match(r'\|\s*-+\s*\|', line):
                    continue
                # Extract cells: | name | schedule | purpose |
                cells = [c.strip() for c in line.split('|')]
                if len(cells) >= 4:
                    name = cells[1]
                    schedule = cells[2]
                    purpose = cells[3]
                    jobs[name] = {'schedule': schedule, 'purpose': purpose}

    return jobs

def extract_cron_expr_from_schedule(schedule_str):
    """
    Extract the cron expression from a schedule string like "Daily, 9:00 AM" or "Hourly".
    Returns: (cron_expr, is_valid_guess)
    """
    s = schedule_str.lower()

    # Pattern: Daily, HH:MM AM/PM
    m = re.search(r'daily,\s*(\d{1,2}):(\d{2})\s*([ap]m)?', s)
    if m:
        hour = int(m.group(1))
        minute = int(m.group(2))
        ampm = m.group(3)
        if ampm:
            if 'p' in ampm and hour != 12:
                hour += 12
            if 'a' in ampm and hour == 12:
                hour = 0
        return f"{minute} {hour} * * *", True

    # Pattern: Hourly
    if 'hourly' in s:
        return "0 * * * *", True

    # Pattern: Weekly: "Sundays, 2:00 AM" or "Mondays, 9:00 AM"
    m = re.search(r'(sundays|mondays|tuesdays|wednesdays|thursdays|fridays|saturdays),\s*(\d{1,2}):(\d{2})\s*([ap]m)?', s)
    if m:
        day_name = m.group(1)
        hour = int(m.group(2))
        minute = int(m.group(3))
        ampm = m.group(4)
        day_map = {
            'sundays': 0, 'mondays': 1, 'tuesdays': 2, 'wednesdays': 3,
            'thursdays': 4, 'fridays': 5, 'saturdays': 6
        }
        dom = day_map[day_name]
        if ampm:
            if 'p' in ampm and hour != 12:
                hour += 12
            if 'a' in ampm and hour == 12:
                hour = 0
        return f"{minute} {hour} * * {dom}", True

    # Could not parse
    return None, False

def normalize_name(name):
    """Normalize job name for matching (lowercase, remove parens, replace dashes with spaces)."""
    n = name.lower()
    n = re.sub(r'\s*\([^)]*\)', '', n)  # remove parentheses and contents
    n = n.replace('-', ' ').strip()
    n = re.sub(r'\s+', ' ', n)
    return n

def main():
    print(f"[{datetime.now().isoformat()}] Cron documentation consistency check starting...")

    # Get actual cron jobs
    cron_data = run_cron_list()
    actual_jobs = {}
    for job in cron_data.get('jobs', []):
        name = job.get('name', 'Unnamed')
        schedule = job.get('schedule', {})
        expr = schedule.get('expr', '??')
        tz = schedule.get('tz', '')
        actual_jobs[name] = {
            'expr': expr,
            'tz': tz,
            'enabled': job.get('enabled', True)
        }

    # Get documented jobs
    doc_jobs = parse_cron_jobs_md()

    # Build normalized mappings
    actual_norm_to_real = {normalize_name(k): k for k in actual_jobs.keys()}
    doc_norm_to_real = {normalize_name(k): k for k in doc_jobs.keys()}

    mismatches = []
    missing_in_doc = []
    missing_in_cron = []

    # Check documented jobs against actual (using fuzzy matching)
    for doc_name_norm, doc_name_real in doc_norm_to_real.items():
        if doc_name_norm not in actual_norm_to_real:
            missing_in_cron.append(doc_name_real)
            continue

        actual_name_real = actual_norm_to_real[doc_name_norm]
        actual = actual_jobs[actual_name_real]
        doc_info = doc_jobs[doc_name_real]
        doc_expr, doc_ok = extract_cron_expr_from_schedule(doc_info['schedule'])

        if doc_ok and actual['expr'] != doc_expr:
            mismatches.append({
                'job': doc_name_real,
                'doc_schedule': doc_info['schedule'],
                'doc_expr': doc_expr,
                'actual_expr': actual['expr'],
                'field': 'cron expression'
            })

    # Check actual jobs against documented (fuzzy)
    for actual_name_norm, actual_name_real in actual_norm_to_real.items():
        if actual_name_norm not in doc_norm_to_real:
            missing_in_doc.append(actual_name_real)

    # Report
    if mismatches or missing_in_doc or missing_in_cron:
        print("\n" + "="*60)
        print("CRON DOCUMENTATION INCONSISTENCY DETECTED")
        print("="*60)

        if mismatches:
            print("\nMismatched cron expressions:")
            for m in mismatches:
                print(f"  {m['job']}:")
                print(f"    Documented: {m['doc_expr']} (from '{m['doc_schedule']}')")
                print(f"    Actual:     {m['actual_expr']}")

        if missing_in_doc:
            print("\nJobs in cron but NOT in documentation:")
            for name in missing_in_doc:
                expr = actual_jobs[name]['expr']
                print(f"  - {name} ({expr})")

        if missing_in_cron:
            print("\nJobs in documentation but NOT in cron:")
            for name in missing_in_cron:
                print(f"  - {name}")

        print("\nAction: Update /home/xixin/Documents/cron-jobs.md to match actual cron configuration.")
        print("="*60 + "\n")
        sys.exit(1)
    else:
        print(f"[{datetime.now().isoformat()}] All cron jobs documented correctly. ✓")
        sys.exit(0)

if __name__ == '__main__':
    main()
