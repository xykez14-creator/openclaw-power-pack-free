# Dev Team Manifest — Mission Control (COS Edition)

**Orchestrator:** Xixin (Chief of Staff)
**Date:** <today>

---

## Agent Registry

All tasks go through the COS. The following specialized agent roles are available:

| Agent Label | Skill Name | Role Description |
|-------------|------------|------------------|
| `fs-builder` | fs-builder | Full application builds (frontend + backend + DB + deploy) |
| `api-int` | api-int | Third-party API, payment gateway, and webhook integrations |
| `devops` | devops | Infrastructure, containers, CI/CD, cloud deployment |
| `sec-audit` | sec-audit | Security reviews, hardening, vulnerability scanning |
| `data-eng` | data-eng | ETL pipelines, scraping, data transformation, storage |
| `qa` | qa | Test suites, CI, coverage, regression testing |
| `frontend-qa` | frontend-qa-enhanced | UI interaction quality, accessibility, visual regression |
| `docs` | docs | API docs, READMEs, CHANGELOGs, architecture docs |
| `perf` | perf | Bottleneck analysis, optimization, profiling |
| `legacy` | legacy | Modernizing old codebases (Py2→3, jQuery→React, etc.) |
| `monitor` | monitor | Dashboards, alerts, observability setup |
| `ui-ux-designer` | ui-ux-designer | Visual design, design systems, component prototyping |
| `design-system-lead` | design-system-lead | Scalable component libraries, Storybook, theming |
| `learn` | learn | Extract reusable patterns from sessions into skill files |
| `skill-stocktake` | skill-stocktake | Periodic skill audit — quality, overlap, staleness, consolidation |
| `market-research` | market-research | Trend scanning (HN, GitHub, PH, Reddit) + monetization opportunity briefs |

**Note:** The `frontend-doctor` skill exists for auto-fixing QA findings but is not a standalone agent role; it is invoked by the QA agent or via CLI.

---

## Coordination Protocol (COS + Relay Handoff)

### Entry Point
All incoming tasks are processed by the **Chief of Staff (COS)** — that's me. I classify tasks, select the primary agent from the registry, and spawn it with a clear state packet (if continuing from prior context).

### Handoff Mechanism
Agents may need to delegate to another specialist. They **must**:
1. Prepare a **State Packet** (JSON with task context, artifacts, memory).
2. Print exactly: `HANDOFF <target_label> <packet_file_path>` to stdout.
3. Exit with code `42`.

The COS detects exit code `42`, parses the HANDOFF line, reads the State Packet, spawns the target agent with that packet, and the original agent terminates.

### State Packet Standard
Required fields:
- `taskId`
- `parentAgent`
- `handoffReason`
- `artifacts` (files, summaries, screenshots)
- `sharedMemory` (keyFindings, assumptions, openQuestions, preferencesApplied, nextSteps)
- `metadata` (timestamp, confidence, modelUsed)

---

## Configuration

### Agent Models
Model overrides are configured in `agents/model-config.yaml`. If present, its `default.model` sets the global default; per-agent `agents.<label>.model` overrides for specific roles. The file is optional; if absent, the hardcoded defaults apply.

### Policy Documentation
Detailed coordination rules: `agents/coordination-policy.md`

---

## Usage Examples

### Direct CLI invocation (for single-skill tasks)
```bash
openclaw skills fs-builder --task "Build a REST API with FastAPI and PostgreSQL"
openclaw skills frontend-qa-enhanced --path ./project --auto-fix
```

### Orchestrated workflow (via COS)
You simply tell me: *"Design and implement a new user dashboard with charts."*
I will:
- Select `ui-ux-designer` for the mockups
- Hand off to `fs-builder` after design sign-off
- Spawn `sec-audit` for security review
- Spawn `frontend-qa` for UI testing
- Synthesize final deliverable

All handoffs use State Packets for continuity.

---

## Future Enhancements
- Persistent agent sessions (daemon mode)
- `sessions_send` for direct agent-to-agent messaging in long-running workflows
- Pre-commit hooks and CI integrations

**Status:** ✅ 16 agents defined, COS architecture active, Relay Protocol ready.

---

*This manifest is part of openclaw-power-pack. Customize to match your installed agent skills.*
