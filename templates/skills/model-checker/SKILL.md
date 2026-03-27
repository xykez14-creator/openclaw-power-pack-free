---
name: model-checker
description: "Intelligent model assignment based on task requirements, model capabilities, and current availability. Automatically selects the optimal model for any given task by analyzing task complexity, domain, required reasoning, cost constraints, and model health metrics. Use when: (1) routing tasks to appropriate models for best performance/cost ratio, (2) managing model quotas and rate limits, (3) implementing model fallback strategies, (4) optimizing multi-model workloads, (5) providing model recommendations for agent execution."
---

# Model Checker Agent

## Overview

The Model Checker agent provides intelligent model routing by analyzing task requirements against available models' capabilities and current system state. It factors in:

- **Task complexity** (simple retrieval vs. complex reasoning vs. creative generation)
- **Domain specificity** (coding, research, analysis, general conversation)
- **Context window needs** (token requirements)
- **Cost sensitivity** (budget constraints, token optimization)
- **Model health** (rate limits, errors, latency)
- **Quality requirements** (precision vs. speed trade-offs)

## When to Use This Skill

Trigger this skill when:
- An agent needs to select a model for a specific task
- Implementing automatic model fallback on quota exhaustion
- Optimizing costs across a multi-model deployment
- Building model-agnostic workflows that adapt to availability
- Generating model recommendations for manual routing decisions

## Quick Start

```python
from model_checker import ModelChecker

checker = ModelChecker()
# Analyze task and get recommended model
recommendation = checker.assign_model(
    task="Review this PR for security vulnerabilities",
    constraints={"budget": "low", "max_latency": 5000}
)
# recommendation: {
#   "model": "openrouter/anthropic/claude-3-7-sonnet",
#   "reason": "Best security analysis capabilities, within budget",
#   "fallback": ["openrouter/openai/gpt-4-turbo", "openrouter/mistral/medium"]
# }
```

## Core Components

### 1. Model Registry (`references/models.yaml`)

Define available models with their capabilities, costs, and constraints:

```yaml
models:
  openrouter/anthropic/claude-3-7-sonnet:
    provider: anthropic
    context_window: 200000
    reasoning: high
    creativity: medium
    coding: excellent
    cost_per_1k_input: 0.003
    cost_per_1k_output: 0.015
    rate_limit:
      requests_per_minute: 1000
      tokens_per_minute: 80000
    strengths:
      - security_analysis
      - complex_reasoning
      - code_review
    weaknesses:
      - high_cost
    availability_priority: 1

  openrouter/openai/gpt-4-turbo:
    provider: openai
    context_window: 128000
    reasoning: high
    creativity: high
    coding: excellent
    cost_per_1k_input: 0.01
    cost_per_1k_output: 0.03
    # ...
```

### 2. Task Analyzer (`scripts/analyze_task.py`)

Extracts task requirements from natural language descriptions:

- **Complexity detection**: Simple (≤100 tokens), Medium (retrieval/synthesis), Complex (multi-step reasoning), Expert (domain-specific)
- **Domain classification**: coding, research, analysis, creative, conversation, translation, math, security
- **Context estimation**: Token count prediction based on input size + expected output
- **Constraint parsing**: Budget, latency, quality requirements

```python
from model_checker.analyze_task import analyze_task

requirements = analyze_task(
    task_description="Refactor this Python module to use async/await",
    input_text_size=5000,
    expected_output_size=2000
)
# returns: {
#   "complexity": "medium",
#   "domains": ["coding", "refactoring"],
#   "min_context": 7000,
#   "budget_preference": "flexible",
#   "quality_priority": "high"
# }
```

### 3. Availability Monitor (`scripts/check_availability.py`)

Queries current model health:

- Rate limit consumption (RPM, TPM)
- Recent error rates (5xx, timeouts)
- Average latency (p50, p95)
- Quota remaining (daily/monthly token budgets)
- Planned maintenance

Returns a health score (0-1) per model and suggested throttling/backoff.

### 4. Assignment Engine (`scripts/assign.py`)

The core decision algorithm:

**Scoring function** (weighted sum):
```
score = (capability_fit * 0.4) +
        (cost_efficiency * 0.25) +
        (availability_health * 0.2) +
        (context_suitability * 0.1) +
        (preference_bonus * 0.05)
```

Selects the highest-scoring model that passes all hard constraints. Returns ranked fallback list.

**Fallback strategy**: If primary model fails health check or quota exceeded, automatically cascade to next best option.

### 5. Configuration (`config.yaml`)

```yaml
preferences:
  default_fallback_count: 3
  min_health_score: 0.3
  cost_sensitivity: medium  # low, medium, high

weights:
  capability_fit: 0.4
  cost_efficiency: 0.25
  availability_health: 0.2
  context_suitability: 0.1
  preference_bonus: 0.05

constraints:
  max_latency_ms: 30000
  min_context_window: 4096
  exclude_models: []
```

## Integration Patterns

### Pattern 1: Agent Model Selection

When an agent starts a task, query model-checker first:

```python
class OpenClawAgent:
    def execute(self, task):
        checker = ModelChecker()
        model = checker.assign_model(task)
        self.client = OpenRouterClient(model=model)
        return self.run(task)
```

### Pattern 2: Centralized Router

Build a gateway that intercepts all model calls and applies routing:

```python
class ModelRouter:
    def __init__(self):
        self.checker = ModelChecker()
        self.history = ModelUsageHistory()

    def route(self, task, user=None):
        model = self.checker.assign_model(task, user_context=user)
        self.history.log(task, model)
        return model
```

### Pattern 3: Dynamic Re-routing

For long-running tasks, re-evaluate model periodically:

```python
def batch_process(tasks):
    checker = ModelChecker()
    for task in tasks:
        current_model = get_current_model()
        if not checker.health_check(current_model):
            new_model = checker.assign_model(task)
            switch_model(new_model)
```

## Advanced Features

### Multi-Objective Optimization

Balance competing goals (cost vs. quality vs. speed) via constraint scoring:

```python
recommendation = checker.assign_model(
    task="Generate quarterly financial report",
    objectives={
        "cost": {"max": 10.00, "weight": 0.3},
        "quality": {"min": 0.8, "weight": 0.5},
        "speed": {"max_latency": 5000, "weight": 0.2}
    }
)
```

### Adaptive Learning

Track model performance per task type to refine weights:

```python
# After task completion, log outcome
checker.record_outcome(
    task_type="code_review",
    model_used="claude-3-7-sonnet",
    success=True,
    latency=2500,
    cost=0.45,
    quality_score=0.92
)
# Adjust future scoring based on historical performance
```

### Budget Pools

Allocate daily/weekly budgets across task categories:

```python
checker.set_budget_pool({
    "coding": 50.00,
    "research": 30.00,
    "creative": 20.00
})
# Model assignment respects remaining pool
```

## Testing and Validation

**Validation checklist:**
- [ ] Model registry includes all available models with accurate specs
- [ ] Task analyzer correctly classifies at least 90% of sample tasks
- [ ] Health monitor accurately reflects model state (no stale data)
- [ ] Fallback chains are tested with simulated failures
- [ ] Cost predictions are within 10% of actual spend

**Simulate scenarios:**
- Quota exhaustion: Verify fallback triggers
- Latency spikes: Check that slower models are penalized
- Budget overruns: Confirm cost constraints respected
- New model addition: Ensure dynamic discovery works (if implemented)

## Maintenance

- Update `models.yaml` when new models are added or specs change
- Recalibrate weights monthly based on actual performance data
- Monitor fallback rates; frequent fallbacks indicate misconfiguration
- Review cost reports weekly to validate efficiency gains

## References

- [Model Capability Definitions](references/model-capabilities.md)
- [Task Classification Guide](references/task-classification.md)
- [Cost Optimization Strategies](references/cost-strategies.md)
- [Health Monitoring Setup](references/health-monitoring.md)
