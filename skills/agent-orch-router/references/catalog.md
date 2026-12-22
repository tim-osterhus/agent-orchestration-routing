# Full profile catalog

## Standard frontier

These 14 exact profiles are on the [December 22 v5.1 frontier](evidence.md). Four other measured points have no matching alias. Membership does not establish task fit, subscription cost, or dispatch availability.

<!-- BEGIN GENERATED:catalog-frontier -->
| Code | Exact model | Effort |
| --- | --- | --- |
| LL | gpt-6-luna | low |
| LM | gpt-6-luna | medium |
| TH | gpt-6.1-terra | high |
| AL | gpt-6.3-astra | low |
| TX | gpt-6.1-terra | xhigh |
| SM | gpt-6.2-sol | medium |
| SH | gpt-6.2-sol | high |
| SX | gpt-6.2-sol | xhigh |
| SMAX | gpt-6.2-sol | max |
| CSH | claude-sonnet-5-6 | high |
| OM | claude-opus-5-6 | medium |
| OH | claude-opus-5-6 | high |
| OX | claude-opus-5-6 | xhigh |
| OMAX | claude-opus-5-6 | max |
<!-- END GENERATED:catalog-frontier -->

## Specialist exceptions

These disjoint exceptions neither expand pools nor authorize spending. Access describes the evidence source or required adapter, not permission to use that funding route. For Claude, `public_api` is benchmark metadata; route actual work through [Claude execution](claude-execution.md). See [model fit and specialist evidence](model-fit.md) for evidence, limitations, and conditional candidates.

<!-- BEGIN GENERATED:catalog-specialists -->
| Code | Exact model | Effort | Task exception | Access |
| --- | --- | --- | --- | --- |
| MWM | muse-wonder-1.0 | max | Website design and visual aesthetics | public_api_standard |
| MSX | muse-spark-1.3 | xhigh | Economical website and UI generation | public_api_standard |
| MFMAX | muse-wonder-full-1.0 | max | Delegation prompts, skill authoring, and steerable prose | muse_code_subscription |
| KK31 | kimi-k3.1-pro | unspecified | Terminal-intensive engineering and tool execution | public_api_or_self_hosted_weights |
| GA4H | gemini-4-argon | high | Visual reasoning and MCP tool use | public_api |
| MFH | muse-wonder-full-1.0 | high | Independent final QA for copywriting, documentation, and UI design | muse_code_subscription |
| GNX | gemini-4-neon | xhigh | Counterhypotheses for unresolved technical questions | antigravity_subscription |
| DSFH | deepseek-flash | high | Budget workflow experiments | public_api_rolling_alias_or_self_hosted_weights |
| G38FH | gemini-3.8-flash | high | Audio understanding and multimodal intake | public_api |
| FH | claude-fable-5-2 | high | Challenge assumptions and propose a materially different approach | public_api |
| FX | claude-fable-5-2 | xhigh | Explore a high-value alternative in depth after conventional approaches stall | public_api |
<!-- END GENERATED:catalog-specialists -->

Kimi needs a supported runtime effort. Wonder Full uses Muse Code subscription, not Wonder's API. Verify adapter, account, tools, effort, and data handling. For ordered jobs use [funding and availability](availability.md); pins never silently change. Permissions remain independently configurable.

## General profiles

<!-- BEGIN GENERATED:catalog-general -->
| Code | Exact model | Effort |
| --- | --- | --- |
| HL | claude-haiku-5-5 | low |
| TL | gpt-6.1-terra | low |
| EX | muse-ember-1.0 | xhigh |
| EMAX | muse-ember-1.0 | max |
| TM | gpt-6.1-terra | medium |
| SL | gpt-6.2-sol | low |
| AM | gpt-6.3-astra | medium |
| AH | gpt-6.3-astra | high |
| AX | gpt-6.3-astra | xhigh |
| AMAX | gpt-6.3-astra | max |
| GHL | gemini-helium | low |
| GHM | gemini-helium | medium |
| GHH | gemini-helium | high |
| GHX | gemini-helium | xhigh |
| GNM | gemini-4-neon | medium |
| GNH | gemini-4-neon | high |
| CSM | claude-sonnet-5-6 | medium |
| CSMAX | claude-sonnet-5-6 | max |
<!-- END GENERATED:catalog-general -->

See [other exact profiles](compatibility.md) for models that modes and custom pools can use outside the benchmark frontier. Outside-pool selections require an explicit request. See the [v0.2.0 alias and job migrations](../../../docs/configuration.md#v020-migration). Retired Fast codes, `fast`, `tokenburn`, and `CMAX` fail with migration guidance.

Use FH for an alternate framing, FX for a deeper investigation of a promising alternative after conventional approaches stall. Neither is a general upgrade.

For dispatch gates, provider checks, and the conditional Fable fallback, follow [shared dispatch](dispatch.md).
