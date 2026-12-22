# Fable assignment briefs

For FH or FX only. Give the outcome, constraints, failed approaches and raw evidence. Ask FH to challenge a premise and offer a materially different solution. Ask FX to explore a promising alternative in depth only when conventional approaches have stalled and the potential gain warrants it.

Keep the same acceptance tests and ownership. Name non-goals and exact approved actions; a reframing is not permission to expand scope. Append corrections in a new turn rather than rewriting history. Require evidence, not self-assessment.

## Automatic usage-cap fallback

Only for router-owned delegated Fable work, never controllers, exact user pins or no-substitution requests. On confirmed Fable usage exhaustion (including confirmed exhaustion of unclear scope), permit one mapped attempt:

| Requested profile | Actual fallback profile | Exact model | Effort |
| --- | --- | --- | --- |
| FH | OX | claude-opus-5-6 | xhigh |
| FX | OMAX | claude-opus-5-6 | max |

Exclude confirmed shared exhaustion, bare 429s, auth, billing, access, overload and transport errors. [Same-model funding handoff](claude-execution.md#confirmed-usage-handoff) is separate. Never add billing, switch accounts, bypass funding limits or chain retries.

Confirm the owned attempt is terminal. Preserve partial work; launch a fresh owned session with the original role, ownership, lifecycle, permissions, tools, checks, deadline and remaining limits. For independent review pass only neutral evidence, not prior verdicts. Preserve diversity and same-version approval; never double-count Opus. [Council Max](../modes/council-max.md) follows its membership rules instead.

Only this trigger preauthorizes a mapped pool or role exception. The offline planner does not retry: record the actual profile and role with `--role-override` (not a named job), adding `--allow-out-of-pool` only if needed. Report cap evidence, requested/actual profiles, model, effort, session IDs and remaining limits. Stop and report if blocked.

Sources: [video discussion](https://youtu.be/ha1Iu9YWMtw?t=384), [prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2).
