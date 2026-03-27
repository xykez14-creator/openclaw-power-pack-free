# Cost Optimization Strategies

Strategies for minimizing model costs while maintaining quality.

## 1. Budget Pooling and Allocation

Allocate budgets across task categories to prevent overspending in any one area:

```python
checker.set_budget_pool({
    "coding": 50.00,      # daily budget for coding tasks
    "research": 30.00,   # daily budget for research
    "creative": 20.00,   # daily budget for creative
    "other": 10.00
})
```

The assignment engine will:
- Check remaining pool before assigning a model
- Prefer cheaper models when approaching budget limits
- Signal when a category is exhausted (fallback to low-cost models or fail)

## 2. Adaptive Fallback Chains

Instead of static fallbacks, adjust based on remaining budget:

```yaml
fallback_strategy: adaptive
fallback_rules:
  - if remaining_budget < 50%: use cost-optimized path (mistral, llama)
  - if remaining_budget < 25%: use minimum-cost model only
  - if task.criticality == "high": ignore budget, use best model
```

## 3. Batching and Model Switching

For multi-step workflows, use different models per step:

```python
# Outline with cheap model
outline = gpt4o_mini.generate(prompt="Create outline for report")

# Research with mid-tier model
research = claude35_somnet.analyze(prompt="Research topic X", context=outline)

# Final draft with high-quality model
draft = claude37_sonnet.write(prompt="Write full report", context=research)
```

Per-step assignment reduces cost by 40-70% vs using high-end model for entire workflow.

## 4. Context Pruning

Remove unnecessary context before sending to expensive models:

```python
context = retrieve_relevant_documents(query, top_k=3)  # instead of top_k=10
compressed_context = compress_with_cheap_model(context)
expensive_model_response = high_end_model.generate(compressed_context)
```

## 5. Output Token Control

Explicitly limit output tokens to avoid over-generation:

```python
assignment = checker.assign_model(
    task="Summarize in 3 bullet points",
    estimated_output_tokens=150  # instead of default 1000
)
# Model selected will account for lower cost output
```

## 6. Cost-Aware Caching

Cache expensive model outputs for identical tasks:

```python
cache_key = hash(task + input_hash)
if cache.has(cache_key):
    return cache.get(cache_key)
result = expensive_model.generate(task)
cache.set(cache_key, result, ttl=86400)
```

Only cache high-value outputs (quality score > 0.85) to avoid stale results.

## 7. Tiered Model Strategy

Define model tiers by cost and use cases:

| Tier | Budget per 1k tokens | Models | Use Cases |
|------|---------------------|--------|-----------|
| Economy | <$0.001 | gpt-4o-mini, llama-3.3, mistral-small | Brainstorming, rough drafts, data formatting |
| Standard | $0.001 - $0.005 | claude-3-5-sonnet, gpt-4o, deepseek-r1 | Most business tasks, reports, analysis |
| Premium | $0.005 - $0.02 | claude-3-7-sonnet, o1 | Critical code review, security audit, complex research |
| Unlimited | >$0.02 | o1-pro (if available) | Mission-critical, no substitutes |

The assignment engine uses `budget_preference` to choose appropriate tier.

## 8. Time-of-Day Optimization

Some providers offer lower rates during off-peak hours or have better availability:

```python
if is_off_peak():
    bias = 1.2  # boost non-peak models
else:
    bias = 1.0
```

**Note**: OpenRouter doesn't currently have time-based pricing, but this may change.

## 9. Scheduled Budget Refills

Monitor usage and alert when approaching limits:

```python
daily_spend = get_spend_today()
if daily_spend > daily_budget * 0.8:
    send_alert("80% of daily budget used")
    # Switch to cheaper models for remainder of day
    checker.config["force_tier"] = "economy"
```

## 10. Model Retirement and Addition

When a new, cheaper model with comparable quality becomes available:

1. Add to models.yaml with `availability_priority: 1`
2. Decrease priority of older, more expensive models
3. Monitor for 1 week to validate performance
4. Update weights to give capability_fit higher weighting (favor new model)

## Cost Tracking

Always log actual spend for validation:

```python
# After task completion
log_usage(
    task_id=task.id,
    model=assigned_model,
    input_tokens=prompt_tokens,
    output_tokens=completion_tokens,
    cost_usd=calculated_cost
)
```

Weekly: Compare predicted vs actual costs. Adjust estimation if error >15%.

## Sample Config for Cost-Conscious Deployment

```yaml
config:
  cost_sensitivity: high
  weights:
    capability_fit: 0.3      # accept slightly worse capability for cost
    cost_efficiency: 0.4    # heavily weight cost
    availability_health: 0.2
    context_suitability: 0.05
    preference_bonus: 0.05
  constraints:
    max_cost_per_task_usd: 5.0
    max_daily_budget_usd: 100.0
  fallback:
    strategy: cost_escalation  # if primary fails, go cheaper not more expensive
```
