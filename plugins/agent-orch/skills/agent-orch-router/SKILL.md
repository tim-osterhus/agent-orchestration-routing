---
name: agent-orch-router
description: Explicit-only delegation through exact model/effort profiles and role-aware pools, including Swarm (Gemini Gauntlet). Catalog presence does not prove adapter access.
disable-model-invocation: true
---

# Agent Orchestration Router

Activate only by explicit invocation. Default: **Balanced Default, adaptive delegation**. Read [shared dispatch](references/dispatch.md), [funding and availability](references/availability.md), and one mode: [Efficient](modes/efficient.md), [Balanced Low/Default/High](modes/balanced.md), or [Performance](modes/performance.md). The mode does not change the controller.

Load [Thorough](references/thorough.md) only for explicit `Balanced + Thorough`, `Performance + Thorough`, or `UI-Pro + Thorough` artifact review.

Other modes: [Fleet](modes/fleet.md) · [Swarm (Gemini Gauntlet / Thorough)](modes/swarm.md) · [UI-Pro](modes/ui-pro.md) · [Council](modes/council.md) [Fast](modes/council-fast.md) / [Max](modes/council-max.md) · [Frontier Research](modes/frontier-research.md) · [3D (Browser / Complex)](modes/3d.md) · [Codex, Claude, or Gemini Burn](modes/burn.md).

## Exact profile index

In the three main modes and UI-Pro, each job has a primary and two ordered alternatives. Use [role definitions](references/roles.md) as needed. Explicit pins stay exact. Efforts: l=low, m=medium, h=high, x=xhigh, max=max. The selected mode controls eligibility.

<!-- BEGIN GENERATED:index -->
| Exact model | Aliases → efforts |
| --- | --- |
| claude-fable-5-2 | FH → h |
| claude-haiku-5-5 | HL/HMAX → l/max |
| claude-opus-5-6 | OM/OH/OX/OMAX → m/h/x/max |
| claude-sonnet-5-6 | CSM/CSH → m/h |
| gemini-4-neon | GNM/GNH/GNX → m/h/x |
| gemini-helium | GHM/GHH → m/h |
| gpt-6.1-terra | TM/TH → m/h |
| gpt-6.2-sol | SL/SM/SH/SX/SMAX → l/m/h/x/max |
| gpt-6.3-astra | AL/AM/AH/AX/AMAX → l/m/h/x/max |
| muse-wonder-full-1.0 | MFH/MFX → h/x |
<!-- END GENERATED:index -->

For specialty/access gates, compatibility profiles, or retired aliases, read [full catalog](references/catalog.md). For selection rationale read [model fit](references/model-fit.md).

In Claude Code with the agent-orch plugin, use design `claude-plugin` and read [Claude plugin dispatch](references/claude-plugin.md) before the first dispatch.

Optional: [configuration/generation](../../docs/configuration.md), [selection evidence](references/evidence.md). Regenerate tables after changing bindings.
