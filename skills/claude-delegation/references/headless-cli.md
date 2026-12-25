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

Implementation defaults to permission bypass and the full tool pool without suppressing normal configuration. `lean_jobs` lists jobs whose launches omit skills, MCP servers and Chrome; the default is Reviewer. Plan with `--no-lean` when a review needs them, or with `--lean` for other work that does not. Choose narrower controls, such as auto or plan mode, and tool allow/deny lists as needed. A configured host prompt target needs a responder. Native workers are subject to host inheritance and managed controls.

Orchestration requires an explicit request. Any eligible Claude controller may work directly or delegate at its discretion. The base configuration uses auto permissions. The optional Opus/Haiku preset limits controllers to OH/OX and supplies a Haiku XHigh worker by default. Its bypass setting requires explicit assignment-level authorization. Child permission labels do not restore checks under a bypass parent.

Include the generated `work_order_requirement` in the prompt. Supply the permitted profiles, exclusions, and remaining limits. Honor exact pins. Retain personal responsibility for integration or an independent verdict; helpers do not provide separate votes.

## Deadlines and recovery

The caller enforces the plan. `timeout_seconds` caps total assignment time; `idle_timeout_seconds` caps consecutive inactivity. Null disables only that timer. Respect the earliest applicable limit, including explicit deadlines. Never reset budgets merely because of a resume, retry or worker launch. Null `max_turns` omits both turn caps.

For an idle limit, preflight the plan's [streaming flags](https://code.claude.com/docs/en/headless). Start a monotonic timer at launch. Use `ClaudeIdleTimer(plan["idle_timeout_seconds"])` from `scripts/bundle.py` or equivalent:

1. Bound each wait for output or process exit by `timer.remaining()` and any earlier deadline. Drain stderr separately. A silent stream must still time out.
2. Save stdout as private JSONL. Feed each parsed event to `timer.observe(event)`. New model output, tool calls and results, including subagent work, reset inactivity. Call `timer.progress()` for other verified advances such as new build output or completed test cases. Mere process existence, elapsed-tool heartbeats, keepalives, retry notices and status polling do not count.
3. Save the terminal `result` event as `result_file` and verify it against the session and exit status. Missing results are incomplete. On timeout, stop only the owned tree, preserve partial output and report idle expiry separately from a hard deadline. If the caller cannot monitor activity, report that gap before launch rather than imposing a wall-clock cutoff.

The caller must enforce a configured deadline on the exact owned process group/tree and stop its descendants on expiry or cancellation. An output-yield interval is not a job deadline. Do not promise detached lifetime or automatic continuation without a tested owner-specific callback. When no safe lifetime mechanism exists, report the limitation rather than inventing one.

Check saved session ID and terminal state before resuming. Reapply mode, tools, model, effort, and configuration. Preserve normal history for recovery. If configuration changes during an assignment, do not silently broaden the saved session's permissions. Preserve partial work and stop on auth, billing, quota, rate-limit, and exact-model errors, except for the invoked router's preauthorized Fable usage-cap fallback. Follow its trigger, terminal-run, neutral-review, diversity, and disclosure rules. Standalone companion calls have no automatic fallback.

Validate returned model metadata instead of self-identification. Effective effort and context limits may not be observable. This initial plan generator does not enable Ultracode or auto-refresh benchmarks.

References: [Claude CLI](https://code.claude.com/docs/en/cli-reference), [subagents](https://code.claude.com/docs/en/sub-agents), [permission modes](https://code.claude.com/docs/en/permission-modes).
