# Health Monitoring Setup

Guide for setting up real-time health and availability monitoring for models.

## Health Metrics to Track

### 1. Error Rate (5xx responses)

**Definition**: Percentage of API calls that result in server errors (HTTP 5xx) or gateway timeouts.

**Collection**:
```python
# In your API wrapper
error_count = 0
total_requests = 0

def call_model(prompt, model):
    try:
        response = openrouter.chat.completions.create(...)
        # Log success
        log_metric(model, "success", 1)
        return response
    except openrouter.APIError as e:
        if e.status_code >= 500:
            log_metric(model, "error_5xx", 1)
            error_count += 1
        raise
    finally:
        total_requests += 1

def get_error_rate(model, window_minutes=5):
    errors = query_metrics(model, "error_5xx", window_minutes)
    total = query_metrics(model, "total_requests", window_minutes)
    return errors / total if total > 0 else 0
```

**Thresholds**:
- >10%: Model considered **unavailable**
- 5-10%: **degraded**
- 2-5%: **throttled** (monitor closely)
- <2%: **healthy**

### 2. Latency (p50, p95, p99)

**Definition**: API response time in milliseconds.

**Collection**:
```python
import time

def timed_call(model, func):
    start = time.time()
    result = func()
    latency = (time.time() - start) * 1000
    log_metric(model, "latency", latency)
    return result

def get_p95_latency(model, window_minutes=5):
    latencies = query_metric_values(model, "latency", window_minutes)
    return sorted(latencies)[int(0.95 * len(latencies))]
```

**Thresholds**:
- >10s: **unavailable** (timeout threshold)
- 5-10s: **degraded** (unacceptable for interactive)
- 2-5s: **throttled** (slow but usable)
- <2s: **healthy**

### 3. Rate Limit Usage (RPM, TPM)

**Definition**: Percentage of allocated rate limits consumed in the current minute/hour.

**Collection**: Extract from OpenRouter response headers:
```
X-RateLimit-Remaining: 950
X-RateLimit-Limit: 1000
X-RateLimit-Reset: 60
```

**Implementation**:
```python
def check_rate_limits(response, model):
    remaining = int(response.headers.get('X-RateLimit-Remaining', 1000))
    limit = int(response.headers.get('X-RateLimit-Limit', 1000))
    usage = 1 - (remaining / limit)
    log_gauge(model, "rpm_usage", usage)
    return usage
```

**Thresholds**:
- >90%: **throttled** (pause new requests, backoff)
- 70-90%: **degraded** (monitor, reduce concurrency)
- <70%: **healthy**

### 4. Quota Remaining (Daily/Monthly)

**Definition**: Remaining tokens or requests in your billing period quota.

**Collection**: Query OpenRouter usage API daily or maintain running counter.

```python
def get_quota_status(model, period="daily"):
    # Track usage in database
    used_today = get_usage_today(model)
    daily_quota = get_quota_for_model(model)  # from config
    remaining = max(0, daily_quota - used_today)
    return remaining / daily_quota
```

**Thresholds**:
- <10%: **critical** (stop using unless emergency)
- 10-30%: **warning** (restrict to critical tasks)
- >30%: **healthy**

### 5. Planned Maintenance

**Definition**: Known downtime scheduled by provider.

**Sources**:
- OpenRouter status page RSS feed
- Provider status pages (Anthropic, OpenAI)
- Webhook alerts from OpenRouter (if available)

**Implementation**:
```python
def check_maintenance_status():
    # Pull from status API
    incidents = fetch_openrouter_status()
    if any(incident["status"] == "investigating" for incident in incidents):
        mark_models_affected(incident["affected_models"], "maintenance")
```

## Health Score Calculation

Combine metrics into overall health score (0-1):

```python
def calculate_health_score(metrics: dict) -> float:
    score = 1.0

    # Error rate penalty
    error_rate = metrics["error_rate"]
    score -= error_rate * 0.5

    # Latency penalty
    p95 = metrics["latency_p95_ms"]
    if p95 > 10000:
        score -= 0.3
    elif p95 > 5000:
        score -= 0.2
    elif p95 > 2000:
        score -= 0.1

    # Rate limit penalty
    rpm_usage = metrics["rpm_usage"]
    if rpm_usage > 0.9:
        score -= 0.3
    elif rpm_usage > 0.7:
        score -= 0.15

    # Quota penalty
    quota_remaining = metrics["quota_remaining"]
    if quota_remaining < 0.1:
        score -= 0.4
    elif quota_remaining < 0.3:
        score -= 0.2

    # Maintenance flag overrides to 0
    if metrics.get("under_maintenance"):
        return 0.0

    return max(0.0, score)
```

## Caching Health Data

Health checks are expensive (real API calls to test liveness). Cache aggressively:

```python
class HealthCache:
    def __init__(self, ttl_seconds=30):
        self.ttl = ttl_seconds
        self.cache = {}
        self.timestamps = {}

    def get(self, model_id):
        if model_id in self.cache:
            if time.time() - self.timestamps[model_id] < self.ttl:
                return self.cache[model_id]
        return None

    def set(self, model_id, health):
        self.cache[model_id] = health
        self.timestamps[model_id] = time.time()
```

## Alerting

Set up alerts for:

- **High error rate**: >5% on any model for >2 minutes
- **Quota exhaustion**: <10% remaining on any quota
- **Rate limit throttling**: RPM usage >85% for >5 minutes
- **Latency spikes**: p95 >5s for >3 minutes

Alert channels:
- Email (ProtonMail skill)
- OpenClaw session notification
- Webhook to Slack/Discord (if available)

## Dashboard

Simple JSON endpoint for Grafana/Prometheus:

```python
@app.route("/metrics/models")
def model_metrics():
    metrics = {}
    for model in registry.models:
        health = monitor.check_model(model.id)
        metrics[model.id] = health.to_dict()
    return jsonify(metrics)
```

Grafana can scrape `/metrics/models` every 30s and display:
- Health score gauge per model
- Error rate sparkline
- Latency trend
- Quota remaining

## Refreshing Health

Two modes:

1. **On-demand**: Check when `model-checker` runs. Cache persists between runs.
2. **Scheduled**: Background job every 30s to update all model health.

Recommend: on-demand with moderate TTL (30s). Frequent checks waste API calls and may trigger rate limits.

## Health-Dependent Behavior

The assignment engine uses health score to:

- Exclude models with score < `min_health_score` (default 0.3)
- Penalize scores linearly based on health deficit
- Mark fallback models as "unavailable" if primary fails mid-task

## Production Considerations

- **Distributed cache**: If multiple processes check health, use Redis to share cache
- **Circuit breaker**: If model health score hits 0 for N consecutive checks, stop checking for cooldown period (5 minutes)
- **Metric history**: Store health time series for 7 days for post-mortem analysis
- **False positives**: Smooth error rates with exponential moving average to avoid flapping

## Testing Health Monitoring

Inject failures to test alerts:

```python
# Simulate high error rate
monitor._simulate_check = lambda model_id: ModelHealth(
    model_id=model_id,
    error_rate=0.15,
    latency_ms=8000,
    rpm_usage=0.95,
    quota_remaining=0.05,
    status="degraded"
)
# Verify assignment avoids this model
```

## References

- [OpenRouter Rate Limit Docs](https://openrouter.ai/docs/rate-limits)
- [Prometheus Metrics Best Practices](https://prometheus.io/docs/practices/naming/)
- [Circuit Breaker Pattern](https://martinfowler.com/bliki/CircuitBreaker.html)
