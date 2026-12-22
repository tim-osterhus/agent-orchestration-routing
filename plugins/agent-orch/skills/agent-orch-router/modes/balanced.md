# Balanced

Balanced Default is the default mode. Low emphasizes smaller, well-bounded packets; High favors separate, deeper jobs when the evidence warrants them. Neither changes role order, pool, or exact effort. Use the needed roles under [shared dispatch](../references/dispatch.md); do not add workers merely to use the pool.

<!-- BEGIN GENERATED:pool:balanced -->
| Role | Primary | Fallback 1 | Fallback 2 | Task fit |
| --- | --- | --- | --- | --- |
| Scout | `GHM` | `SL` | `CSM` | Gather facts or evidence. Return source anchors and gaps. |
| Builder | `SH` | `GNH` | `OM` | Implement a scoped change and verify its behavior. |
| Expert Builder | `AM` | `GNH` | `OH` | Own a complex change across interacting components and prove the affected integration. |
| Investigator | `GNH` | `SX` | `OM` | Trace an ambiguous question and name the evidence that distinguishes explanations. |
| Debugger | `SX` | `GNH` | `OM` | Reproduce the failure, isolate its cause, and verify the smallest fix. |
| Reviewer | `GNH` | `SX` | `OM` | Independently check a frozen candidate against requirements and raw evidence; do not edit. |
| Architect | `AH` | `GNH` | `OH` | Compare approaches, surface tradeoffs, and recommend a testable design. |
| Browser Operator | `AL` | `GNH` | `OH` | Use verified browser or computer tools to exercise the live candidate and capture repeatable evidence. |
| Visual Critic | `GNH` | `AM` | `OH` | Identify concrete visual or interaction defects from rendered evidence; do not edit. |
<!-- END GENERATED:pool:balanced -->

<!-- BEGIN GENERATED:exceptions:balanced -->
- `AH` (Expert Builder only): Explicit escalation for a named integration risk; never automatic for this job. Architect still starts at AH.
<!-- END GENERATED:exceptions:balanced -->

Apply the shared author-independent reviewer selection rule. Use [Thorough](../references/thorough.md) only when explicitly requested.
