# Native Antigravity Swarm

Read for [Swarm mode](../modes/swarm.md) or a separately authorized, bounded GNX [Fleet](../modes/fleet.md) packet. In Fleet, restrict GNX and its descendants to the packet's reserved surfaces and resources. Report the roster, session IDs, and evidence to the Fleet controller for its ledger and acceptance. Apply the [Antigravity subscription preflight](antigravity.md) and [shared dispatch](dispatch.md). Neither a listed model nor a successful CLI exit proves the swarm ran as assigned.

## Start and verify

1. Start a fresh `agy` conversation on `gemini-4-neon-xhigh` in the authorized workspace. Submit `/swarm <work order>` explicitly. Use the interactive CLI and `/swarm board` if the headless route cannot expose the required evidence.

2. Tell GNX to add substantive workers in implementer and planner/reviewer pairs. GNX chooses the number of pairs and each worker's available Gemini Neon picker variant. Record the pair, packet ownership, selected model, and effort on the board. Both workers report results or blockers to `@coordinator`.

   Include the [shared work-order instructions](dispatch.md) in GNX's launch prompt and have GNX carry them into each pair's brief. Each planner/reviewer covers verification for its packet. The native monitor is auxiliary, not a substantive seat. Preserve applicable limits across all sessions.

3. Confirm the coordinator model, effective session permissions, and workspace. Check the board and runtime roster for complete pairs, actual Neon variants, required access, and results for each packet. Check tool traces and the scoped diff for edits outside the implementers' ownership. Do not accept self-identification as a model check. Pause on a mismatch, missing evidence, or quota limits. Do not substitute coordinator or worker families or switch accounts, routes, or billing.

Native workers share the workspace by default. Give parallel implementers disjoint writes. Use separate working copies only when needed to protect concurrent work. Preserve the candidate before removing a worker, since Antigravity can delete its working copy.

## Retain the session

Record the GNX conversation ID with the work order, roster, and returned evidence. Wait for each assigned pair to report its results and GNX to confirm completion. During external review, leave the candidate unchanged and tell GNX the wait is intentional. Resume the same GNX conversation for fixes. Do not restart `/swarm` if continuity is lost. Report the blocker and preserve the candidate.

For headless dispatch, pass `-p '/swarm <work order>' --output-format stream-json` with slash expansion enabled and the same session-scoped permissions as the Antigravity CLI reference. Check `init.model`, `init.permission_mode`, `init.cwd`, and `init.expanded_commands`. Read the `swarm` tool's status output and board posts for roster and completion. A partial result or successful process exit alone proves neither.

Resume with `--conversation <recorded GNX ID>`, the same coordinator model, and the same session permissions. Use a plain-text fix order. Do not overlap controllers for one conversation.

Recheck the roster, effective permissions, and workspace. Verify each assigned implementer's fixes and its partner's recheck. If headless output lacks evidence, inspect the same session interactively if possible. Report a blocker if the evidence remains unavailable.

Record requested limits separately from observed counts. Do not use native Swarm when the runtime cannot enforce an applicable hard limit.

[Swarm guide](https://antigravity.google/docs/swarm/) · [Headless CLI](https://antigravity.google/docs/cli/headless/)
