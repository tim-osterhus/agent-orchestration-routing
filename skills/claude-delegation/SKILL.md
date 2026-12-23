---
name: claude-delegation
description: Explicit-only headless Claude Code consultation, implementation, or opt-in adaptive orchestration using the user's signed-in subscription and shared bundle configuration.
---

# Claude Delegation

Use only when the user requests Claude involvement, directly or through an explicitly invoked router configuration that permits it. Use native Claude Code subscription login, not an API wrapper or browser project. Standalone consultation defaults to Consultation. Routed work defaults to Implementation controls without changing the work order's role. Orchestration requires an explicit request.

Router-driven work retains the selected variant and mode. Read [routing policy](../agent-orch-router/references/routing-policy.md) for burn gating or an explicit on-call trial. Before burn launch, establish the intended account, endpoint, and authorized backlog. Burn eligibility does not enable Orchestration or change the selected permissions. Honor runtime, provider, project, and configured limits across descendants. Claude helpers inherit the selected tools, permissions, pool, and scope. Native Claude workers under Claude-first do not require a second CLI controller.

Read [the launch contract](references/headless-cli.md). Resolve model, effort, tools, timeouts, turn limits, and worker settings from [shared configuration](../../config/routing.json), [profiles](../../config/models.json), [roles](../../config/roles.json) and the selected preset. Default profile: OH. Consultation defaults to 60 minutes total; Implementation to 60 minutes of inactivity with no elapsed-time cap; Orchestration to neither. No mode has a default turn cap.

- **Consultation defaults:** Read/Glob/Grep with optional reviewers using the same read tools. Configure reviewer tools, model, prompt, and permission mode independently. Authorized test execution can use an explicit tool/approval override rather than a mandatory role change.
- **Implementation defaults:** full built-in tools and permission bypass for trusted workspaces. Normal configured integrations may load. Select narrower permissions when required. Implementation launch settings alone do not authorize editing a review assignment.
- **Orchestration:** any eligible Claude profile may lead its assignment. Work directly or delegate useful independent tasks to native Claude subagents at the controller's discretion. Choose eligible models and efforts within the assignment's boundaries. Only the optional Opus/Haiku preset fixes the team structure. Permission bypass requires explicit assignment-level authorization.

These mode names describe workflows, not immutable permission boundaries. Validation rejects invalid controls and native incompatibilities, not an operator's supported approval choice. No mode automatically escalates after a denial. Task scope remains separate from tool availability.

Check the CLI version/help, first-party subscription auth status, and credential/provider overrides before dispatch. Never read credential stores, extract tokens, buy credits, enable paid extra usage, or change billing/authentication automatically. Remove effort/history environment overrides only from the launched child when needed; report managed policy caps and forced subagent-model overrides.

Give the session a trusted cwd, relevant project instructions, bounded scope, file ownership, dependencies, acceptance checks, and originating assignment ID. Keep the existing checkout unless isolation is required or requested. Preserve user changes. Full tools and bypass do not authorize unrelated deletion, account changes, deployment, purchases, outbound messages, or Git history changes.

For every design, include assignment-wide limits and allocated delegation capacity in the packet. Pass mode/pool/role, scope, permissions, tools, context isolation, neutral-review requirements, remaining deadlines, and limits to descendants. Under positive caps, the parent allocates remaining worker/external-session capacity. Without allocation, return a capacity request instead of launching helpers. Null/omitted caps impose no allocation gate or default quota. Helpers add no votes.

Capture a unique session ID, prompt, result, stderr, and exit status outside the project. Fresh sessions are the default. Resume only the exact saved ID with the same mode and remaining deadline. Never choose a session by title or latest-session shortcut.

Use owned completion mechanisms rather than tight polling. Cancel only the verified owned process tree. Preserve partial work and stop on quota, billing, auth, rate-limit, or model-access errors, except for the invoked router's preauthorized [Fable usage-cap fallback](../agent-orch-router/references/fable-prompting.md#automatic-usage-cap-fallback). That exception does not apply to standalone companion calls. No timeout does not mean indefinite retries or guaranteed background continuation.

Inspect JSON errors, permission denials, result completeness, returned model metadata, diffs, and independent tests. Report requested versus observed model/effort, verification limits, session ID, artifact paths, changes/findings, tests, and remaining issues. Do not treat model prose or success exit alone as proof.
