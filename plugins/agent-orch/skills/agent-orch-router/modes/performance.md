# Performance

Apply [shared dispatch](../references/dispatch.md).

Favor stronger judgment and verification when the task warrants them. Name the unresolved question or check before escalating. After a stall, say what the next pass will do differently. For optimization, compare the primary metric and guardrails against the same baseline under matching conditions.

<!-- BEGIN GENERATED:pool:performance -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| neon-diagnosis | GNH: gemini-4-neon / high | research, planning, qa, spec-review; verified adapter | Ground the plan or critique in source evidence. Identify the constraints and checks that would change the approach. |
| neon-counterhypothesis | GNX: gemini-4-neon / xhigh | research, planning, qa, spec-review; verified adapter | Investigate a difficult unresolved question. Develop competing explanations and identify what would distinguish them. |
| opus-author | OH: claude-opus-5-5 / high | general | Lead complex implementation or refactoring. Keep behavior and architecture constraints visible through focused tests. |
| debugger | SX: gpt-6.2-sol / xhigh | general | Reproduce difficult failures, isolate causes, and implement focused fixes. |
| claude-deep-review | OX: claude-opus-5-5 / xhigh | general | Handle difficult integration or independently verify cross-component behavior and acceptance evidence. |
| reasoning | AX: gpt-6.2-astra / xhigh | general | Analyze cross-system failures or challenge a candidate against failure cases and invariants. |
| fable | FH: claude-fable-5-2 / high | one-off | Consider for demanding reasoning, implementation, or fresh architectural framing when an approach stalls or offers too-similar alternatives. Return a candidate checked against the same acceptance criteria, or an independent review, within the bounded assignment. |
<!-- END GENERATED:pool:performance -->

FH may author or review a bounded assignment. No profile is a required stage. Use a fresh reviewer for independent acceptance.

Prove the fix changes the intended behavior. Compare the final diff with the scoped baseline. Explain what requirement or regression risk each new abstraction, guard, or piece of test scaffolding covers. Remove additions that do not earn their place without weakening necessary coverage.
