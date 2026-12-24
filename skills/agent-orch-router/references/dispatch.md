# Shared dispatch

Read once with [funding and availability](availability.md) and the selected mode. Explicit choices override defaults for the named assignment. Preserve mode, bias, review modifier, style and endpoint until changed. Never change the parent or other threads.

**Adaptive delegation:** for a small, bounded task with clear checks, default to supporting delegation (controller may execute directly). Otherwise use pure orchestration: delegate substantive investigation, edits, tests, review and integration fixes; coordinate and accept evidence. Respect explicit styles, worker pins, mode-specific duties and required independent reviews. Report unavailable required delegation. At ~100K context tokens, after ~12 consecutive direct tool calls, hand the rest to a fresh worker with state, decisions and remaining proof, unless nearly done or costly to reload.

Freeze scope and acceptance criteria before work. Before substantial implementation, verify required sources, build, runtime and test access; flag gaps immediately. Optimization and open-ended polish require a measurable baseline, target, stopping condition and verification in the intended environment.

Choose the smallest suitable [job](roles.md), not a worker per row. Escalate only for a named uncertainty or missing proof. Avoid >20% more usage for ~5% score gain alone; benchmark prices are not quotas. Prefer Standard speed; reserve Persistent for deliberate open-ended experiments. Never change host settings.

Honor pins; never substitute silently. Outside-pool work needs explicit pool and role authority or a documented exception. Catalogs and preferences grant no authority.

Use native workers for the host provider. For external Codex under Claude, follow the [controller adapter](../../../docs/controller-designs.md); the Claude plugin uses its own relay instead. Verify account, route, model, effort, inherited tier, tools and effective access. Unverified required adapters are ineligible. Native Codex workers remain leaves unless explicitly authorized. No nested controllers outside the selected workflow.

Default to full tools and maximum supported permissions for trusted work, including reviews. Apply narrower requests and mandatory controls first. Use session settings only. Never widen after denial, switch accounts or enable paid usage. Tools grant no additional task authority. Publication and account changes need separate authorization.

Give each worker the exact profile, scope, ownership, non-goals, instructions, proof and stop conditions. Verify handoffs and restore missing context on repairs. Disjoint writes only; one owner per shared asset. Investigations return sources, constraints, edge cases and gaps.

Final acceptance requires fresh author-independent review and evidence for the delivered candidate. Base Gemini Gauntlet ends at controller verification unless stronger requirements apply. Reviewers need reassignment to fix. Use fresh sessions without inherited author discussions, prior findings, scores, verdicts or persuasion. Check memory and project context. Keep ledgers outside reviewed workspaces and review citations out of code and commits. Disclose contamination; targeted rechecks are not independent votes. Follow required provider diversity and candidate identity.

Track cumulative usage per funding route across controller, local/remote descendants, retries and resumes; mark estimates or gaps. Respect all applicable limits. Count active workers against `max_parallel_workers`, active external runs against `max_external_sessions_per_assignment`; exclude idle threads. Split remaining positive allocations across descendants; request capacity if unallocated. An external-session cap does not gate uncapped native workers. Null/omitted caps add no ceiling or allocation requirement. Helpers inherit scope, pool, role, permissions, context isolation and remaining deadlines; they add no votes.

Preserve ownership, cancellation and deadlines across continuations. Prefer completion events, then one long wait; verify delivery before promising resumption. Checkpoint evidence and open work. Separate product, evaluator, infrastructure and access failures. Retry only with changed inputs, a supported transient condition or a new hypothesis. Stop at acceptance or report blockers.

## Read only when applicable

- Code or documentation changes, reviews of those changes, or publication: [coding acceptance](coding-acceptance.md).
- Claude: [Claude execution](claude-execution.md). For FH/FX only, also read [Fable prompting and usage-cap exception](fable-prompting.md).
- Muse: [Muse checks](muse.md).
- Helium or Neon: [Antigravity CLI](antigravity.md).
- KK31: non-executable until an exact effort is verified.
