# Usage Burn

Select a named variant explicitly. Use [shared dispatch](../references/dispatch.md) and the selected provider's execution reference. Establish the intended account, authorized backlog, the user's usage reserve, and reset/deadline or queue endpoint before dispatch. Ask only for missing inputs. Choose by task fit within the named top-level pool. Except for the OH-led native helper under Claude Burn, any outside-pool assignment requires a new explicit order. Any cross-funding handoff, even for the same model and effort, also requires a new explicit order. Record the funding route and whose allowance it uses.

Do not switch accounts, retry merely to consume allowance, enable overages, or fall back to API billing. Respect quota windows and the user's reserve. Stop on quota, billing, authentication, rate-limit, or model-access failures; do not change authentication or enable paid extra usage. On a stall, record the next useful check and take another ready authorized item. Stop launching at quota, the endpoint, queue completion, or authorized backlog completion. Let owned work finish within its deadline, preserve partial results and pending items, and restore the previous mode and bias (Balanced Default if none). The user may end or extend the sprint. Burn does not enable Orchestration or change permissions.

## Codex Burn

Complete useful authorized Codex backlog work before its account endpoint. Keep accounts separate and preserve Claude usage unless the user explicitly authorizes an exception. If a packet stalls without a useful next check, save its evidence and what would unblock it; take another ready, authorized item. If none remain, stop launching and report stalled items.

<!-- BEGIN GENERATED:pool:codex-burn -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| standard | SM: gpt-6.2-sol / medium | general | Use for ordinary authorized implementation or verification with a clear change surface and acceptance checks. |
| deep | SH: gpt-6.2-sol / high | general | Use for backlog diagnosis or integration where uncertainty warrants additional reasoning. |
| hard | SX: gpt-6.2-sol / xhigh | general | Use for difficult authorized implementation or debugging with multiple interacting constraints. |
| reasoning-high | AH: gpt-6.3-astra / high | general | Use for demanding cross-component diagnosis or analysis when Astra High is sufficient. |
| reasoning | AX: gpt-6.3-astra / xhigh | general | Use for complex diagnosis or independent analysis when Astra XHigh fits the authorized backlog. |
| broad | AMAX: gpt-6.3-astra / max | general | Consider for demanding analysis, implementation, or verification when task fit warrants Max effort. Verify tools for interactive work. Select only authorized backlog work. |
<!-- END GENERATED:pool:codex-burn -->

## Claude Burn

Respect both five-hour and weekly limits. Use [Claude execution](../references/claude-execution.md). Fable is not in this pool. For a separately authorized, non-pinned Fable assignment, apply the [ordinary Fable rules](../references/fable-prompting.md#automatic-usage-cap-fallback), subject to the cross-funding rule above. Never substitute for an exact pin.

<!-- BEGIN GENERATED:pool:claude-burn -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| haiku-max | HMAX: claude-haiku-5-5 / max | one-off | Use for a bounded one-off backlog packet with concrete inputs, ownership, and acceptance checks. |
| sonnet | CSH: claude-sonnet-5-6 / high | general | Use for scoped authorized implementation or analysis needing more judgment than a small Haiku packet. |
| opus-medium | OM: claude-opus-5-6 / medium | general | Handle bounded changes and integration following established patterns. |
| opus | OH: claude-opus-5-6 / high | general | Prefer for general implementation, optimization and refactoring, or independent review. In Claude Burn only, OH may assign bounded native HM (Haiku XHigh) helpers on the same account and route within scope, reserve and limits. HM is not top-level and adds no review seat. |
| opus-deep | OX: claude-opus-5-6 / xhigh | general | Use for difficult authorized analysis, implementation, or integration with interacting requirements. |
| opus-max | OMAX: claude-opus-5-6 / max | general | Reserve for exceptional work with a concrete stopping condition, never just to consume allowance. |
<!-- END GENERATED:pool:claude-burn -->

## Gemini Burn

Use the already signed-in Google subscription account and the [Antigravity CLI](../references/antigravity.md). Do not charge credits. Route substantive work only to this Gemini pool. A non-Gemini exception requires the user's explicit choice.

<!-- BEGIN GENERATED:pool:gemini-burn -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| routine | GHM: gemini-helium / medium | implementation, research; verified adapter | Handle small authorized changes or concrete extraction with focused checks. |
| bounded | GNM: gemini-4-neon / medium | implementation, research, planning, qa, spec-review; verified adapter | Implement bounded changes on the authorized queue, or trace a scoped question. Return focused checks or precise evidence. |
| neon-diagnosis | GNH: gemini-4-neon / high | research, planning, qa, spec-review; verified adapter | Diagnose a difficult issue or independently critique a plan or fix. |
| neon-counterhypothesis | GNX: gemini-4-neon / xhigh | research, planning, qa, spec-review; escalation; verified adapter | Resolve a named uncertainty that cheaper checks could not settle. |
<!-- END GENERATED:pool:gemini-burn -->
