#!/usr/bin/env python3
"""
Availability Monitor for Model Checker

Monitors health and availability of models in real-time.
Checks rate limits, error rates, latency, and quotas.
"""

import time
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import os


@dataclass
class ModelHealth:
    """Health metrics for a single model"""
    model_id: str
    last_check: float
    error_rate: float = 0.0  # 5xx errors in last 5 min
    latency_ms: float = 0.0  # p95 latency
    rpm_usage: float = 0.0  # requests per minute usage (0-1)
    tpm_usage: float = 0.0  # tokens per minute usage (0-1)
    quota_remaining: float = 1.0  # remaining daily/monthly quota (0-1)
    status: str = "healthy"  # healthy, degraded, throttled, unavailable
    message: str = ""

    def to_dict(self) -> Dict:
        return asdict(self)


class AvailabilityMonitor:
    """Monitors model health and availability"""

    def __init__(self, cache_ttl: int = 30):
        """
        Args:
            cache_ttl: How many seconds to cache health data (default 30s)
        """
        self.cache_ttl = cache_ttl
        self._cache: Dict[str, ModelHealth] = {}
        self._cache_timestamp: Dict[str, float] = {}

    def check_model(self, model_id: str, force_refresh: bool = False) -> ModelHealth:
        """
        Check health of a specific model.

        Args:
            model_id: Model identifier
            force_refresh: bypass cache

        Returns:
            ModelHealth object
        """
        now = time.time()

        # Return cached if still fresh
        if not force_refresh and model_id in self._cache:
            if now - self._cache_timestamp.get(model_id, 0) < self.cache_ttl:
                return self._cache[model_id]

        # In production, this would query:
        # - OpenRouter API for rate limit status
        # - Metrics endpoint for error rates/latency
        # - Database for quota usage
        # For now, use a simple heuristic based on time of day
        health = self._simulate_check(model_id)
        self._cache[model_id] = health
        self._cache_timestamp[model_id] = now
        return health

    def _simulate_check(self, model_id: str) -> ModelHealth:
        """Simulate health check - replace with real API queries"""
        # This is a stub; in real implementation, query:
        # - OpenRouter's /api/v1/models/{id}/health or similar
        # - Prometheus/Grafana metrics
        # - Application logs with error rates
        # - Rate limit headers from recent requests

        # Simple simulation: some models have higher baseline errors
        error_rates = {
            "openrouter/anthropic/claude-3-7-sonnet": 0.01,
            "openrouter/openai/gpt-4-turbo": 0.02,
            "openrouter/mistral/medium": 0.03,
        }

        latency_ms = {
            "openrouter/anthropic/claude-3-7-sonnet": 1200,
            "openrouter/openai/gpt-4-turbo": 800,
            "openrouter/mistral/medium": 600,
        }

        model_baseline = error_rates.get(model_id, 0.02)
        current_error = min(1.0, model_baseline + (0.05 if self._is_peak_hour() else 0))

        health = ModelHealth(
            model_id=model_id,
            last_check=time.time(),
            error_rate=current_error,
            latency_ms=latency_ms.get(model_id, 1000),
            rpm_usage=0.3 if self._is_peak_hour() else 0.1,
            tpm_usage=0.2,
            quota_remaining=0.85,  # assume 85% remaining
            status=self._determine_status(current_error),
            message=self._generate_message(current_error)
        )
        return health

    def _is_peak_hour(self) -> bool:
        """Check if current time is peak usage (9am-6pm PST)"""
        # Simplified: use local system time
        hour = datetime.now().hour
        # PST is UTC-8 or UTC-7 during DST
        pst_hour = (hour - 8) % 24
        return 9 <= pst_hour < 18

    def _determine_status(self, error_rate: float) -> str:
        if error_rate > 0.1:
            return "unavailable"
        elif error_rate > 0.05:
            return "degraded"
        elif error_rate > 0.02:
            return "throttled"
        else:
            return "healthy"

    def _generate_message(self, error_rate: float) -> str:
        if error_rate > 0.1:
            return "High error rate, model likely unavailable"
        elif error_rate > 0.05:
            return "Elevated error rate, performance degraded"
        elif error_rate > 0.02:
            return "Mild throttling, expect higher latency"
        return "Operating normally"

    def get_all_health(self, model_ids: List[str]) -> Dict[str, ModelHealth]:
        """Batch check health for multiple models"""
        results = {}
        for model_id in model_ids:
            results[model_id] = self.check_model(model_id)
        return results

    def clear_cache(self):
        """Force refresh on next check"""
        self._cache.clear()
        self._cache_timestamp.clear()


def simulate_quota_exhaustion(model_id: str, daily_quota_tokens: int, used_tokens: int) -> Dict[str, Any]:
    """
    Helper to simulate quota usage tracking.

    In production, this would pull from usage DB or API.
    """
    remaining = max(0, daily_quota_tokens - used_tokens)
    remaining_ratio = remaining / daily_quota_tokens if daily_quota_tokens > 0 else 1.0

    return {
        "model_id": model_id,
        "daily_quota_tokens": daily_quota_tokens,
        "used_tokens": used_tokens,
        "remaining_tokens": remaining,
        "remaining_ratio": remaining_ratio
    }


if __name__ == "__main__":
    # Quick test
    monitor = AvailabilityMonitor()
    test_models = [
        "openrouter/anthropic/claude-3-7-sonnet",
        "openrouter/openai/gpt-4-turbo",
        "openrouter/mistral/medium"
    ]
    for model in test_models:
        health = monitor.check_model(model)
        print(f"{model}: {health.status} (errors={health.error_rate:.2%}, latency={health.latency_ms}ms)")
