# Funding and availability

At invocation, check `~/.config/agent-orch-router/preferences.json`. If absent, use the defaults below. If present, read and apply it before dispatch. Stop on unreadable, malformed or invalid settings rather than ignoring them. Never copy it into the plugin or publish it. See [configuration](../../../docs/configuration.md#one-checkout-personal-preferences).

Merge `funding` by route. Exclude `disabled_profiles` from all selections, including exceptions. A `role_modes` override may only reorder the same three codes of the named mode and job. `local` may identify absolute paths to the installed `claude_delegation` directory, `agy` and `muse` executables, and a `claude_mode` default for external companion work. Verify those paths before use. Never execute arbitrary preference values. The [example](../../../config/preferences.example.json) contains no credentials.

| Funding route | Public default | Execution route |
| --- | --- | --- |
| `codex` | preferred | Native Codex |
| `gemini` | preferred | Gemini through the configured Antigravity subscription/adapter |
| `claude-code` | preferred | Claude through the signed-in Claude Code route |
| `antigravity-claude` | disabled | Claude through the Antigravity route, only when enabled and supported |

Preferred routes are eligible for ordinary dispatch. A reserve route is eligible when preferred routes cannot fill the assignment, or when a pin or required provider coverage calls for it. Disabled routes are not used; report a conflict with an explicit requirement. The user may override a preference for an assignment, but that does not override route-specific access or runtime gates. Do not infer authorization for API billing, extra usage, another account, or a broader route from a model selection.

On the Claude plugin route, count the Haiku relay's Claude usage separately. A Claude reserve applies to substantive work, not the forwarding overhead of an authorized Codex assignment. Disabled or unavailable Claude funding blocks the relay. A no-Claude instruction blocks it too. Do not count the relay as a reviewer.

## Pick and verify

1. Honor exact user pins and mode-required profiles, roles, and pools. Otherwise select the needed role and try eligible preferred routes before reserves, preserving the role chain's profile order within each. For ordinary review, try an author-distinct provider first, including an eligible reserve, then a fresh reviewer from the author's provider if diversity is optional.
2. Verify the profile, route, access, tools, and session using applicable launch guidance. Reuse current, applicable local checks; do not probe every candidate or run speculative inference. A CLI model listing establishes neither live access nor remaining quota.
3. On explicit unsupported-model, effort, or tool evidence, that candidate cannot fill the role in that harness. An automatic ordered role may try its next eligible candidate. A confirmed quota exhaustion makes the affected route/profile ineligible while the known limit applies; follow any applicable provider-specific handoff. A model-entitlement denial is not quota and must not be retried through another account or harness.
4. Diagnose authentication, billing, policy, permission, and transient transport/rate-limit failures at the affected route. Do not reinterpret them as unsupported profiles or exhausted quota, trigger a usage handoff, or switch routes to evade a control. A generic 429 is not proof of quota exhaustion. Report unresolved controls or required access gaps. An exact assignment must not silently change model or effort.

Use existing, applicable quota evidence from native status or provider errors. Record affected route/profile, cap scope, observation, and provider-confirmed reset if given. Do not invent reset times, infer remaining quota from billing estimates or authentication state, repeatedly probe unchanged limits, or require a quota sweep. Unknown reset is not a timed block.

For Claude Code, follow [Claude execution](claude-execution.md). A route handoff never creates a different provider seat. Any provider-specific handoff must preserve the actual model and effort, role, lifecycle, and authority; never duplicate writers. Retain partial work and assign only what remains. If no permitted route can fill a required seat, report the requirement and evidence.

Record the requested role/profile, actual model and effort (including anything unverified), actual model provider, funding route, observed failure or handoff reason, session IDs when available, and remaining gaps.
