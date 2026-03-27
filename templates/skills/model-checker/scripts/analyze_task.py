#!/usr/bin/env python3
"""
Task Analyzer for Model Checker

Analyzes natural language task descriptions to extract
requirements suitable for model selection.
"""

from typing import Dict, List, Any
import re


class TaskAnalyzer:
    """Analyzes task descriptions to extract requirements"""

    # Domain keywords mapping
    DOMAIN_KEYWORDS = {
        "coding": [
            "refactor", "refactoring", "bug", "fix", "patch", "function", "class", "python",
            "javascript", "java", "go", "rust", " typescript", "api", "endpoint", "rest",
            "graphql", "test", "debug", "implement", "build", "compile", "package",
            "dependency", "npm", "pip", "cargo", "dockerfile", "kubernetes", "helm",
            "infrastructure", "terraform", "ansible", "ci/cd", "pipeline", "git"
        ],
        "security": [
            "vulnerability", "vulnerabilities", "security", "audit", "audit log", "exploit",
            " poc", "proof of concept", " injection", "xss", "csrf", "sqli", "dos", "ddos",
            "authentication", "authorization", "oauth", "jwt", "encrypt", "decrypt",
            "hashing", "cipher", "ssl", "tls", "certificate", "firewall", "waf",
            "penetration test", "pentest", "reconnaissance", "threat model", "cve",
            "cwe", "owasp", "sast", "dast", "iasa", "hardening", "secure coding"
        ],
        "research": [
            "research", "analyze", "analysis", "summarize", "summary", "literature",
            "papers", "study", "investigate", "survey", "review", "compare", "contrast",
            "trends", "findings", "methodology", "results", "conclusion", "hypothesis",
            "experiment", "data collection", "interview", "ethnography", "case study"
        ],
        "creative": [
            "story", "narrative", "poem", "poetry", "creative", "write", "draft", "rewrite",
            "edit", "revise", "marketing", "ad copy", "advertisement", "blog post", "article",
            "newsletter", "script", "screenplay", "dialogue", "character", "plot", "theme",
            "brainstorm", "ideate", "concept", "campaign", "slogan", "tagline", "headline"
        ],
        "analysis": [
            "analyze", "analysis", "metrics", "kpi", "dashboard", "report", "dashboard",
            "visualization", "chart", "graph", "plot", "trend", "forecast", "projection",
            "statistics", "statistical", "regression", "correlation", "distribution",
            "segmentation", "cohort", "funnel", "conversion", "retention", "churn",
            "performance", "benchmark", "compare", "contrast", " variance", " anomaly"
        ],
        "translation": [
            "translate", "translation", "localize", "localization", "language", "spanish",
            "french", "german", "chinese", "japanese", "korean", "arabic", "russian",
            "portuguese", "italian", "dutch", "swedish", "danish", "norwegian", "finnish",
            "hindi", "bengali", "urdu", "indonesian", "malay", "thai", "vietnamese"
        ],
        "math": [
            "equation", "formula", "calculate", "computation", "compute", "math", "algebra",
            "geometry", "trigonometry", "calculus", "differential", "integral", "derivative",
            "statistics", "probability", "distribution", "mean", "median", "mode", "variance",
            "standard deviation", "hypothesis test", "p-value", "confidence interval",
            "linear algebra", "matrix", "vector", "eigenvalue", "determinant", "optimization"
        ]
    }

    COMPLEXITY_TRIGGERS = {
        "simple": [
            "what is", "define", "definition", "list", "name", "who", "where", "when",
            "how many", "count", "find", "locate", "identify", "tell me", "give me"
        ],
        "medium": [
            "explain", "describe", "summarize", "summary", "overview", "compare",
            "contrast", "review", "walkthrough", "guide", "tutorial", "how to",
            "steps to", "process for", "instructions", "directions"
        ],
        "complex": [
            "analyze", "evaluate", "design", "implement", "code", "refactor", "debug",
            "troubleshoot", "optimize", "improve", "enhance", "migrate", "upgrade",
            "integrate", "connect", "configure", "setup", "install", "deploy"
        ],
        "expert": [
            "audit", "prove", "derivation", "derive", "invent", "create from scratch",
            "architect", "design system", "propose framework", "theoretical", "research",
            "novel", "breakthrough", "innovate", "pioneer", "establish", "foundation"
        ]
    }

    QUALITY_INDICATORS = {
        "high": [
            "critical", "production", "live", "customer-facing", "monetary", "revenue",
            "security", "compliance", "regulation", "legal", "contract", "sla", "high-stakes",
            "mission-critical", "zero-downtime", "precise", "accurate", "thorough"
        ],
        "low": [
            "prototype", "sketch", "draft", "tentative", "exploratory", "testing",
            "experimental", "proof-of-concept", "preliminary", "rough", "approximate"
        ]
    }

    @staticmethod
    def analyze(
        task_description: str,
        input_text_size: int = 0,
        expected_output_size: int = 1000,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Analyze a task description and extract requirements.

        Args:
            task_description: Natural language description of the task
            input_text_size: Character or token count of input material
            expected_output_size: Expected output size in characters/tokens
            **kwargs: Additional hints (max_latency, budget, etc.)

        Returns:
            Dictionary with requirements:
            {
                "complexity": "medium",
                "domains": ["coding", "security"],
                "min_context": 7500,
                "budget_preference": "flexible",
                "quality_priority": "high",
                "expected_input_tokens": 5000,
                "expected_output_tokens": 2000,
                "max_latency_ms": 5000,
                "objectives": {...}
            }
        """
        desc_lower = task_description.lower()

        # Detect domains
        domains = []
        domain_scores = {}
        for domain, keywords in TaskAnalyzer.DOMAIN_KEYWORDS.items():
            matches = sum(1 for kw in keywords if kw in desc_lower)
            if matches > 0:
                domain_scores[domain] = matches
                domains.append(domain)

        if not domains:
            domains = ["general"]

        # Primary domain = highest score
        primary_domain = max(domain_scores.items(), key=lambda x: x[1])[0] if domain_scores else "general"

        # Detect complexity
        complexity_scores = {level: 0 for level in TaskAnalyzer.COMPLEXITY_TRIGGERS}
        for level, triggers in TaskAnalyzer.COMPLEXITY_TRIGGERS.items():
            for trigger in triggers:
                if trigger in desc_lower:
                    complexity_scores[level] += 1

        complexity = max(complexity_scores.items(), key=lambda x: x[1])[0] if any(complexity_scores.values()) else "medium"

        # Estimate context needs (with domain-specific buffers)
        base_buffer = {
            "coding": 3000,
            "security": 4000,
            "research": 5000,
            "creative": 2000,
            "analysis": 3000,
            "translation": 2000,
            "math": 3000,
            "general": 2000
        }.get(primary_domain, 2000)

        min_context = input_text_size + expected_output_size + base_buffer

        # Infer budget preference
        budget_preference = "flexible"
        if "free" in desc_lower or "cheap" in desc_lower or "budget" in desc_lower:
            budget_preference = "low"
        elif any(domain in ["coding", "security"] for domain in domains):
            if "internal" in desc_lower or "prototype" in desc_lower or "experiment" in desc_lower:
                budget_preference = "medium"
        elif "customer-facing" in desc_lower or "production" in desc_lower:
            budget_preference = "unlimited"

        # Detect quality priority
        quality_priority = "medium"
        for level, indicators in TaskAnalyzer.QUALITY_INDICATORS.items():
            if any(ind in desc_lower for ind in indicators):
                quality_priority = level
                break

        # Extract constraints from kwargs
        max_latency = kwargs.get("max_latency_ms")
        objectives = kwargs.get("objectives")

        return {
            "complexity": complexity,
            "domains": domains,
            "primary_domain": primary_domain,
            "min_context": min_context,
            "budget_preference": budget_preference,
            "quality_priority": quality_priority,
            "expected_input_tokens": input_text_size,
            "expected_output_tokens": expected_output_size,
            "max_latency_ms": max_latency,
            "objectives": objectives,
            "domain_scores": domain_scores,
            "complexity_scores": complexity_scores
        }


# Quick test
if __name__ == "__main__":
    test_tasks = [
        "Refactor this Python module to use async/await",
        "Review this PR for security vulnerabilities",
        "Write a marketing blog post about AI agents",
        "Translate this user manual from English to Spanish",
        "Calculate the derivative of f(x) = x^3 + 2x^2 - 5x + 1"
    ]

    for task in test_tasks:
        result = TaskAnalyzer.analyze(task, input_text_size=5000)
        print(f"\nTask: {task}")
        print(f"  Complexity: {result['complexity']}")
        print(f"  Domains: {result['domains']}")
        print(f"  Min context: {result['min_context']} tokens")
        print(f"  Budget: {result['budget_preference']}")
        print(f"  Quality: {result['quality_priority']}")
