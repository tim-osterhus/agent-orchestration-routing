# Efficient

Choose for scoped work with a clear finish line and focused checks. Use the ordered profiles for the needed role, subject to [shared dispatch](../references/dispatch.md). A role is a job, not a stage.

<!-- BEGIN GENERATED:pool:efficient -->
| Role | Primary | Fallback 1 | Fallback 2 | Task fit |
| --- | --- | --- | --- | --- |
| Scout | `GHM` | `SL` | `HL` | Gather facts or evidence. Return source anchors and gaps. |
| Builder | `SM` | `GHH` | `CSH` | Implement a scoped change and verify its behavior. |
| Investigator | `GHH` | `SM` | `CSH` | Trace an ambiguous question and name the evidence that distinguishes explanations. |
| Debugger | `SM` | `GHH` | `CSH` | Reproduce the failure, isolate its cause, and verify the smallest fix. |
| Reviewer | `GHH` | `SM` | `CSH` | Independently check a frozen candidate against requirements and raw evidence; do not edit. |
| Browser Operator | `TM` | `GNM` | `CSH` | Use verified browser or computer tools to exercise the live candidate and capture repeatable evidence. |
| Visual Critic | `GHH` | `TM` | `CSH` | Identify concrete visual or interaction defects from rendered evidence; do not edit. |
<!-- END GENERATED:pool:efficient -->

<!-- BEGIN GENERATED:exceptions:efficient -->
- `TH` (Browser Operator only): Complexity escalation from TM only; not a failover.
- `AL` (Browser Operator only): Explicit choice only.
<!-- END GENERATED:exceptions:efficient -->

Expert Builder and Architect are not automatic roles in Efficient. Split the assignment if that preserves the work and its proof; otherwise surface the missing role. Return stalled UI work with the current state, attempted approaches, and unresolved decision.
