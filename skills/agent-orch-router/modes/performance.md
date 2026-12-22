# Performance

Use for demanding work needing stronger judgment or verification. Name the unresolved question or missing proof before escalating. Prefer Builder (OH) for optimization and substantial refactoring. Use Expert Builder (OX) when the bottleneck spans coupled components. For optimization, compare the primary metric and guardrails against the same baseline under matching conditions.

<!-- BEGIN GENERATED:pool:performance -->
| Role | Primary | Fallback 1 | Fallback 2 | Task fit |
| --- | --- | --- | --- | --- |
| Scout | `GHH` | `AM` | `OM` | Gather facts or evidence. Return source anchors and gaps. |
| Builder | `OH` | `AH` | `GNX` | Implement a scoped change and verify its behavior. |
| Expert Builder | `OX` | `AX` | `GNX` | Own a complex change across interacting components and prove the affected integration. |
| Investigator | `GNX` | `AH` | `OX` | Trace an ambiguous question and name the evidence that distinguishes explanations. |
| Debugger | `AH` | `OH` | `GNX` | Reproduce the failure, isolate its cause, and verify the smallest fix. |
| Reviewer | `AH` | `OH` | `GNX` | Independently check a frozen candidate against requirements and raw evidence; do not edit. |
| Architect | `OX` | `AX` | `GNX` | Compare approaches, surface tradeoffs, and recommend a testable design. |
| Browser Operator | `AM` | `GNH` | `OH` | Use verified browser or computer tools to exercise the live candidate and capture repeatable evidence. |
| Visual Critic | `GNX` | `AH` | `OX` | Identify concrete visual or interaction defects from rendered evidence; do not edit. |
<!-- END GENERATED:pool:performance -->

<!-- BEGIN GENERATED:exceptions:performance -->
- `FH` (Architect only): Explicit alternate framing for a stalled design; not an automatic fallback.
- `AMAX` (Architect only): Explicit escalation for an exceptional design risk; name the unresolved question and stopping condition.
- `OMAX` (Architect only): Explicit escalation for an exceptional design risk; name the unresolved question and stopping condition.
<!-- END GENERATED:exceptions:performance -->

Use the needed roles and the shared author-independent reviewer selection rule in [shared dispatch](../references/dispatch.md). Use [Thorough](../references/thorough.md) only when explicitly requested. Apply [coding acceptance](../references/coding-acceptance.md) for behavior checks and cumulative proof.
