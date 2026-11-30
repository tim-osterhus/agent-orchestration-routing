---
name: agent-orch-router
description: Explicit-only routing for delegated work through exact model/effort profiles, stable job slots, and role-aware mode pools. Catalog discovery does not establish an available provider adapter.
disable-model-invocation: true
---

# Agent Orchestration Router

Activate only by explicit invocation. Default: **Balanced Default, pure orchestration**. Read [shared dispatch](references/dispatch.md) and one mode: [Efficient](modes/efficient.md), [Balanced Low/Default/High](modes/balanced.md), or [Performance](modes/performance.md). The mode does not change the controller.

Load [Thorough](references/thorough.md) only for explicit `Balanced + Thorough` or `Performance + Thorough` artifact review.

Other modes: [UI-Pro](modes/ui-pro.md) · [Council](modes/council.md) [Max](modes/council-max.md) · [Frontier Research](modes/frontier-research.md) · [Browser-3D](modes/browser-3d.md) · [Bulk](modes/codex-primary-bulk.md) · [Codex Burn](modes/codex-burn.md) · [Claude Burn](modes/claude-burn.md) · [Gemini Burn](modes/gemini-burn.md).

## Exact profile index

Bundled pool profiles. Efforts: l=low, m=medium, h=high, x=xhigh, max=max. The selected mode controls eligibility.

| Exact model | Aliases → efforts |
| --- | --- |
| gpt-6.2-sol | SL/SM/SH/SX/SMAX → l/m/h/x/max |
| gpt-6.2-astra | AL/AH/AX/AMAX → l/h/x/max |
| gpt-6.1-terra | TM/TH → m/h |
| claude-haiku-5-5 | HL/HMAX → l/max |
| claude-sonnet-5-5 | CNH → h |
| claude-opus-5-5 | OM/OH/OX/OMAX → m/h/x/max |
| claude-fable-5-2 | FM/FH → m/h |
| gemini-4-hydrogen | GHM → m |
| gemini-4-neon | GNM/GNH/GNX → m/h/x |
| muse-wonder-full-1.0 | MFH/MFX → h/x |

For specialty/access gates, compatibility profiles, or retired aliases, read [full catalog](references/catalog.md). For selection rationale read [model fit](references/model-fit.md).

In Claude Code with the agent-orch plugin, use design `claude-plugin` and read [Claude plugin dispatch](references/claude-plugin.md) before the first dispatch.

Optional: [configuration/generation](../../docs/configuration.md), [selection evidence](references/evidence.md). Regenerate tables after changing bindings.
