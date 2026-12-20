# Swarm

Apply [shared dispatch](../references/dispatch.md).

Select **Swarm** or **Gemini Gauntlet** for the base workflow. Select **Gemini Gauntlet Thorough** for the same workflow with independent systemic review. Use the pinned roster, not ordinary mode fallbacks; a missing required route or seat is a blocker. Neither selection changes Performance, Balanced, or Gemini Burn.

<!-- BEGIN GENERATED:pool:swarm -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| swarm-coordinator | GNX: gemini-4-neon / xhigh | planning; verified adapter | Coordinate native Antigravity pairs. Select Neon variants and verify each pair's evidence. |
| codex-acceptance | SH: gpt-6.2-sol / high | qa, spec-review; independent review; explicit selection | Thorough only. Check systemic correctness, invariants, regressions, and behavioral proof outside the swarm. |
| claude-review | OH: claude-opus-5-5 / high | qa, spec-review; independent review; explicit selection | Thorough only. Check cross-component behavior, maintainability, scope, and missing proof outside the swarm. |
<!-- END GENERATED:pool:swarm -->

The table lists the fixed seats. GNX selects and starts the paired workers inside Antigravity. The offline inspector checks the fixed profiles without launching a swarm.

## Gemini Gauntlet

1. The main thread owns scope, acceptance criteria, integration checkpoints, and the delivery decision. Give GNX one coherent assignment with the baseline, ownership, required checks, and applicable limits.

   GNX and its workers do not commit, push, open pull requests, or publish. The main thread handles those actions only with separate authorization.

2. Start one GNX Antigravity session with native `/swarm`. Follow the [Swarm launch reference](../references/antigravity-swarm.md). GNX divides the assignment into work packets and chooses how many pairs to run. Each pair has one Gemini Neon implementer and one Gemini Neon planner/reviewer. GNX chooses each worker's reasoning effort. Only the coordinator has a preset effort within the swarm.

   Each implementer owns its packet's edits and focused tests. Its planner/reviewer helps shape the plan, inspects the result, and sends findings back to the implementer. Pairs handle evidenced corrections within their packet under [coding acceptance](../references/coding-acceptance.md#from-findings-to-repairs). GNX coordinates cross-packet changes, shared-file ownership, and substantial implementation expansion, then checks the cumulative diff. Run independent pairs in parallel and add pairs as work becomes ready. Give shared files and integration one named implementation owner. GNX and planner/reviewers do not make production edits. GNX returns proposed changes beyond the assignment to the main thread for any needed authority.

3. GNX returns the candidate identity, changed paths, raw check evidence, and unresolved risks. The main thread checks the candidate against [coding acceptance](../references/coding-acceptance.md). Base Gauntlet ends at controller verification, not independent sign-off. Project and user review and publication requirements still apply.

## Gemini Gauntlet Thorough

- At meaningful integration checkpoints and for final acceptance, stop writes to the review candidate. The main thread launches fresh SH and OH sessions outside the swarm. Read [Claude execution](../references/claude-execution.md) for OH.

- Give both reviewers the same frozen candidate, requirements, baseline, and raw evidence. Exclude swarm discussion, earlier verdicts, and each other's initial findings. Both reviewers report systemic issues to the main thread without editing.

- Send substantiated findings back to the same GNX session. GNX assigns fixes to the responsible pair. Its implementer makes the fixes and its planner/reviewer rechecks the result. Get fresh SH and OH coverage of material changes on the same final candidate. Reuse evidence only where it still applies.

- No swarm verifier or controller can fill a Thorough seat. Stop at acceptance, an applicable limit, or a blocker. If either seat or required evidence is missing, report that Thorough is incomplete.
