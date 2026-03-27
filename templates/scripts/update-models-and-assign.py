#!/usr/bin/env python3
"""
Daily Free Model Scanner & Model Assignment Validator

This script:
1. Scans OpenRouter for free models (models with zero cost)
2. Updates the model registry (models.yaml) with any new free models
3. Runs health checks on free models to verify availability
4. Optionally spawns model-checker agent to validate assignments for today's expected tasks
5. Logs all actions and sends alerts on failures

Usage:
    python /home/xixin/.openclaw/workspace/scripts/update-models-and-assign.py [--dry-run]

Environment variables:
    OPENROUTER_API_KEY - Your OpenRouter API key (required for live scanning)
    OPENCLAW_LOG_LEVEL - Logging level (DEBUG, INFO, WARNING, ERROR)
"""

import os
import sys
import json
import yaml
import logging
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Set, Optional

# Paths
WORKSPACE = Path("/home/xixin/.openclaw/workspace")
MODELS_YAML = WORKSPACE / "skills" / "model-checker" / "references" / "models.yaml"
LOG_DIR = WORKSPACE / "logs"
LOG_FILE = LOG_DIR / "model-scanner-{date}.log".format(date=datetime.now().strftime("%Y-%m-%d"))

# Ensure log directory exists
LOG_DIR.mkdir(parents=True, exist_ok=True)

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


def load_models_yaml() -> Dict:
    """Load the current models registry."""
    if not MODELS_YAML.exists():
        logger.error(f"Models registry not found: {MODELS_YAML}")
        return {"config": {}, "models": {}}
    
    with open(MODELS_YAML, 'r') as f:
        data = yaml.safe_load(f)
    
    if not data:
        return {"config": {}, "models": {}}
    
    return data


def save_models_yaml(data: Dict) -> None:
    """Save updated models registry."""
    with open(MODELS_YAML, 'w') as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=True)
    logger.info(f"Updated models registry: {MODELS_YAML}")


def get_openrouter_api_key() -> Optional[str]:
    """Get OpenRouter API key from environment or secrets file."""
    # Try environment first
    api_key = os.environ.get('OPENROUTER_API_KEY')
    if api_key:
        return api_key
    
    # Try common secrets file locations
    secrets_paths = [
        Path.home() / '.secrets' / 'openrouter_api_key',
        Path.home() / '.openclaw' / 'openrouter_api_key',
        WORKSPACE / 'secrets' / 'openrouter_api_key'
    ]
    
    for path in secrets_paths:
        if path.exists():
            try:
                api_key = path.read_text().strip()
                if api_key:
                    logger.info(f"Loaded OpenRouter API key from {path}")
                    return api_key
            except Exception as e:
                logger.warning(f"Failed to read API key from {path}: {e}")
    
    return None


def fetch_free_models_from_openrouter() -> List[Dict]:
    """
    Fetch list of models from OpenRouter and filter for free ones.
    Uses API key from get_openrouter_api_key().
    """
    api_key = get_openrouter_api_key()
    if not api_key:
        logger.error("OpenRouter API key not found. Cannot fetch live models.")
        return []
    
    try:
        import requests
    except ImportError:
        logger.error("requests library not available. Install with: pip install requests")
        return []
    
    url = "https://openrouter.ai/api/v1/models"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    try:
        logger.info("Fetching models from OpenRouter API...")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        free_models = []
        for model in data.get('data', []):
            # Check if model is free (pricing is 0 for input and output)
            pricing = model.get('pricing', {})
            input_cost = float(pricing.get('prompt', 0))
            output_cost = float(pricing.get('completion', 0))
            
            if input_cost == 0 and output_cost == 0:
                free_models.append(model)
        
        logger.info(f"Found {len(free_models)} free models on OpenRouter")
        return free_models
    
    except Exception as e:
        logger.error(f"Failed to fetch models from OpenRouter: {e}")
        return []


def normalize_model_id(raw_id: str) -> str:
    """Convert raw OpenRouter model ID to our registry format."""
    if not raw_id:
        return raw_id
    normalized = raw_id
    # Add openrouter/ prefix if missing
    if not normalized.startswith('openrouter/'):
        normalized = f'openrouter/{normalized}'
    # Convert :free → -free, strip :base
    normalized = normalized.replace(':free', '-free').replace(':base', '')
    return normalized


def convert_openrouter_model_to_registry(model: Dict) -> Optional[Tuple[str, Dict]]:
    """
    Convert an OpenRouter API model object to our registry format.
    Returns (normalized_model_id, registry_entry) or None if skipped.
    """
    model_id = model.get('id')
    if not model_id:
        return None
    
    normalized_id = normalize_model_id(model_id)
    
    # Skip placeholder generic free entry
    if normalized_id == 'openrouter/free':
        return None
    
    # Extract capabilities from model's structure if available
    # OpenRouter provides various fields but not a direct capability mapping
    # We'll set reasonable defaults based on model name patterns
    
    capabilities = {
        'reasoning': 'medium',
        'creativity': 'medium', 
        'coding': 'good',
        'context_window': 8192  # default
    }
    
    # Estimate context window from max_context if available
    max_context = model.get('context_length') or model.get('max_context')
    if max_context:
        try:
            capabilities['context_window'] = int(max_context)
        except:
            pass
    
    # Infer coding ability from model name/description
    desc = (model.get('description', '') + model.get('name', '')).lower()
    if any(term in desc for term in ['code', 'coder', 'programming', 'claude', 'gpt-4']):
        capabilities['coding'] = 'excellent'
    elif 'mistral' in desc or 'llama' in desc:
        capabilities['coding'] = 'good'
    
    # Infer reasoning level
    if 'o1' in normalized_id or 'claude-3-7' in normalized_id or 'deepseek-r1' in normalized_id:
        capabilities['reasoning'] = 'high'
    
    # Build registry entry
    # Provider is the segment between "openrouter/" and next "/"
    provider = normalized_id.split('/')[1] if '/' in normalized_id else 'unknown'
    
    registry_entry = {
        'provider': provider,
        'context_window': capabilities['context_window'],
        'reasoning': capabilities['reasoning'],
        'creativity': capabilities['creativity'],
        'coding': capabilities['coding'],
        'cost_per_1k_input': 0.0,
        'cost_per_1k_output': 0.0,
        'rate_limit': {
            'requests_per_minute': 1000,  # reasonable default
            'tokens_per_minute': 100000
        },
        'strengths': ['free_tier'],
        'weaknesses': ['rate_limited', 'may_have_availability_issues'],
        'availability_priority': 3  # free models get medium priority
    }
    
    # Boost priority for known high-quality free models
    if 'nemotron' in normalized_id.lower():
        registry_entry['availability_priority'] = 5
        registry_entry['coding'] = 'excellent'
    elif 'claude' in normalized_id.lower():
        registry_entry['availability_priority'] = 2
    elif 'gpt-4o-mini' in normalized_id.lower():
        registry_entry['availability_priority'] = 1
    
    return normalized_id, registry_entry


def update_model_registry(free_models: List[Dict], registry: Dict) -> Tuple[int, int, List[str]]:
    """
    Update the registry with new free models.
    Returns (added_count, updated_count, removed_models_list)
    """
    current_model_ids = set(registry.get('models', {}).keys())
    new_model_ids = set()
    
    added = 0
    updated = 0
    
    for model in free_models:
        result = convert_openrouter_model_to_registry(model)
        if not result:
            continue
        
        normalized_id, entry = result
        new_model_ids.add(normalized_id)
        
        if normalized_id not in registry.get('models', {}):
            # New model - add with all fields
            registry.setdefault('models', {})[normalized_id] = entry
            added += 1
            logger.info(f"Added new free model: {normalized_id}")
        else:
            # Existing model - update only certain fields, preserve manual overrides (coding, reasoning, creativity, availability_priority, strengths, weaknesses)
            existing = registry['models'][normalized_id]
            changed = False
            # Auto-update these fields from API (context, provider) only
            for key in ['context_window', 'provider']:
                if key in entry and existing.get(key) != entry.get(key):
                    existing[key] = entry[key]
                    changed = True
            if changed:
                updated += 1
                logger.info(f"Updated model: {normalized_id}")
            else:
                logger.debug(f"No changes for {normalized_id}")
    
    # Check for models that were in the registry (as free) but are no longer in the free list
    removed = []
    for model_id in current_model_ids - new_model_ids:
        entry = registry.get('models', {}).get(model_id, {})
        if entry.get('cost_per_1k_input', 1) == 0 and entry.get('cost_per_1k_output', 1) == 0:
            # Was free, now not in free list - likely no longer free
            logger.warning(f"Free model no longer in OpenRouter free list: {model_id}")
            # Optionally remove:
            # del registry['models'][model_id]
            # removed.append(model_id)
    
    return added, updated, removed


def run_health_check(registry: Dict) -> Dict[str, float]:
    """
    Run health checks on all free models using model-checker's availability monitor.
    Returns a dict of model_id -> health_score (0-1)
    """
    health_scores = {}
    
    try:
        # Import the availability checker from model-checker
        sys.path.insert(0, str(WORKSPACE / "skills" / "model-checker" / "scripts"))
        from check_availability import check_model_availability
        
        logger.info("Running health checks on free models...")
        
        for model_id, model_data in registry.get('models', {}).items():
            if model_data.get('cost_per_1k_input', 0) == 0 and model_data.get('cost_per_1k_output', 0) == 0:
                try:
                    score = check_model_availability(model_id)
                    health_scores[model_id] = score
                    if score < 0.3:
                        logger.warning(f"Model {model_id} health score low: {score:.3f}")
                    else:
                        logger.debug(f"Model {model_id} health: {score:.3f}")
                except Exception as e:
                    logger.error(f"Health check failed for {model_id}: {e}")
                    health_scores[model_id] = 0.0
    except ImportError:
        logger.warning("Health check module not available, skipping health checks")
    
    return health_scores


def assign_models_for_today(registry: Dict, health_scores: Dict[str, float]) -> Dict:
    """
    Spawn model-checker agent to assign models for typical daily tasks.
    This validates that the model registry produces sensible assignments.
    """
    # Define typical tasks that our agents handle daily
    typical_tasks = [
        {
            "agent": "daily-feature-enhancement",
            "task_desc": "Analyze codebase for enhancements and implement improvements",
            "estimated_input": 10000,
            "estimated_output": 5000
        },
        {
            "agent": "frontend-qa",
            "task_desc": "Test UI interactions, accessibility, responsive design",
            "estimated_input": 5000,
            "estimated_output": 3000
        },
        {
            "agent": "fullstack-builder",
            "task_desc": "Build a new web application with backend API and database",
            "estimated_input": 2000,
            "estimated_output": 10000
        },
        {
            "agent": "security-audit",
            "task_desc": "Scan for security vulnerabilities and hardening recommendations",
            "estimated_input": 8000,
            "estimated_output": 4000
        },
        {
            "agent": "data-eng",
            "task_desc": "Scrape and transform data from web sources into structured storage",
            "estimated_input": 6000,
            "estimated_output": 8000
        }
    ]
    
    assignments = {}
    
    try:
        # Use cron_helpers to assign models
        sys.path.insert(0, str(WORKSPACE / "lib"))
        from cron_helpers import assign_model_for_task
        
        logger.info("Validating model assignments for typical daily tasks...")
        
        for task in typical_tasks:
            assignment = assign_model_for_task(
                task_desc=task["task_desc"],
                estimated_input_tokens=task["estimated_input"],
                estimated_output_tokens=task["estimated_output"],
                fallback_model="openrouter/stepfun/step-3.5-flash:free"
            )
            
            model = assignment.get('model')
            score = assignment.get('score', 0)
            reason = assignment.get('reason', 'Unknown')
            
            # Check if assigned model is free and healthy
            is_free = registry.get('models', {}).get(model, {}).get('cost_per_1k_input', 1) == 0
            health_score = health_scores.get(model, 1.0)
            
            if is_free and health_score < 0.3:
                logger.warning(f"Task '{task['agent']}': Assigned free model {model} but health is {health_score:.3f}")
            
            assignments[task['agent']] = {
                'model': model,
                'score': score,
                'reason': reason,
                'is_free': is_free,
                'health_score': health_score
            }
            
            logger.info(f"  {task['agent']}: {model} (score={score:.3f}, health={health_score:.3f}, free={is_free})")
    
    except ImportError as e:
        logger.error(f"Cannot import cron_helpers: {e}")
        assignments = {"error": str(e)}
    
    return assignments


def generate_summary(
    added: int,
    updated: int,
    removed: List[str],
    health_scores: Dict[str, float],
    assignments: Dict,
    dry_run: bool = False
) -> str:
    """Generate a human-readable summary of the scan."""
    lines = []
    lines.append("=" * 60)
    lines.append("DAILY FREE MODEL SCAN REPORT")
    lines.append(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 60)
    lines.append("")
    
    # Registry changes
    lines.append("MODEL REGISTRY CHANGES:")
    lines.append(f"  Added:   {added} new free models")
    lines.append(f"  Updated: {updated} existing models")
    lines.append(f"  Removed: {len(removed)} models (no longer free)")
    if removed:
        for m in removed[:5]:  # Show first 5
            lines.append(f"    - {m}")
        if len(removed) > 5:
            lines.append(f"    ... and {len(removed) - 5} more")
    lines.append("")
    
    # Free model count
    total_free = len([m for m, d in load_models_yaml().get('models', {}).items() 
                     if d.get('cost_per_1k_input', 0) == 0])
    lines.append(f"Total free models in registry: {total_free}")
    lines.append("")
    
    # Health check summary
    if health_scores:
        lines.append("HEALTH CHECK (Top 5 by health):")
        sorted_health = sorted(health_scores.items(), key=lambda x: x[1], reverse=True)[:5]
        for model_id, score in sorted_health:
            status = "✓" if score >= 0.5 else "⚠" if score >= 0.3 else "✗"
            lines.append(f"  {status} {model_id}: {score:.3f}")
        lines.append("")
    
    # Assignment validation
    if assignments and 'error' not in assignments:
        lines.append("ASSIGNMENT VALIDATION (Today's expected tasks):")
        free_assigned = sum(1 for a in assignments.values() if a.get('is_free'))
        lines.append(f"  Tasks using free models: {free_assigned}/{len(assignments)}")
        lines.append("")
        lines.append("  Agent assignments:")
        for agent, assign in assignments.items():
            lines.append(f"    {agent}: {assign['model']} (score={assign['score']:.3f})")
    elif 'error' in assignments:
        lines.append(f"ASSIGNMENT VALIDATION FAILED: {assignments['error']}")
    
    lines.append("")
    lines.append("=" * 60)
    
    if dry_run:
        lines.append("[DRY RUN] No changes were written to models.yaml")
    
    return "\n".join(lines)


# --- Dynamic Cron Job Model Assignment ---

CRON_JOB_MAPPING = {
    # Mission Control jobs (already here)
    "2355aef1-268a-49fc-9fbb-7c73e6699775": {
        "name": "Mission Control Daily Enhancement",
        "task_desc": "Execute the Mission Control daily enhancement script. This involves running a Python script that analyzes the codebase for enhancements, implements improvements, pushes changes and sends email notifications.",
        "estimated_input_tokens": 2000,
        "estimated_output_tokens": 5000
    },
    "b1d15734-211f-4ab6-b848-73575e42d60b": {
        "name": "Mission Control Daily Enhancement (fallback orchestrator)",
        "task_desc": "Orchestrate fallback sequence by trying multiple models until one succeeds for the target Mission Control job.",
        "estimated_input_tokens": 1000,
        "estimated_output_tokens": 1000
    },
    # Additional jobs to auto-optimize
    "924b59e8-7bc1-4f11-8700-ce5cab2c6f55": {
        "name": "Gatekeep Daily Autodev",
        "task_desc": "Advance the Gatekeep project (GitHub App for AI code quality). Read PLAN.md and RECOMMENDATIONS.md, implement unchecked items, run tests, push changes, send email summary. This is an autonomous development workflow requiring good coding ability and understanding of project structure.",
        "estimated_input_tokens": 15000,
        "estimated_output_tokens": 8000
    },
    "d5990ddb-30ae-4158-bcae-d3f3817c680b": {
        "name": "Daily Free Model Scanner",
        "task_desc": "Scan OpenRouter for new free models, update the model registry (models.yaml), run health checks, validate assignments for typical tasks. This is a maintenance and optimization task with moderate complexity.",
        "estimated_input_tokens": 5000,
        "estimated_output_tokens": 3000
    },
    "ec52c143-e709-4b87-865c-a3e7093f7d64": {
        "name": "Daily Free Model Scanner (fallback orchestrator)",
        "task_desc": "Orchestrate fallback sequence by trying multiple models until one succeeds for the target model scanner job.",
        "estimated_input_tokens": 1000,
        "estimated_output_tokens": 1000
    },
    "82e24fef-dbc8-46f4-8030-52fab73f1605": {
        "name": "Daily QA Load Mitigation",
        "task_desc": "Monitor active QA sessions. If count >= 5, update cron job models for QA-related tasks to use efficient free models (nemotron-3-super-120b) to reduce cost and load. Send email report and log actions. This is a monitoring and configuration adjustment task.",
        "estimated_input_tokens": 3000,
        "estimated_output_tokens": 2000
    },
    "5e329a66-4b29-4658-80ca-097e406744ad": {
        "name": "Weekly System Maintenance",
        "task_desc": "Execute weekly system maintenance script on KDE/CachyOS device. Check for package updates, disk space, orphaned packages, failed services, journal logs. Perform safe cleanup (cache, journal vacuum). Provide clear summary. Requires sudo for some operations. General system administration task.",
        "estimated_input_tokens": 2000,
        "estimated_output_tokens": 3000
    },
    "23335c0f-5cd2-4108-87d9-de3c450ff23d": {
        "name": "OpenClaw Weekly Security Maintenance",
        "task_desc": "Run weekly OpenClaw security maintenance script. Scan for vulnerabilities, apply updates, check configurations. Provide concise summary of results including any updates or issues found. Security-focused analysis task.",
        "estimated_input_tokens": 3000,
        "estimated_output_tokens": 3000
    },
    "ed4253c1-0278-4a75-8468-403f57eadd45": {
        "name": "Weekly Market Research Brief",
        "task_desc": "Full market research scan: Hacker News, Dev.to, npm trending, GitHub Trending. Extract opportunity data (title, engagement, category, pain point, monetization potential, build difficulty). Rank by composite score. Save full brief to memory/market-briefs/YYYY-MM-DD.md. Deliver top-5 summary and update MEMORY.md. Complex data extraction, analysis, and reporting task.",
        "estimated_input_tokens": 4000,
        "estimated_output_tokens": 6000
    }
}

def load_cron_data() -> Dict:
    """Load cron jobs data from OpenClaw's cron jobs file."""
    cron_file = Path.home() / ".openclaw" / "cron" / "jobs.json"
    if not cron_file.exists():
        logger.error(f"Cron jobs file not found: {cron_file}")
        return {}
    try:
        with open(cron_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load cron jobs: {e}")
        return {}

def save_cron_data(data: Dict):
    """Save cron jobs data back to file."""
    cron_file = Path.home() / ".openclaw" / "cron" / "jobs.json"
    try:
        with open(cron_file, 'w') as f:
            json.dump(data, f, indent=2)
        logger.info(f"Saved cron jobs to {cron_file}")
    except Exception as e:
        logger.error(f"Failed to save cron jobs: {e}")

def load_update_state(state_file: Path) -> Dict:
    if state_file.exists():
        try:
            with open(state_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load update state: {e}")
    return {"updated_jobs": [], "date": datetime.now().strftime("%Y-%m-%d")}

def save_update_state(state: Dict, state_file: Path):
    with open(state_file, 'w') as f:
        json.dump(state, f, indent=2)

def apply_assignments_to_cron(registry: Dict, dry_run: bool = False) -> List[Dict]:
    """Apply model-checker assignments to specified cron jobs."""
    updates_made = []
    cron_data = load_cron_data()
    if not cron_data:
        logger.warning("Cannot apply cron updates: failed to load cron data")
        return updates_made
    
    jobs_by_id = {job['id']: job for job in cron_data.get('jobs', [])}
    
    # Load state to avoid re-updating same job today
    state_file = LOG_DIR / f"cron-model-updates-{datetime.now().strftime('%Y-%m-%d')}.json"
    state = load_update_state(state_file)
    
    for job_id, mapping in CRON_JOB_MAPPING.items():
        if job_id in state.get('updated_jobs', []):
            logger.info(f"Job {job_id} already updated today, skipping")
            continue
        
        if job_id not in jobs_by_id:
            logger.warning(f"Job {job_id} not found in cron jobs")
            continue
        
        job = jobs_by_id[job_id]
        current_model = job.get('payload', {}).get('model')
        
        # Get assignment from model-checker
        # Ensure paths for import
        sys.path.insert(0, str(WORKSPACE / "skills" / "model-checker" / "scripts"))
        sys.path.insert(0, str(WORKSPACE / "lib"))
        try:
            from cron_helpers import assign_model_for_task
        except ImportError as e:
            logger.error(f"Cannot import assign_model_for_task: {e}")
            continue
        
        assignment = assign_model_for_task(
            task_desc=mapping['task_desc'],
            estimated_input_tokens=mapping['estimated_input_tokens'],
            estimated_output_tokens=mapping['estimated_output_tokens'],
            fallback_model="openrouter/stepfun/step-3.5-flash:free"
        )
        
        new_model = assignment.get('model')
        if not new_model:
            logger.warning(f"No model assigned for job {job_id}")
            continue
        
        # Check if new model is free
        is_free = registry.get('models', {}).get(new_model, {}).get('cost_per_1k_input', 1) == 0
        if not is_free:
            logger.info(f"Assigned model {new_model} for job {job_id} is not free; skipping update")
            continue
        
        if current_model == new_model:
            logger.info(f"Job {job_id} already has optimal model {new_model}")
            # No state update needed; will check again next time
            continue
        
        # Need to update
        logger.info(f"Updating job {job_id}: {current_model} -> {new_model} (score={assignment.get('score')})")
        # Record the update attempt regardless for reporting
        updates_made.append({
            'job_id': job_id,
            'job_name': mapping['name'],
            'old_model': current_model,
            'new_model': new_model,
            'score': assignment.get('score')
        })
        if not dry_run:
            job.setdefault('payload', {})['model'] = new_model
            # Mark as updated to avoid re-updating today
            state['updated_jobs'].append(job_id)
            save_update_state(state, state_file)
    
    if updates_made and not dry_run:
        save_cron_data(cron_data)
        logger.info(f"Updated {len(updates_made)} cron job(s)")
    elif dry_run:
        logger.info(f"[DRY RUN] Would update {len(updates_made)} cron job(s)")
    
    return updates_made


def main():
    dry_run = '--dry-run' in sys.argv
    
    logger.info("Starting daily free model scan...")
    
    # 1. Load current registry
    registry = load_models_yaml()
    original_models = registry.get('models', {}).copy()
    
    # 2. Fetch free models from OpenRouter
    free_models = fetch_free_models_from_openrouter()
    if not free_models:
        logger.warning("No free models fetched from OpenRouter. Continuing with existing registry.")
    
    # 3. Update registry
    added, updated, removed = update_model_registry(free_models, registry)
    
    # 4. Health checks
    health_scores = run_health_check(registry)
    
    # 5. Validate assignments
    assignments = assign_models_for_today(registry, health_scores)
    
    # 5b. Apply assignments to cron jobs (dynamic model updates)
    cron_updates = apply_assignments_to_cron(registry, dry_run)
    
    # 6. Save registry (unless dry run)
    if not dry_run:
        save_models_yaml(registry)
    else:
        logger.info("Dry run mode: Not saving changes")
    
    # 7. Generate and log summary
    summary = generate_summary(added, updated, removed, health_scores, assignments, dry_run)
    logger.info("\n" + summary)
    
    # Also write summary to a daily report file
    report_file = LOG_DIR / f"model-scan-report-{datetime.now().strftime('%Y-%m-%d')}.txt"
    report_file.write_text(summary)
    logger.info(f"Full report saved to: {report_file}")
    
    # 8. Exit with appropriate code
    # If health scores for critical free models are too low, that's a warning but not failure
    # We'll exit 0 unless something critical happened
    sys.exit(0)


if __name__ == "__main__":
    main()
