# Headless launch contract

## Preflight

Resolve the native `claude` executable on the current host. Check `--version`, `--help`, and `claude auth status`. Require the user's existing logged-in first-party Claude subscription for this bundle. Inspect only non-secret status fields and environment variable names. Resolve alternate providers, API keys, OAuth-token overrides, forced subagent models, and effort caps before launch. Never extract credentials.

The included agent-file recipes need Claude Code 2.1.281 or later. Check the requested mode, model, and effort on the installed runtime. Auth status does not prove model access or remaining quota. Do not silently substitute models or update software.

Generate an external plan with `scripts/bundle.py claude-plan` from the bundle root. Supply the config, variant, optional preset, task role, cwd, prompt file, and artifact directory. Native routes require host worker controls instead. For direct companion use without the router, add `--direct`. It uses the configured default Claude profile and Consultation when the role is omitted. Explicit authored roles select Implementation. Router-driven calls retain active-pool role/lifecycle restrictions. The output contains arguments, child-environment removals, optional agent definitions, a timeout, and required checks. It does not launch anything.

For Claude-burn plans, pass `--mode claude-burn --burn-account ACCOUNT --burn-endpoint ENDPOINT`. Establish explicit invocation, the intended account, endpoint, and authorized backlog before launch. These non-secret identifiers are offline metadata, not quota verification. Preserve task-role and lifecycle fences. Burn does not enable Orchestration or change the selected permissions.

The controlling agent creates a private artifact directory and saves the task packet. It runs the argument vector without shell interpolation, feeds the prompt file through stdin, and saves stdout/stderr/exit status. On Windows, prefer native `claude.exe`; do not silently change the execution environment to WSL. Do not use `--bare` with subscription login or combine `--bg` with `-p`.

Every native or external Claude work order carries assignment-wide limits and any parent-allocated remaining worker/external-session capacity. Pass inherited mode/pool/role, scope, ownership, permissions, tools, context isolation, neutral-review requirements, remaining deadlines, and limits to descendants. Under positive caps, missing allocation means return a capacity request, not launch helpers. Null/omitted caps add no quota or allocation gate. Helpers add no votes.

## Permission recipes

The supplied Consultation example uses restricted configuration, explicit read tools, empty MCP configuration, no Chrome, and read-only reviewer definitions. All those choices are configurable. Reviewer tool lists are actual capability controls, not promises in a prompt. Broader tool access requires reevaluating any read-only claim. `--safe-mode` is omitted because custom agent definitions are needed. Managed policy/hooks can still apply. Session persistence still writes Claude's own history.

Implementation defaults to permission bypass and the full tool pool without suppressing normal configuration. Choose narrower controls, such as auto or plan mode, and tool allow/deny lists as needed. A configured host prompt target needs a responder. Native workers are subject to host inheritance and managed controls.

Orchestration requires an explicit user request. Its preset uses bypass unless overridden. Obtain explicit assignment-level authorization for that workflow. Do not combine bypass with restricted mode or use safe mode when custom agents are needed. A Haiku worker can inherit available tools or a configured subset. Child permission labels do not restore checks under a bypass parent.

Provide this orchestration work-order instruction:

```text
Delegate basic, bounded, and parallelizable work to the configured Haiku worker.
Use its exact model and effort. Keep very complex reasoning, architecture,
difficult debugging, and integration with the Opus controller. Give workers
disjoint ownership and acceptance checks. Share an explicit deadline only when
provided; otherwise there is no default timeout. Return worker evidence and
check it independently. Stop owned workers when completed or cancelled.
Pass all assignment fences, limits, and remaining deadlines to descendants.
Under positive caps, delegate only within parent-allocated remaining capacity;
without allocation, return a capacity request instead of launching helpers.
Null/omitted caps impose no allocation gate. Review helpers receive neutral
packets and add no votes.
```

## Deadlines and recovery

The configuration is the single timeout source. `timeout_seconds: null` means no skill-imposed timer for the controller, workers, or resumes. Positive values are whole-assignment deadlines, not new budgets per worker or resume. `max_turns: null` means omit both main-session `--max-turns` and subagent `maxTurns`.

The caller must enforce a configured deadline on the exact owned process group/tree and stop its descendants on expiry or cancellation. An output-yield interval is not a job deadline. Do not promise detached lifetime or automatic continuation without a tested owner-specific callback. When no safe lifetime mechanism exists, report the limitation rather than inventing one.

Check saved session ID and terminal state before resuming. Reapply mode, tools, model, effort, and configuration. Preserve normal history for recovery. If configuration changes during an assignment, do not silently broaden the saved session's permissions. Preserve partial work and stop on auth, billing, quota, rate-limit, and exact-model errors, except for the invoked router's preauthorized Fable usage-cap fallback. Follow its trigger, terminal-run, neutral-review, diversity, and disclosure rules. Standalone companion calls have no automatic fallback.

Validate returned model metadata instead of self-identification. Effective effort and context limits may not be observable. HK's 100K target is soft unless supported controls are independently verified; do not advertise a hard cap. This initial plan generator does not enable Ultracode or auto-refresh benchmarks.

References: [Claude CLI](https://code.claude.com/docs/en/cli-reference), [subagents](https://code.claude.com/docs/en/sub-agents), [permission modes](https://code.claude.com/docs/en/permission-modes).
