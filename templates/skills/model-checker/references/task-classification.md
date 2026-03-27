# Task Classification Guide

Guide for understanding how the Task Analyzer extracts requirements from natural language task descriptions.

## Input to Task Analyzer

```python
requirements = TaskAnalyzer.analyze(
    task_description="Refactor this Python module to use async/await",
    input_text_size=5000,
    expected_output_size=2000,
    max_latency_ms=5000  # optional constraint
)
```

## Output Structure

```json
{
  "complexity": "medium",
  "domains": ["coding", "refactoring"],
  "primary_domain": "coding",
  "min_context": 7000,
  "budget_preference": "flexible",
  "quality_priority": "high",
  "expected_input_tokens": 5000,
  "expected_output_tokens": 2000,
  "max_latency_ms": 5000,
  "objectives": null,
  "domain_scores": {"coding": 3, "refactoring": 1},
  "complexity_scores": {"simple": 0, "medium": 1, "complex": 1, "expert": 0}
}
```

## Domain Detection Keywords

The analyzer matches keywords (case-insensitive, word-part matching) from the task description.

### Coding

**Keywords**: refactor, refactoring, bug, fix, patch, function, class, python, javascript, java, go, rust, typescript, api, endpoint, rest, graphql, test, debug, implement, build, compile, package, dependency, npm, pip, cargo, dockerfile, kubernetes, helm, infrastructure, terraform, ansible, ci/cd, pipeline, git

**Example tasks**:
- "Fix the memory leak in this Go service"
- "Implement a React component with TypeScript"
- "Set up CI/CD pipeline for this Flask app"

### Security

**Keywords**: vulnerability, vulnerabilities, security, audit, audit log, exploit, poc, proof of concept, injection, xss, csrf, sqli, dos, ddos, authentication, authorization, oauth, jwt, encrypt, decrypt, hashing, cipher, ssl, tls, certificate, firewall, waf, penetration test, pentest, reconnaissance, threat model, cve, cwe, owasp, sast, dast, iasa, hardening, secure coding

**Example tasks**:
- "Audit this API for OWASP Top 10 vulnerabilities"
- "Review the authentication flow for security issues"
- "Generate a threat model for the payment system"

### Research

**Keywords**: research, analyze, analysis, summarize, summary, overview, literature, papers, study, investigate, survey, review, compare, contrast, trends, findings, methodology, results, conclusion, hypothesis, experiment, data collection, interview, ethnography, case study

**Example tasks**:
- "Summarize recent papers on transformer architectures"
- "Analyze market trends for electric vehicles in Southeast Asia"
- "Review the state of quantum computing in 2025"

### Creative

**Keywords**: story, narrative, poem, poetry, creative, write, draft, rewrite, edit, revise, marketing, ad copy, advertisement, blog post, article, newsletter, script, screenplay, dialogue, character, plot, theme, brainstorm, ideate, concept, campaign, slogan, tagline, headline

**Example tasks**:
- "Write a short story about a robot learning to paint"
- "Create a marketing email sequence for our SaaS product"
- "Brainstorm taglines for a new energy drink"

### Analysis

**Keywords**: analyze, analysis, metrics, kpi, dashboard, report, visualization, chart, graph, plot, trend, forecast, projection, statistics, statistical, regression, correlation, distribution, segmentation, cohort, funnel, conversion, retention, churn, performance, benchmark, compare, contrast, variance, anomaly

**Example tasks**:
- "Analyze user retention trends for the past 6 months"
- "Create a dashboard showing real-time sales metrics"
- "Report on A/B test results for the new checkout flow"

### Translation

**Keywords**: translate, translation, localize, localization, language, spanish, french, german, chinese, japanese, korean, arabic, russian, portuguese, italian, dutch, swedish, danish, norwegian, finnish, hindi, bengali, urdu, indonesian, malay, thai, vietnamese

**Example tasks**:
- "Translate this technical documentation to Japanese"
- "Localize the UI strings for Spanish (Latin America)"
- "Review the German translation for accuracy"

### Math

**Keywords**: equation, formula, calculate, computation, compute, math, algebra, geometry, trigonometry, calculus, differential, integral, derivative, statistics, probability, distribution, mean, median, mode, variance, standard deviation, hypothesis test, p-value, confidence interval, linear algebra, matrix, vector, eigenvalue, determinant, optimization

**Example tasks**:
- "Solve the differential equation: y'' + 4y = 0"
- "Calculate the portfolio variance given these asset weights"
- "Derive the gradient descent update rule for logistic regression"

## Complexity Detection

Complexity is determined by trigger phrases in the task description.

| Level | Triggers | Typical Tasks |
|-------|----------|---------------|
| simple | what is, define, list, name, who, where, when, how many, count, find, locate, identify | Factual retrieval, simple enumeration |
| medium | explain, describe, summarize, overview, compare, review, walkthrough, guide, tutorial, how to | Explanations, guides, comparisons |
| complex | analyze, evaluate, design, implement, code, refactor, debug, troubleshoot, optimize, improve, enhance, migrate, upgrade, integrate, connect, configure, setup, install, deploy | Implementation, problem-solving, modifications |
| expert | audit, prove, derivation, derive, invent, create from scratch, architect, design system, propose framework, theoretical, research, novel, breakthrough, innovate, pioneer, establish, foundation | Novel creation, proof, architectural design |

## Budget Preference Inference

Budget preference affects cost-efficiency scoring.

- **low**: Budget-conscious. Triggers: "free", "cheap", "budget", "minimize cost"
- **medium**: Balance cost and quality. Triggers: "prototype", "internal tool", "experiment", prototype
- **flexible**: Default. No strong cost signals.
- **unlimited**: Cost no object. Triggers: "production", "customer-facing", "mission-critical", "revenue-generating"

## Quality Priority Detection

- **high**: Triggers: "critical", "production", "live", "customer-facing", "monetary", "revenue", "security", "compliance", "regulation", "legal", "contract", "sla", "high-stakes"
- **medium**: Default when no strong signals
- **low**: Triggers: "prototype", "sketch", "draft", "tentative", "exploratory", "testing", "experimental", "proof-of-concept", "preliminary"

## Context Window Estimation

Minimum context = input_text_size + expected_output_size + buffer

| Domain | Buffer |
|--------|--------|
| coding | +3000 tokens |
| security | +4000 tokens |
| research | +5000 tokens |
| creative | +2000 tokens |
| analysis | +3000 tokens |
| translation | +2000 tokens |
| math | +3000 tokens |
| general | +2000 tokens |

Buffer accommodates prompt engineering, examples, and reasoning overhead.

## Edge Cases

### Ambiguous Tasks

If task says "Build me something cool for data analysis":
- Domains: analysis, creative (default to analysis)
- Complexity: medium (build implies implementation)
- Budget: flexible (not restricted)
- Quality: medium (not explicitly high-stakes)

### Multiple Domains

Task: "Review my code and check for security vulnerabilities"
- Domains: coding, security
- Primary: security (higher priority for security work)
- Both domains' capability requirements factor into scoring

### No Keywords Found

Defaults to:
- complexity: medium
- domains: ["general"]
- budget_preference: flexible
- quality_priority: medium

## Performance Targets

- Classification accuracy: >90% on labeled test set
- Domain detection: Precise enough to affect scoring (>0.3 diff)
- Multi-domain tasks: No more than 3 domains (ignore tertiary)

## Improving Classification

To improve accuracy:

1. **Add domain-specific synonyms**: Expand keyword lists per domain
2. **Context-aware scoring**: Consider previous tasks in a session
3. **User feedback loop**: Log when assignment was poor and retrain
4. **Manual override**: Allow users to set domain constraints explicitly
