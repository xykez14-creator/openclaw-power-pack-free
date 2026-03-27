"""Cron Job Helper Functions for OpenClaw Agent Orchestration

Provides reusable utilities for cron scripts that need to:
- Assign optimal models to tasks
- Spawn agents with proper configuration
- Track and report results

Usage:
    from cron_helpers import assign_model_for_task, spawn_agent_with_model
    
    # In your cron job:
    assignment = assign_model_for_task(
        task_desc="Your task description",
        estimated_input_tokens=5000,
        estimated_output_tokens=2000
    )
    spawn_agent_with_model(
        agent_label="your-agent",
        task_prompt=task_prompt,
        model_id=assignment["model"],
        runtime="subagent"
    )
"""

import sys
import os
from pathlib import Path
from typing import Dict, Optional, Tuple

# Add model-checker scripts directory to path for direct module import
MODEL_CHECKER_SCRIPTS = "/home/xixin/.openclaw/workspace/skills/model-checker/scripts"
if MODEL_CHECKER_SCRIPTS not in sys.path:
    sys.path.insert(0, MODEL_CHECKER_SCRIPTS)


def assign_model_for_task(
    task_desc: str,
    estimated_input_tokens: int = 2000,
    estimated_output_tokens: int = 1000,
    fallback_model: str = "openrouter/stepfun/step-3.5-flash:free"
) -> Dict:
    """
    Assign the optimal model for a given task using model-checker.
    
    Args:
        task_desc: Natural language description of the task
        estimated_input_tokens: Estimated token count for input/context
        estimated_output_tokens: Estimated token count for expected output
        fallback_model: Default model to use if assignment fails
        
    Returns:
        Assignment dictionary with keys:
        - model: selected model ID (or fallback if assignment fails)
        - score: confidence score (0-1)
        - reason: human-readable explanation
        - fallback_models: list of alternatives
        - assignment_failed: bool (true if using fallback)
    """
    try:
        import assign  # from model-checker/scripts/assign.py
        assign_model = assign.assign_model
        
        assignment = assign_model(
            task=task_desc,
            input_tokens=estimated_input_tokens,
            output_tokens=estimated_output_tokens
        )
        
        if assignment.get("model"):
            assignment["assignment_failed"] = False
            return assignment
        else:
            # No suitable model found, use fallback
            return {
                "model": fallback_model,
                "score": 0.0,
                "reason": assignment.get("reason", "No model met requirements"),
                "fallback_models": [],
                "assignment_failed": True
            }
    except ImportError as e:
        return {
            "model": fallback_model,
            "score": 0.0,
            "reason": f"model-checker not available: {e}",
            "fallback_models": [],
            "assignment_failed": True
        }
    except Exception as e:
        return {
            "model": fallback_model,
            "score": 0.0,
            "reason": f"Assignment error: {e}",
            "fallback_models": [],
            "assignment_failed": True
        }


def spawn_agent_with_model(
    agent_label: str,
    task_prompt: str,
    model_id: str,
    runtime: str = "subagent",
    mode: str = "run",
    timeout_seconds: Optional[int] = None
) -> Tuple[bool, Optional[str]]:
    """
    Spawn an agent with the specified model.
    
    Args:
        agent_label: Agent type (e.g., "fullstack-builder", "coding-agent")
        task_prompt: Full task prompt for the agent
        model_id: Model identifier (from OpenRouter)
        runtime: "subagent" or "acp"
        mode: "run" (one-shot) or "session" (persistent)
        timeout_seconds: Optional timeout for the agent task
        
    Returns:
        (success, session_key) tuple
    """
    try:
        import openclaw
        result = openclaw.sessions_spawn(
            task=task_prompt,
            mode=mode,
            runtime=runtime,
            label=agent_label,
            model=model_id,
            **({"timeoutSeconds": timeout_seconds} if timeout_seconds else {})
        )
        session_key = result.get('sessionKey')
        return True, session_key
    except ImportError:
        # Fallback to CLI
        try:
            import subprocess
            cmd = [
                'openclaw', 'agent', 
                '--agent', agent_label, 
                '-m', task_prompt, 
                '--local'
            ]
            if timeout_seconds:
                cmd.extend(['--timeout', str(timeout_seconds)])
                
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds or 600
            )
            if result.returncode == 0:
                return True, None  # CLI doesn't return session key easily
            else:
                return False, None
        except Exception as e:
            print(f"Agent spawn failed: {e}")
            return False, None
    except Exception as e:
        print(f"Agent spawn failed: {e}")
        return False, None


def assign_and_spawn(
    agent_label: str,
    task_desc: str,
    task_prompt: str,
    estimated_input_tokens: int = 2000,
    estimated_output_tokens: int = 1000,
    runtime: str = "subagent",
    log_func=None
) -> Dict:
    """
    Convenience function: assign model then spawn agent in one call.
    
    Args:
        agent_label: Agent type
        task_desc: Short description for model assignment
        task_prompt: Full detailed prompt for the agent
        estimated_input_tokens: Context size estimate
        estimated_output_tokens: Expected output size
        runtime: "subagent" or "acp"
        log_func: Optional logging function (e.g., print or custom logger)
        
    Returns:
        Dictionary with assignment info and spawn result:
        {
            "assignment": {...},  # from assign_model_for_task
            "spawned": bool,
            "session_key": str or None,
            "error": str or None
        }
    """
    def log(msg):
        if log_func:
            log_func(msg)
        else:
            print(msg)
    
    # Step 1: Assign model
    log(f"Assigning model for task: {task_desc[:60]}...")
    assignment = assign_model_for_task(
        task_desc=task_desc,
        estimated_input_tokens=estimated_input_tokens,
        estimated_output_tokens=estimated_output_tokens
    )
    
    if assignment.get("assignment_failed"):
        log(f"⚠ Model assignment used fallback: {assignment['reason']}")
    else:
        log(f"✓ Model assigned: {assignment['model']} (score={assignment['score']:.3f})")
    
    # Step 2: Spawn agent
    log(f"Spawning {agent_label} with model={assignment['model']}...")
    success, session_key = spawn_agent_with_model(
        agent_label=agent_label,
        task_prompt=task_prompt,
        model_id=assignment["model"],
        runtime=runtime
    )
    
    if success:
        log(f"✓ Agent spawned successfully" + (f" (session: {session_key})" if session_key else ""))
    else:
        log(f"✗ Agent spawn failed")
    
    return {
        "assignment": assignment,
        "spawned": success,
        "session_key": session_key,
        "error": None if success else "Spawn failed"
    }


__all__ = [
    "assign_model_for_task",
    "spawn_agent_with_model",
    "assign_and_spawn",
    "assign_and_spawn_with_resilience"
]


def assign_and_spawn_with_resilience(
    agent_label: str,
    task_desc: str,
    task_prompt: str,
    estimated_input_tokens: int = 2000,
    estimated_output_tokens: int = 1000,
    runtime: str = "subagent",
    max_retries: int = 2,
    timeout_seconds: int = 600,
    log_func=None
) -> Dict:
    """
    Assign model, spawn agent, and automatically retry with fallback models on failure.
    
    Implements the Sub-Agent Resilience policy from coordination-policy.md.
    
    Strategy:
    1. Get initial assignment (primary model + fallback list)
    2. Try primary; if fails, try fallbacks in order
    3. If all exhausted, do a fresh assignment and try again (up to max_retries)
    
    Args:
        agent_label: Agent type to spawn
        task_desc: Short description for model assignment
        task_prompt: Full detailed prompt for the agent
        estimated_input_tokens: Context size estimate
        estimated_output_tokens: Expected output size
        runtime: "subagent" or "acp"
        max_retries: Maximum number of retry attempts (default 2)
        timeout_seconds: Timeout for each agent run (default 600)
        log_func: Optional logging function
        
    Returns:
        Dictionary with final result:
        {
            "success": bool,
            "session_key": str or None,
            "attempts": [
                {"attempt": 1, "model": "...", "status": "success|error", "error": "...", "session_key": "..."}
            ],
            "final_model": str,
            "final_error": str or None
        }
    """
    def log(msg):
        if log_func:
            log_func(msg)
        else:
            print(msg)
    
    attempts = []
    tried_models = set()
    last_error = None
    
    # First assignment gives us primary + fallbacks
    assignment = assign_model_for_task(
        task_desc=task_desc,
        estimated_input_tokens=estimated_input_tokens,
        estimated_output_tokens=estimated_output_tokens
    )
    
    # Build candidate list: [primary, ...fallbacks]
    candidate_models = [assignment.get("model")] + [f["model"] for f in assignment.get("fallbacks", [])]
    candidate_models = [m for m in candidate_models if m]  # filter None
    
    # If assignment failed and no model, we have to use some default
    if not candidate_models:
        candidate_models = ["openrouter/stepfun/step-3.5-flash:free"]
        log(f"⚠ No models from assignment, using hardcoded fallback")
    
    # We'll iterate through candidates, and if we exhaust them, do a fresh assignment
    total_attempts_allowed = max_retries + 2  # initial + retries (each may yield new candidate list)
    attempt_num = 1
    
    while attempt_num <= total_attempts_allowed:
        # Determine which model to try for this attempt
        if attempt_num <= len(candidate_models):
            model_id = candidate_models[attempt_num - 1]
        else:
            # Exhausted initial candidate list; get fresh assignment
            log(f"↻ Exhausted initial candidates, fetching fresh assignment...")
            assignment = assign_model_for_task(
                task_desc=task_desc,
                estimated_input_tokens=estimated_input_tokens,
                estimated_output_tokens=estimated_output_tokens
            )
            candidate_models = [assignment.get("model")] + [f["model"] for f in assignment.get("fallbacks", [])]
            candidate_models = [m for m in candidate_models if m and m not in tried_models]
            if not candidate_models:
                log(f"❌ No new models available after fresh assignment")
                last_error = "No models available"
                break
            model_id = candidate_models[0]
        
        if model_id in tried_models:
            # Should not happen due to filtering, but guard
            log(f"↻ Model {model_id} already tried, skipping")
            attempt_num += 1
            continue
        
        log(f"\n--- Attempt {attempt_num} | Model: {model_id} ---")
        
        # Spawn agent with timeout
        try:
            success, session_key = spawn_agent_with_model(
                agent_label=agent_label,
                task_prompt=task_prompt,
                model_id=model_id,
                runtime=runtime,
                timeout_seconds=timeout_seconds
            )
            
            attempt_record = {
                "attempt": attempt_num,
                "model": model_id,
                "status": "success" if success else "error",
                "session_key": session_key if success else None
            }
            
            if success:
                log(f"✓ Attempt {attempt_num} succeeded with {model_id}")
                attempts.append(attempt_record)
                return {
                    "success": True,
                    "session_key": session_key,
                    "attempts": attempts,
                    "final_model": model_id,
                    "final_error": None
                }
            else:
                log(f"✗ Attempt {attempt_num} failed (spawn error)")
                attempt_record["error"] = "Spawn failed"
                attempts.append(attempt_record)
                tried_models.add(model_id)
                last_error = "Spawn failed"
                
        except Exception as e:
            log(f"✗ Attempt {attempt_num} raised exception: {str(e)[:100]}")
            attempt_record = {
                "attempt": attempt_num,
                "model": model_id,
                "status": "error",
                "error": str(e)
            }
            attempts.append(attempt_record)
            tried_models.add(model_id)
            last_error = str(e)
        
        attempt_num += 1
    
    # All attempts failed
    log(f"❌ All attempts exhausted. Last error: {last_error}")
    return {
        "success": False,
        "session_key": None,
        "attempts": attempts,
        "final_model": attempts[-1]["model"] if attempts else None,
        "final_error": last_error
    }
