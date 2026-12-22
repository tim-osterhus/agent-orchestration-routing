# Agent Orchestration Routing

An opt-in model router for Codex and Claude Code that draws on OpenAI, Anthropic, Google, and other providers. Each mode defines which models and reasoning efforts the owning thread can use, with guidance on where they fit. The thread decides how to delegate and stays responsible for the result.

**The router requests full access by default in trusted workspaces** to reduce approval churn and let workers use the tools they need. [Permissions](docs/configuration.md#approvals-are-a-separate-choice) remain configurable and subject to the host. Tool access never expands the assignment.

[Install](docs/configuration.md) · [Upgrade to v0.2.0](docs/configuration.md#v020-migration) · [Personal preferences](docs/configuration.md#one-checkout-personal-preferences)

Small, well-defined tasks can stay with the controller, with independent review still required. For delegated work in Balanced, the Builder starts with Sol High, followed by Opus Medium and Neon High. A personal preference can change that order without changing the shared skill. Try:

> Use `$agent-orch-router` in Balanced + Thorough to fix the export flow and verify that saved files reopen correctly.

## Which mode?

| Mode | Use it for |
| --- | --- |
| [Efficient](skills/agent-orch-router/modes/efficient.md) | Bounded work with clear, inexpensive checks. |
| [Balanced](skills/agent-orch-router/modes/balanced.md) | Everyday delegation. Low, Default, and High adjust selection bias, not the pool or effort settings. |
| [Performance](skills/agent-orch-router/modes/performance.md) | Hard implementation, debugging, or integration that warrants deeper reasoning and verification. |
| [Fleet](skills/agent-orch-router/modes/fleet.md) | Coordinate parallel work with explicit ownership, integration and independent checks. |
| [Swarm: Gemini Gauntlet / Thorough](skills/agent-orch-router/modes/swarm.md) | Run adaptive Neon implementation/review pairs in Antigravity. Thorough adds independent Codex and Claude review. |
| [UI-Pro](skills/agent-orch-router/modes/ui-pro.md) | Improve an interface through independent critique, focused fixes, and live checks of the same build. |
| [Council](skills/agent-orch-router/modes/council.md) / [Fast](skills/agent-orch-router/modes/council-fast.md) / [Max](skills/agent-orch-router/modes/council-max.md) | Critique, revise and ratify a decision. Fast uses lighter profiles across the same three providers; Max adds members. |
| [Frontier Research](skills/agent-orch-router/modes/frontier-research.md) | Test competing explanations for a hard technical question. |
| [3D: Browser / Complex](skills/agent-orch-router/modes/3d.md) | Build an interactive browser scene or deliver editable scenes, animations, renders, or engine builds. |
| [Codex, Claude or Gemini Burn](skills/agent-orch-router/modes/burn.md) | Work through authorized backlog using a named provider account until the agreed stopping point. |

[Thorough](skills/agent-orch-router/references/thorough.md) adds independent cross-provider review to Balanced, Performance or UI-Pro without changing who builds.

## Why these models?

The [Artificial Analysis frontier](https://artificialanalysis.ai/evaluations/artificial-analysis-intelligence-index) is the primary input for selecting model and effort profiles by intelligence and cost. [Experienced users' observations](skills/agent-orch-router/references/evidence.md) add a secondary, qualitative view of where each profile works well or falls short.

See the [skill guide](skills/agent-orch-router/SKILL.md) for exact profiles and the [controller designs](docs/controller-designs.md) for native and external routes. The Python inspector reports eligibility without launching workers.

[MIT License](LICENSE) · Tim Osterhus
