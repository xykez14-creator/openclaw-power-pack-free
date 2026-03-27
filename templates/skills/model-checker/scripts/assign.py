#!/usr/bin/env python3
"""
Model Checker - Intelligent model assignment engine

Analyzes task requirements and available models to select the optimal model
based on capability fit, cost efficiency, availability health, and constraints.
"""

import yaml
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from pathlib import Path
import json


@dataclass
class ModelSpec:
    """Specification for a language model"""
    id: str
    provider: str
    context_window: int
    reasoning: str  # low, medium, high
    creativity: str
    coding: str  # poor, fair, good, excellent
    cost_per_1k_input: float
    cost_per_1k_output: float
    rate_limit: Dict[str, Any]
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    availability_priority: int = 1

    def health_score(self, health_data: Dict) -> float:
        """Calculate current health score (0-1) for this model"""
        base = 1.0

        # Penalize high error rates
        error_rate = health_data.get("error_rate", 0)
        base -= error_rate * 0.5

        # Penalize high latency
        latency_ms = health_data.get("latency_ms", 0)
        if latency_ms > 5000:
            base -= 0.2
        elif latency_ms > 2000:
            base -= 0.1

        # Penalize rate limit proximity
        rpm_usage = health_data.get("rpm_usage", 0)
        if rpm_usage > 0.9:
            base -= 0.3
        elif rpm_usage > 0.7:
            base -= 0.15

        # Check quota remaining
        quota_remaining = health_data.get("quota_remaining", 1.0)
        if quota_remaining < 0.1:
            base -= 0.4
        elif quota_remaining < 0.3:
            base -= 0.2

        return max(0.0, base)

    def estimated_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Estimate cost for a task"""
        input_cost = (input_tokens / 1000) * self.cost_per_1k_input
        output_cost = (output_tokens / 1000) * self.cost_per_1k_output
        return input_cost + output_cost


@dataclass
class TaskRequirements:
    """Requirements extracted from a task"""
    complexity: str  # simple, medium, complex, expert
    domains: List[str]
    min_context: int
    budget_preference: str  # low, medium, flexible, unlimited
    quality_priority: str  # low, medium, high
    expected_input_tokens: int = 0
    expected_output_tokens: int = 0
    max_latency_ms: Optional[int] = None
    objectives: Optional[Dict] = None


class ModelRegistry:
    """Registry of available models with their capabilities"""

    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = Path(__file__).parent.parent / "references" / "models.yaml"
        else:
            config_path = Path(config_path)

        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        self.models: Dict[str, ModelSpec] = {}
        self.config = config.get("config", {})

        for model_id, spec in config.get("models", {}).items():
            self.models[model_id] = ModelSpec(
                id=model_id,
                **spec
            )

    def get_model(self, model_id: str) -> Optional[ModelSpec]:
        return self.models.get(model_id)

    def list_models(self) -> List[ModelSpec]:
        return list(self.models.values())

    def filter_by_constraints(self, requirements: TaskRequirements) -> List[ModelSpec]:
        """Filter models that meet hard constraints"""
        candidates = []

        for model in self.models.values():
            # Context window check
            if model.context_window < requirements.min_context:
                continue

            # Minimum health score
            # (would need health data; skip for now or use default 1.0)

            candidates.append(model)

        return candidates


class TaskAnalyzer:
    """Analyzes task descriptions to extract requirements"""

    # Domain keywords mapping
    DOMAIN_KEYWORDS = {
        "coding": ["refactor", "bug", "function", "class", "python", "javascript", "code", "api", "endpoint", "test", "debug", "implement", "build"],
        "security": ["vulnerability", "security", "audit", "exploit", " Injection", " XSS", "CSRF", "authentication", "authorization", "encrypt", "decrypt"],
        "research": ["research", "analyze", "summarize", "literature", "papers", "study", "investigate"],
        "creative": ["story", "poem", "creative", "write", "draft", "marketing", "ad copy", "blog post"],
        "analysis": ["analyze", "trends", "data", "metrics", "statistics", "report", "dashboard"],
        "translation": ["translate", "translation", "language", "spanish", "french", "german", "chinese"],
        "math": ["equation", "formula", "calculate", "compute", "math", "algebra", "calculus", "statistics"],
    }

    COMPLEXITY_TRIGGERS = {
        "simple": ["what is", "define", "list", "name", "who", "where"],
        "medium": ["explain", "describe", "summarize", "compare", "review"],
        "complex": ["analyze", "evaluate", "design", "implement", "refactor", "debug", "optimize"],
        "expert": ["audit", "prove", "derive", "invent", "create from scratch", "architect"]
    }

    @staticmethod
    def analyze(task_description: str, input_text_size: int = 0, expected_output_size: int = 1000, **kwargs) -> TaskRequirements:
        """Analyze a task and return requirements"""
        desc_lower = task_description.lower()

        # Detect domains
        domains = []
        for domain, keywords in TaskAnalyzer.DOMAIN_KEYWORDS.items():
            if any(keyword in desc_lower for keyword in keywords):
                domains.append(domain)
        if not domains:
            domains = ["general"]

        # Detect complexity
        complexity = "medium"  # default
        for comp, triggers in TaskAnalyzer.COMPLEXITY_TRIGGERS.items():
            if any(trigger in desc_lower for trigger in triggers):
                complexity = comp
                break

        # Estimate context needs
        min_context = input_text_size + expected_output_size + 2000  # buffer

        # Infer budget preference from task type
        budget_preference = "flexible"
        if any(d in domains for d in ["coding", "security"]):
            quality_priority = "high"
            if "internal" in desc_lower or "prototype" in desc_lower:
                budget_preference = "medium"
        elif "creative" in domains or "translation" in domains:
            quality_priority = "medium"
        else:
            quality_priority = "medium"

        # Extract explicit constraints from kwargs
        max_latency = kwargs.get("max_latency_ms")
        objectives = kwargs.get("objectives")

        return TaskRequirements(
            complexity=complexity,
            domains=domains,
            min_context=min_context,
            budget_preference=budget_preference,
            quality_priority=quality_priority,
            expected_input_tokens=input_text_size,
            expected_output_tokens=expected_output_size,
            max_latency_ms=max_latency,
            objectives=objectives
        )


class AssignmentEngine:
    """Core model assignment engine"""

    def __init__(self, registry: ModelRegistry, config: Dict = None):
        self.registry = registry
        self.config = config or registry.config
        self.weights = self.config.get("weights", {
            "capability_fit": 0.4,
            "cost_efficiency": 0.25,
            "availability_health": 0.2,
            "context_suitability": 0.1,
            "preference_bonus": 0.05
        })

    def capability_fit_score(self, model: ModelSpec, requirements: TaskRequirements) -> float:
        """Score how well model capabilities match task requirements (0-1)"""
        score = 0.5  # baseline

        # Domain-specific capability matching
        domain_weights = {
            "coding": {"coding": 0.4, "reasoning": 0.3, "creativity": 0.1},
            "security": {"coding": 0.3, "reasoning": 0.4, "creativity": 0.1},
            "research": {"reasoning": 0.5, "creativity": 0.2},
            "creative": {"creativity": 0.5, "reasoning": 0.2},
            "analysis": {"reasoning": 0.5, "coding": 0.1},
            "translation": {"creativity": 0.3, "reasoning": 0.3},
            "math": {"reasoning": 0.6, "coding": 0.2},
        }

        for domain in requirements.domains:
            if domain in domain_weights:
                weights = domain_weights[domain]
                capability_score = 0
                for cap, weight in weights.items():
                    cap_value = getattr(model, cap, "medium")
                    # Map capability levels to scores
                    capability_map = {"low": 0.3, "medium": 0.6, "high": 0.9, "excellent": 1.0, "poor": 0.2, "fair": 0.4, "good": 0.7}
                    cap_score = capability_map.get(cap_value, 0.5)
                    capability_score += (weight * cap_score)
                score += capability_score * 0.3

        # Complexity matching: high reasoning capability for complex tasks
        if requirements.complexity in ["complex", "expert"]:
            reasoning_score = {"low": 0.2, "medium": 0.5, "high": 0.9}.get(model.reasoning, 0.5)
            score += reasoning_score * 0.2

        # Quality priority bonus
        if requirements.quality_priority == "high":
            if model.coding == "excellent" or model.reasoning == "high":
                score += 0.1

        return min(1.0, score)

    def cost_efficiency_score(self, model: ModelSpec, requirements: TaskRequirements, input_tokens: int, output_tokens: int) -> float:
        """Score cost efficiency relative to budget (0-1)"""
        estimated_cost = model.estimated_cost(input_tokens, output_tokens)

        # Cost sensitivity multiplier (higher = cost matters more)
        sensitivity_map = {"low": 0.1, "medium": 0.3, "high": 0.7, "flexible": 0.7, "unlimited": 0.0}
        sensitivity = sensitivity_map.get(requirements.budget_preference, 0.3)

        if estimated_cost == 0:
            return 1.0

        # Define cost thresholds based on preference
        max_cost_map = {
            "low": 0.5,      # very cheap
            "medium": 2.0,   # moderate
            "flexible": 10.0,  # can afford reasonable costs
            "unlimited": float('inf')
        }
        max_cost = max_cost_map.get(requirements.budget_preference, 2.0)

        if estimated_cost > max_cost:
            return 0.0  # over budget

        # Invert cost: cheaper = higher score
        cost_ratio = estimated_cost / max_cost if max_cost > 0 else 0
        return max(0.0, 1.0 - (cost_ratio * sensitivity))

    def context_suitability_score(self, model: ModelSpec, requirements: TaskRequirements) -> float:
        """Score context window fit"""
        if model.context_window >= requirements.min_context:
            # Bonus for not too much excess (wasted capacity doesn't help)
            excess_ratio = (model.context_window - requirements.min_context) / requirements.min_context
            if excess_ratio > 2.0:
                return 0.9  # still fine but not optimal
            elif excess_ratio > 1.0:
                return 1.0  # good fit
            else:
                return 0.8  # tight but acceptable
        return 0.0

    def calculate_score(
        self,
        model: ModelSpec,
        requirements: TaskRequirements,
        health_data: Dict,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """Calculate total score for a model candidate"""

        # Hard constraints first
        if model.context_window < requirements.min_context:
            return 0.0

        health_score = model.health_score(health_data)
        min_health = self.config.get("min_health_score", 0.3)
        if health_score < min_health:
            return 0.0

        if requirements.max_latency_ms and health_data.get("latency_ms", 0) > requirements.max_latency_ms:
            return 0.0

        # Calculate weighted components
        capability = self.capability_fit_score(model, requirements)
        cost = self.cost_efficiency_score(model, requirements, input_tokens, output_tokens)
        context = self.context_suitability_score(model, requirements)
        health = health_score

        # Preference bonus (static from model config)
        preference_bonus = 0.01 * model.availability_priority

        # Apply weights
        total = (
            capability * self.weights.get("capability_fit", 0.4) +
            cost * self.weights.get("cost_efficiency", 0.25) +
            health * self.weights.get("availability_health", 0.2) +
            context * self.weights.get("context_suitability", 0.1) +
            preference_bonus * self.weights.get("preference_bonus", 0.05)
        )

        return total

    def assign_model(
        self,
        task: str,
        requirements: TaskRequirements = None,
        health_data: Dict = None,
        input_tokens: int = 0,
        output_tokens: int = 1000,
        fallback_count: int = None
    ) -> Dict:
        """
        Select the best model for a task.

        Args:
            task: Task description
            requirements: Pre-analyzed requirements (if None, will analyze)
            health_data: Current health metrics for models (if None, uses defaults)
            input_tokens: Estimated input token count
            output_tokens: Estimated output token count
            fallback_count: Number of fallback models to return

        Returns:
            {
                "model": "selected_model_id",
                "score": 0.87,
                "reason": "Best fit for security analysis with reasonable cost",
                "fallbacks": [{"model": "...", "score": 0.82}, ...]
            }
        """
        if requirements is None:
            requirements = TaskAnalyzer.analyze(task, input_text_size=input_tokens, expected_output_size=output_tokens)

        if health_data is None:
            health_data = {}  # Default: all models at full health

        fallback_count = fallback_count or self.config.get("default_fallback_count", 3)

        # Filter models that meet constraints
        candidates = self.registry.filter_by_constraints(requirements)

        # Score each candidate
        scored = []
        for model in candidates:
            model_health = health_data.get(model.id, {"error_rate": 0, "latency_ms": 0, "rpm_usage": 0, "quota_remaining": 1.0})
            score = self.calculate_score(model, requirements, model_health, input_tokens, output_tokens)
            if score > 0:
                scored.append((model, score))

        # Sort by score descending
        scored.sort(key=lambda x: x[1], reverse=True)

        if not scored:
            return {
                "model": None,
                "score": 0,
                "reason": "No models meet the requirements",
                "fallbacks": []
            }

        primary_model, primary_score = scored[0]
        fallbacks = [
            {"model": model.id, "score": score, "reason": f"Capability fit for {requirements.domains}"}
            for model, score in scored[1:1+fallback_count]
        ]

        reason = f"Selected {primary_model.id}: "
        reason += f"capability_fit={self.capability_fit_score(primary_model, requirements):.2f}, "
        reason += f"estimated_cost=${primary_model.estimated_cost(input_tokens, output_tokens):.2f}, "
        reason += f"context={primary_model.context_window} tokens"

        return {
            "model": primary_model.id,
            "score": primary_score,
            "reason": reason,
            "fallbacks": fallbacks,
            "requirements": requirements.__dict__
        }


# Convenience function
def assign_model(task: str, **kwargs) -> Dict:
    """One-line model assignment"""
    registry = ModelRegistry()
    engine = AssignmentEngine(registry)
    return engine.assign_model(task, **kwargs)


if __name__ == "__main__":
    # Simple CLI for testing
    import sys
    task = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Review this code for security vulnerabilities"
    result = assign_model(task, input_tokens=5000, output_tokens=2000)
    print(json.dumps(result, indent=2))
