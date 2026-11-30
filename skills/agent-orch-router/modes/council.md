# Council

Apply [shared dispatch](../references/dispatch.md).

Council uses independent proposals, peer critique, revision, and explicit consensus. Unlike UI-Pro's blind reviews, later rounds share positions and objections.

## Membership

Default required council: **SMAX, OX, GNX**.

[Council Max](council-max.md) uses a different roster. Load it only when requested.

<!-- BEGIN GENERATED:pool:council -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| max-code | SMAX: gpt-6.2-sol / max | research, planning, qa, spec-review | `gpt-6.2-sol` at `max`. Required decision member. |
| opus-deep | OX: claude-opus-5-5 / xhigh | research, planning, qa, spec-review | `claude-opus-5-5` at `xhigh`. Required decision member. |
| neon-member | GNX: gemini-4-neon / xhigh | research, planning, qa, spec-review; verified adapter | Required decision member. Challenge assumptions and compare a distinct, source-backed option. |
<!-- END GENERATED:pool:council -->

Record required membership before openings. Add or change seats only on the user's explicit request. Every appointed member must endorse.

If a required profile or route is unavailable, report an incomplete council and ask the user for an explicit alternate. The sole automatic exception is [preauthorized Fable usage-cap fallback](../references/fable-prompting.md#automatic-usage-cap-fallback), without reducing required model diversity. Disclose any switch. Do not otherwise substitute, omit a required member, or report partial agreement as consensus.

## Independent openings

Give every member the same neutral decision brief:

- Decision question, goals, non-goals, constraints, and acceptance or decision criteria.
- Relevant project instructions and context, research, documentation, and raw evidence.
- Known alternatives, assumptions, and unresolved questions, without a preferred answer.

Apply shared dispatch's fresh-context and inherited-memory isolation rules. Openings also exclude the coordinator's preferred plan and other members' answers.

Each member returns an approach, tradeoffs, cited assumptions and uncertainties, the strongest alternative, and evidence that would change its mind. Capture every opening reply before revealing any reply to another member, including during sequential dispatch.

## Deliberation and revision

Exchange the members' actual positions and supporting evidence, not only the coordinator's synthesis. Each member critiques the strongest competing arguments and answers material objections to its own proposal. Verify important factual claims through relevant non-mutating investigation. Distinguish checked evidence, assumptions, and preferences.

The coordinator maintains a brief evidence and disagreement ledger with source pointers, objections, responses, and unresolved dissent. Do not omit inconvenient objections or select only evidence favoring one plan. Revise a versioned candidate proposal. Each member explicitly retains or changes its position with reasons.

Include independent openings, a peer-response/revision round, and final ratification. Additional deliberation rounds must address a material unresolved objection, new evidence, or a meaningful proposal change. An opening round followed by a coordinator summary is insufficient. There is no arbitrary five-round minimum or fixed turn cap.

Later rounds are shared deliberation, not blind independent votes. Continue a supported exact session, or use fresh packets containing the complete decision-relevant debate, candidate version, and evidence. Exclude unrelated implementation chats. Fresh sessions do not make shared debate independent.

## Final ratification and stopping

Send each required member the identical final proposal version and evidence/assumption packet. Include the relevant debate but withhold other members' final endorsements. Collect separate explicit endorsements or objections, each naming the version, accepted tradeoffs, and any unresolved material concern.

Consensus requires every required member's evidence-backed endorsement of that same version without unresolved material objections. Neither a majority vote nor the coordinator's declaration replaces an endorsement. Agreement acknowledges tradeoffs. It is not proof of objective truth.

Every material design change invalidates affected ratifications. Distribute the updated version to all required members and obtain same-version endorsements before declaring consensus. Never combine endorsements of different proposal versions.

Stop on explicit consensus, the user's budget or deadline, or a blocker. Also stop when further rounds produce no useful evidence or leave the same evidence-backed dispute unchanged. Do not coerce agreement or loop indefinitely. Without consensus, preserve both sides of material dissent and return the cheapest discriminating test or user preference needed. Report missing members, verification limits, and the last proposal version. Stopping or silence is not approval.

## Execution and authority

This decision mode authorizes analysis, deliberation, and relevant non-mutating investigation. It does not authorize implementation, deployment, external messages, purchases, commits, or publication without the user's request.

The sole coordinator owns the brief, ledger, proposal versions, and consensus record. Use [shared dispatch](../references/dispatch.md) and its conditional provider references. Members own their conclusions. Helpers add no votes or top-level coordinators. MFX uses local Muse unless the user selects another route. Without verified exact-session continuation, use fresh sessions with the debate packet. Failed or incomplete execution is not an endorsement.
