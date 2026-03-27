#!/usr/bin/env python3
"""
Dynamic Model Assignment Agent for Cron Jobs

This agent:
1. Loads its job definition from state file (passed via argument or default)
2. Uses model-checker to assign optimal model
3. Spawns the actual worker with that model
4. Updates state file for recovery

Usage:
    python /home/xixin/.openclaw/workspace/scripts/cron-dynamic-agent.py --job-id <job_id> --state-file <path>

State file format:
{
  "version": "1.0",
  "created": "<timestamp>",
  "jobs": {
    "<job_id>": {
      "name": "...",
      "type": "agent_task",
      "description": "...",
      "task_desc": "...",
      "estimated_input_tokens": 2000,
      "estimated_output_tokens": 5000,
      "command": "...",
      "verify_report": "...",
      "fail_on_error": true
    }
  }
}
"""

import sys
import os
import json
import argparse
from pathlib import Path
from datetime import datetime

# Add model-checker and lib to path
sys.path.insert(0, str(Path(__file__).parent.parent / "skills" / "model-checker" / "scripts"))
sys.path.insert(0, str(Path(__file__).parent.parent / "lib"))

# Import after path setup
try:
    from cron_helpers import assign_model_for_task, spawn_agent_with_model
except ImportError as e:
    print(f"ERROR: Cannot import cron_helpers: {e}")
    sys.exit(1)


def load_state(state_file: Path) -> dict:
    """Load the dynamic state file."""
    if not state_file.exists():
        print(f"ERROR: State file not found: {state_file}")
        sys.exit(1)
    
    with open(state_file, 'r') as f:
        return json.load(f)


def save_state(state: dict, state_file: Path):
    """Save updated state to file."""
    state['last_modified'] = datetime.now().isoformat()
    with open(state_file, 'w') as f:
        json.dump(state, f, indent=2)


def get_job_definition(state: dict, job_id: str) -> dict:
    """Retrieve job definition from state."""
    jobs = state.get('jobs', {})
    if job_id not in jobs:
        print(f"ERROR: Job ID {job_id} not found in state file")
        sys.exit(1)
    return jobs[job_id]


def main():
    parser = argparse.ArgumentParser(description="Dynamic Model Assignment Agent")
    parser.add_argument("--job-id", required=True, help="Job ID to execute")
    parser.add_argument("--state-file", default="/home/xixin/.openclaw/workspace/temp/cron-dynamic-models-state.json",
                        help="Path to state file")
    parser.add_argument("--resume", action="store_true", help="Resume from previous state if available")
    
    args = parser.parse_args()
    state_file = Path(args.state_file)
    job_id = args.job_id
    
    # Load state
    state = load_state(state_file)
    
    # Check if we have a previous assignment for this job
    job_state = state.get('job_states', {}).get(job_id, {})
    if args.resume and job_state.get('status') == 'assigned' and job_state.get('worker_session'):
        print(f"Resuming job {job_id} from previous assignment")
        print(f"Worker session: {job_state['worker_session']}")
        # For now, just report; we'd need to poll the worker session status
        sys.exit(0)
    
    # Get job definition
    job_def = get_job_definition(state, job_id)
    print(f"Job: {job_def['name']}")
    print(f"Description: {job_def['description']}")
    
    # Step 1: Assign model via model-checker
    print("\nAssigning optimal model...")
    assignment = assign_model_for_task(
        task_desc=job_def['task_desc'],
        estimated_input_tokens=job_def['estimated_input_tokens'],
        estimated_output_tokens=job_def['estimated_output_tokens']
    )
    
    if assignment.get('assignment_failed'):
        print(f"WARNING: Model assignment used fallback: {assignment['reason']}")
    else:
        print(f"Model assigned: {assignment['model']} (score={assignment['score']:.3f})")
    
    selected_model = assignment['model']
    
    # Step 2: Build the worker task prompt
    # The worker agent will execute the command directly, we pass it as instructions
    task_prompt = f"""You are a cron job worker. Execute the following command and report the result.

Command:
{job_def['command']}

Requirements:
- Run the command exactly as shown.
- If the command produces output files, check for them after completion.
- If verify_report pattern is provided, check that the expected report file exists (use date substitution: {datetime.now().strftime('%Y-%m-%d')} for {{date}}).
- If fail_on_error is true and the command fails (non-zero exit code), exit with an informative error message.
- Provide a clear summary of what happened, including any errors.

Do not send any emails yourself unless explicitly part of the command."""
    
    # Step 3: Spawn the worker agent
    print(f"\nSpawning worker agent with model {selected_model}...")
    success, session_key = spawn_agent_with_model(
        agent_label="generic-agent",  # We'll use a generic agent that can execute system commands
        task_prompt=task_prompt,
        model_id=selected_model,
        runtime="subagent",
        timeout_seconds=900  # 15 minutes max
    )
    
    if not success:
        print("ERROR: Failed to spawn worker agent")
        sys.exit(1)
    
    print(f"Worker agent spawned: session={session_key}")
    
    # Step 4: Save state for recovery
    job_state = {
        'status': 'assigned',
        'assigned_model': selected_model,
        'assignment_score': assignment.get('score'),
        'assignment_reason': assignment.get('reason'),
        'worker_session': session_key,
        'spawned_at': datetime.now().isoformat()
    }
    
    if 'job_states' not in state:
        state['job_states'] = {}
    state['job_states'][job_id] = job_state
    
    save_state(state, state_file)
    print(f"\nState saved to {state_file}")
    
    # Exit successfully; the worker agent will run independently
    sys.exit(0)


if __name__ == "__main__":
    main()
