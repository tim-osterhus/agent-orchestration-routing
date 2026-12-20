# Fleet execution

Use the [Fleet roster](../modes/fleet.md) and the host's supported tools. Do not import ordinary mode role triples. The ledger preserves recovery state. It is not a lock service, unattended scheduler, or guarantee that sessions survive the controller.

## Ledger and readiness

Keep one assignment-local ledger in a private, persistent directory outside review workspaces and tracked files. Record its path in the controller checkpoint. Reuse an existing job record if it preserves these fields. Only the controller updates the ledger.

- Assignment: objective, non-goals, baseline, current integrated candidate, integration owner, applicable limits, and shared-resource capacity.
- Packet: stable ID, deliverable, dependencies, input/output contract versions, exact profile, writable paths or assets, resource needs, required evidence, and owner.
- Receipt: state, dispatch attempt ID, route/session ID, candidate identity, evidence pointers, findings and dispositions, and next useful action or blocker.

Use `blocked → ready → running → checking → integrated`. A confirmed defect returns to its owner as a bounded repair. Record completion separately for non-writing packets. Consumers may build and run local checks against an accepted contract or fixture. Keep real-dependency verification pending until the consumer runs against the integrated dependency.

## Dispatch and integration

1. After a completion, blocker, contract change, or freed resource, reconcile active ownership. Prioritize integration blockers and critical-path dependencies, then required checks and other ready work.
2. Dispatch nonconflicting ready packets as capacity opens. Do not wait for unrelated packets to finish. If verification or integration is backing up, spend capacity there before launching more writers.
3. Give each writer exclusive ownership. Writers may edit and test disjoint paths in the shared checkout. Give shared contracts and generated outputs named owners. Serialize scarce resources independently of worker slots. Use separate working copies only to resolve real contention or isolation needs. Route recorded dependencies directly where supported. Changes to scope or contracts still go through the controller.
4. The controller authorizes integration. One named owner assembles cleared changes and identifies the integrated candidate, excluding unrelated edits. If contracts, dependencies, environment, or assumptions change, mark affected packets and evidence stale. Reconcile affected workers and rerun affected checks before relying on that evidence. Review a frozen revision or snapshot. Independent work may continue in disjoint paths or a separate workspace only if it cannot change the review candidate or its required inputs.

Parallelize different deliverables. Commission competing implementations only for a named uncertainty and a shared comparison criterion. Nested workers inherit ownership and applicable limits. Do not fork another top-level controller. If a required hard limit cannot be enforced on a route, do not use that route.

## Recovery

Record dispatch intent before launch and the returned session ID afterward. After interruption, reconcile uncertain launches against the exact runtime job, ownership, and candidate. Never infer that an unresponsive worker has stopped.

Resume the verified owning session when supported. Hold unresolved write reservations and shared resources until the worker and descendants stop or lose access to the affected surfaces and resources. Keep counting unresolved sessions against applicable capacity until the runtime confirms they no longer count. Check and preserve partial changes before transferring ownership. Continue independent ready work only within unreserved ownership, resources, and capacity.

Use completion events where supported. Persist the current state before ending or handing off the turn. Do not promise automatic wake-up without verified delivery to the exact controller.
