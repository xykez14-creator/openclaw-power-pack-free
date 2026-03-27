# Model Capability Definitions

This document defines the capability dimensions used by the Model Checker
to match tasks to models.

## Capability Dimensions

### Reasoning (`reasoning`)

The model's ability to perform logical deduction, multi-step analysis, and
critical thinking.

- **low**: Simple pattern matching, limited chain-of-thought. Best for brainstorming, idea generation, content rewriting.
- **medium**: Competent analysis, can handle moderate logical steps. Good for summarization, basic comparisons, straightforward problem-solving.
- **high**: Strong logical reasoning, can handle complex multi-step problems. Excels at code review, security analysis, system design, intricate problem decomposition.
- **expert**: Advanced reasoning with deep verification, can handle proofs, rigorous analysis, complex mathematics. (e.g., o1, o3-mini)

### Creativity (`creativity`)

The model's ability to generate novel, diverse, and engaging content.

- **low**: Formulaic, repetitive outputs. May struggle with varied phrasing.
- **medium**: Competent creative writing, can produce engaging content within familiar patterns.
- **high**: Strong divergent thinking, excellent for marketing copy, storytelling, content ideation, varied styles.

### Coding (`coding`)

Code generation, debugging, refactoring, and software engineering capabilities.

- **poor**: Basic syntax, frequent errors, struggles with even simple scripts.
- **fair**: Can generate working code for simple tasks, needs significant review for anything complex.
- **good**: Reliable code generation, understands common patterns, decent debugging. Suitable for prototypes and routine tasks.
- **excellent**: Production-ready code, understands architecture, can handle complex systems, strong debugging skills. Suitable for critical codebases.

## Special Strengths

Models may have domain-specific strengths beyond the three core dimensions:

| Strength Tag | Description | Model Examples |
|--------------|-------------|----------------|
| `security_analysis` | Expert vulnerability detection, secure coding patterns, threat modeling | claude-3-7-sonnet |
| `code_review` | Deep code analysis with best practices, performance, readability | claude-3-7-sonnet, gpt-4-turbo |
| `complex_reasoning` | Handles intricate multi-faceted problems | o1, deepseek-r1, claude-3-7-sonnet |
| `vision` | Image understanding, visual reasoning | gpt-4o, claude-3-5-sonnet |
| `audio_in_out` | Speech transcription and synthesis | gpt-4o |
| `math` | Mathematical proofs, symbolic computation | o1, deepseek-r1 |
| `translation` | High-quality multilingual translation | gpt-4-turbo, claude-3-5-sonnet |
| `fast_response` | Low latency, suitable for interactive use | gpt-4o-mini, claude-3-5-sonnet |
| `low_cost` | Extremely cost-effective for volume | mistral/medium, llama-3.3-70-b-instruct, gpt-4o-mini |

## Mapping Task Requirements to Capabilities

When the Task Analyzer extracts domains, it maps to required capability levels:

| Domain | Primary Capability | Secondary Capability | Reasoning Needed |
|--------|-------------------|----------------------|------------------|
| coding | coding: high/excellent | reasoning: medium | medium to high |
| security | coding: good+, reasoning: high | creativity: low | high |
| research | reasoning: high+ | creativity: medium | high |
| creative | creativity: high | reasoning: low | low to medium |
| analysis | reasoning: high | coding: good | high |
| translation | creativity: medium | reasoning: low | low |
| math | reasoning: expert | coding: good | expert |

## Capability Mappings

The Assignment Engine converts capability strings to numeric scores:

```python
capability_map = {
    "poor": 0.2,
    "fair": 0.4,
    "good": 0.7,
    "excellent": 1.0,
    "low": 0.3,
    "medium": 0.6,
    "high": 0.9,
    "expert": 1.0
}
```

## Adding New Models

When adding a new model to `models.yaml`:

1. Research benchmarks (LMSYS Chatbot Arena, MT-Bench, HumanEval, GSM8K)
2. Estimate costs from provider pricing (watch for per-token vs per-request)
3. Set context window to the model's maximum
4. Assign capability levels based on:
   - **Reasoning**: GSM8K score, MATH score, complex reasoning benchmarks
   - **Creativity**: Creative writing evaluations, varied output sampling
   - **Coding**: HumanEval, MBPP, SWE-bench scores
5. List known strengths/weaknesses (from reviews, user feedback)
6. Set `availability_priority` (1=primary, 2=secondary, 3=fallback)

## References

- [OpenRouter Model Cards](https://openrouter.ai/models)
- [LMSYS Leaderboard](https://chat.lmsys.org)
- [MT-Bench Evaluation](https://arxiv.org/abs/2306.05685)
- [HumanEval Benchmark](https://github.com/openai/human-eval)
