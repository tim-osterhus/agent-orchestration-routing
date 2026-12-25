# Configuration and installation

Python 3.10+ is required for offline inspection. Dispatch requires the selected host, native subagent support, and an already authorized CLI account. No API key is required by these scripts because they never call a model.

## Install only what you use

Retain this checkout as the canonical source. Expose `skills/agent-orch-router` and optionally `skills/claude-delegation` through your host's skill installation mechanism. Codex discovers user skills under `~/.agents/skills`; Claude Code supports `.claude/skills` for project-local skills. Use directory links to the source folders where supported. On Windows, use a directory junction or the host's installer rather than copying only a link file.

Ordinary native routing reads `agent-orch-router/SKILL.md`, shared dispatch, availability, and one selected `modes/*.md` file. Provider references load only for selected providers. Copying that skill folder intact supports this path. Keep the full checkout for optional configuration, offline scripts, controller adapters, or the Claude companion, whose external tooling uses shared files. Do not overwrite an existing installation without reviewing it. This package does not install itself or modify global settings.

For Claude Code, invoke the router explicitly and do not add it to always-loaded instructions. This package does not silently create Claude-specific frontmatter or preload the skill. Set `disable-model-invocation: true` in a host-specific installed copy if automatic Claude invocation must be technically disabled. The Claude Code plugin below is such a copy. Codex's `agents/openai.yaml` already keeps both skills explicit-only.

## Claude Code plugin

The `agent-orch` plugin packages the router for Claude Code with one pinned agent per Codex and Claude catalog profile. It needs Node.js 18.18 or later and a signed-in `codex` CLI. Install it once for all projects:

```sh
claude plugin marketplace add tim-osterhus/agent-orchestration-routing
claude plugin install agent-orch@agent-orchestration-routing
```

Invoke it explicitly with `/agent-orch:agent-orch-router` and select design `claude-plugin`. The plugin's router copy sets `disable-model-invocation: true`. Claude Delegation and other skills in this checkout are not part of the plugin.

Codex profile agents are Haiku relays for the vendored Codex companion runtime. For provenance, see `runtime/codex/VENDORED.md` inside the plugin. Each assignment starts or resumes a persistent app-server thread with your existing Codex login. The relay supports full access, workspace write, and read-only via `codex.sandbox_by_role`. It requires `approval_policy: never` and verifies the returned policy before starting the turn. Claude profile agents pin the exact model and effort and inherit the parent session's permissions. [Claude Code ignores `permissionMode` in plugin agents](https://code.claude.com/docs/en/sub-agents#plugin-subagents).

Each relay runs one single-line command, `node "<plugin-root>/runtime/codex/scripts/codex-companion.mjs" task --detach …`, with the work order in a file outside the project. A detached worker runs the Codex turn. The command returns within about 100 seconds, under Claude Code's 2-minute default Bash timeout, or after 30 seconds once Codex reports new activity. The relay repeats it until Codex finishes, so the relay stays active with an accurate elapsed time. The plugin's `settings.json` also supplies a `subagentStatusLine` command. In a trusted workspace in the terminal UI, it rewrites each running Codex relay's agent row about every 5 seconds with Codex's current action, Codex token total, and elapsed time. A user or managed `subagentStatusLine` setting takes precedence, and only one plugin can supply one. A single call that outlived the timeout would be moved to the background, and the relay would look finished while Codex was still working. The worker writes the task's JSON result, including Codex token totals, beside the work order as `<work order file>.result.json`, so the controller does not rely on the relay repeating it. Permission prompts from background relays appear in the main session with the relay's name. To skip them, allow the command in your Claude Code settings, for example `Bash(node *codex-companion.mjs" task *)`; the quote is part of the command text. That rule matched the relay command in tests with Claude Code 2.1.322. If a later version warns about the leading wildcard, confirm the rule with one test dispatch. It also matches the official Codex plugin's helper, which uses the same command form. Both plugins can be installed together; this one keeps its own state directory and environment names.

After editing the router skill, `docs/`, `config/`, or `scripts/bundle.py`, check the generated plugin copy:

```sh
python3 scripts/bundle.py plugin --check
```

Regenerate it with the same `plugin` action without `--check`. Generation copies tracked and untracked-unignored files only, so ignored local material such as `config/local.json` never enters the plugin. To try local changes without installing, start Claude Code with `claude --plugin-dir plugins/agent-orch`.

## Claude 5.6 migration

OM/OH/OX/OMAX and CSH/CSX/CSMAX now pin 5.6; CSM is Sonnet Medium. Haiku remains 5.5. Update saved job reorders to match the new triples before use (Balanced Expert Builder now uses OM instead of OH; Performance Debugger, Reviewer and Architect also have new choices). Exact old pins are not fallback routes. Regenerate or reinstall the plugin and reload agents after updating. Verify support in each harness.

## v0.2.0 migration

- Replace `L` with `LMAX`. `LM` is Luna Medium. Use `CSH`, `CSX`, `CSMAX` instead of `CNH` (also retired: `SNH`), `SNX`, `SNMAX`. The special 100K `HK` agent is gone. `HM` means Haiku XHigh without that target.
- `GHM` now selects **Gemini Helium Medium**. Review saved requests and local overrides before upgrading. Hydrogen is no longer routed.
- Efficient, Balanced, Performance and UI-Pro now use named jobs instead of fixed slots. Update saved selectors, for example `--job "Browser Operator"` instead of `--slot browser`. UI-Pro no longer mandates a panel. Fleet is available under either host. Both 3D workflows and the opt-in Opus/Haiku preset remain.
- Remove duplicate installations after backing up local customizations. Reload the plugin or open a fresh session. Do not combine old agent definitions with the new catalog.

## One checkout, personal preferences

For local development, link both hosts to **one** trusted checkout instead of installing the marketplace copy as well. From its root, with unused destinations on macOS or Linux:

```sh
mkdir -p ~/.agents/skills ~/.claude/skills ~/.config/agent-orch-router
ln -s "$PWD/skills/agent-orch-router" ~/.agents/skills/agent-orch-router
ln -s "$PWD/plugins/agent-orch" ~/.claude/skills/agent-orch
```

When reading relative links from an installation, resolve the link target before walking up to sibling folders. Both hosts look for `~/.config/agent-orch-router/preferences.json` when the router is invoked. No file is required. Start with `config/preferences.example.json` or this partial example:

```json
{
  "funding": {"claude-code": "reserve"},
  "role_modes": {"balanced": {"Builder": ["GNH", "SH", "OM"]}},
  "disabled_profiles": ["MFX"]
}
```

A job override can only reorder the same three codes. Funding values are `preferred`, `reserve`, or `disabled`. The optional Antigravity Claude route is disabled by default. Enabling it does not grant a new account or authorize a different model. See [availability](../skills/agent-orch-router/references/availability.md). Never store credentials here. Optional `local` keys: absolute paths `agy`, `muse`, and `claude_delegation` (skill directory), and `claude_mode` for a compatible external companion. These are host instructions. When a local external Claude recipe is selected, the inspector identifies it and refuses to generate a conflicting launch plan. It never executes local paths.

Recheck old Balanced reorders against the [current role table](../skills/agent-orch-router/modes/balanced.md). Remove obsolete rows to inherit the defaults.

## Editable controls

`execution_style` defaults to `adaptive`: supporting for small, bounded work, pure orchestration otherwise. Explicit `supporting` and `pure-orchestration` remain valid. The controller applies [usage and scope rules](../skills/agent-orch-router/references/dispatch.md); the inspector reports policy, not metered usage or live availability.

| Source | Owns |
| --- | --- |
| `config/models.json` | Profiles, exact IDs, efforts and catalog membership |
| `config/roles.json` | Job descriptions, ordered choices, exceptions and specialized pools/slot bindings |
| `config/routing.json` | Host designs, launch settings, adapters, limits and selection bias |
| `config/preferences.example.json` | Portable funding defaults; never put personal data here |

`--job` selects a row; `--role` is its transport function. Without a job, specify a transport role to inspect its default job. The output lists eligible alternatives in order, not simultaneous assignments. Exact `--profile` pins never use a different code. `--author-provider` prioritizes other providers for ordinary review. [Thorough](../skills/agent-orch-router/references/thorough.md) coverage, eligibility, and final acceptance still belong to the controller. `--slot` selects a specialized binding.

CLI inspection is deterministic: pass `--preferences ~/.config/agent-orch-router/preferences.json` explicitly to inspect personal ordering. Omit it for shared defaults. The inspector does not read live quota, run handoffs or enforce review independence. Separate advanced options: `--config` supplies a v2 registry, `--preset` applies named settings, `--overlay` merges trusted configuration in order (arrays replace). These options do not change an installed host.

## Bindings and generated instructions

Edit canonical files, not the plugin mirror. After changing models, bindings, references or launch settings, run:

```sh
python3 scripts/bundle.py validate
python3 scripts/render_docs.py
python3 scripts/bundle.py plugin
python3 scripts/render_docs.py --check
python3 scripts/bundle.py plugin --check
```

Generation replaces marked tables, pinned agents and mirrored files, leaving the relay runtime intact. Never render a personal overlay into the checkout. Personal preferences do not need regeneration. Verify actual tools, loaded pins and account access after reload.

## Approvals are a separate choice

Invoke the router with its full-access defaults only in trusted workspaces. For routed work, Codex requests `danger-full-access` with approvals set to `never`, and Claude requests full tools with `bypassPermissions`. This applies to review tools as well as authoring. A review work order still grants no write authority. Native workers may inherit stricter host or managed settings. Claude Code subagents can run in bypass only when the parent session does. Select the intended host permissions before dispatch.

Model routing is opinionated. Permissions are not tied to a model or hard-locked to a task role. For each Claude mode, configure `permission_mode`, `permission_prompts`, `tools`, `allowed_tools`, `disallowed_tools`, `restricted`, `suppress_mcp`, `no_chrome`, and optional `lean_jobs`. `lean_jobs` names jobs launched without skills, MCP servers or Chrome, whose listings otherwise repeat on every request. The default for Implementation and Orchestration is `["Reviewer"]`; set `[]` in an overlay to load everything. `claude-plan --lean` or `--no-lean` decides for one launch, for example a Builder whose packet needs only files and commands. Consultation also configures its reviewer tools, model, prompt, and requested permission mode. Empty tool lists disable task tools. `default` means the native tool pool, not approval for every action.

For example, an overlay can enable authorized test execution in Consultation while retaining the review task:

```json
{
  "claude": {
    "modes": {
      "consultation": {
        "permission_mode": "auto",
        "tools": ["Read", "Glob", "Grep", "Bash"],
        "allowed_tools": ["Read", "Glob", "Grep", "Agent(review-worker)", "Bash(python -m pytest *)"],
        "reviewer": {"tools": ["Read", "Glob", "Grep", "Bash"]}
      }
    }
  }
}
```

Available tools and approval rules are separate. Bash-enabled tests can write generated files, so they are not strictly read-only. The task packet must state authorized checks and outputs. Full parent tools can also expose additional native agent types; verify the effective tool pool instead of assuming that reviewer definitions constrain every spawn.

Claude's parent auto/acceptEdits/bypass mode can override a child's requested permission mode. Native tool filters and managed policy still apply. `permission_prompts: host` needs a real host responder. The validator rejects native contradictions, such as restricted mode plus bypass. It does not ban a supported permission mode just because the workflow is called Consultation or Implementation.

Codex separately configures `sandbox_by_role`, `approval_policy`, `bypass_approvals_and_sandbox`, and `timeout_seconds`. The separate bypass switch overrides both Codex settings in an external launch plan and still needs explicit authorization. Claude Orchestration likewise remains opt-in. No route retries with broader permissions after a denial. For a narrower Codex relay, specify `Access: read-only` or `Access: workspace-write` within the generated ceiling. For native Claude workers, use a parent session with the intended permissions. A planner-only override cannot change a loaded agent or its parent.

## Examples

```sh
python3 scripts/bundle.py validate
python3 scripts/bundle.py resolve --mode efficient --role research
python3 scripts/bundle.py resolve --mode balanced --job "Browser Operator"
python3 scripts/bundle.py resolve --mode ui-pro --profile MFH --role qa --final-review
python3 scripts/bundle.py resolve --mode council-fast --role planning
python3 scripts/bundle.py resolve --mode council-max --role planning
python3 scripts/bundle.py resolve --mode balanced --profile OM --role qa
python3 scripts/bundle.py resolve --mode balanced --profile AM --role implementation --design claude-first
python3 scripts/bundle.py resolve --design claude-first --mode balanced --profile OM --role implementation --bias high
python3 scripts/bundle.py resolve --mode codex-burn --role browser --burn-account codex-work --burn-endpoint "next account reset"
python3 scripts/bundle.py resolve --mode claude-burn --profile HMAX --design claude-first --burn-account claude-work --burn-endpoint "authorized queue exhausted"
python3 scripts/bundle.py resolve --mode codex-burn --profile OH --role qa --allow-out-of-pool --role-override --burn-account codex-work --burn-endpoint "next account reset"
python3 scripts/bundle.py validate --preset opus-haiku
python3 scripts/bundle.py resolve --preset opus-haiku --mode opus-haiku --profile OH --role implementation --claude-mode orchestration
```

`resolve` returns eligible candidates, not a dispatch or suitability decision. External adapters need live preflight. Specialists take precedence for their roles. Unknown or ineligible requests fail without silent substitution. Muse is optional in UI-Pro.

An explicit out-of-pool profile requires both `--allow-out-of-pool` and `--role-override`. The active pool has no entry defining that profile's role/lifecycle eligibility. The second flag acknowledges this unspecified eligibility, not a global model restriction inferred from another mode.

An in-pool role/lifecycle exception requires only `--role-override` with an explicit profile. These switches record an exception. They do not obtain user authorization or expand task scope. Use them only for the user's explicit request.

`codex-burn`, `claude-burn`, and `gemini-burn` require explicit `--mode`, a non-secret `--burn-account`, and `--burn-endpoint`. The mode identifies the worker provider, not the parent host. Before launch, establish the intended account, reset/deadline or queue endpoint, and authorized backlog/scope from available instructions or evidence. Ask only for missing required inputs. Preserve the prior mode and restore it at the endpoint or queue end. Do not invent work to consume allowance.

The offline inspector records these identifiers but cannot verify account access or resets. It never reads quotas, pools accounts, or changes authentication.

Burn pools stay provider-specific. Automatic burn choices use only the selected provider. General-purpose Opus entries permit implementation. Native bounded Haiku workers are available under Claude-first without enabling Orchestration. Unknown remaining allowance stays unknown. No numeric quota prerequisite or tracking infrastructure is imposed. Never switch authentication or enable paid extra usage automatically.

Existing out-of-pool and role/lifecycle override controls remain available for explicit user-authorized exceptions. The inspector marks cross-provider exceptions. These exceptions do not consume the selected provider's allowance. Verify their own account route separately.

## Claude plans and the optional preset

Use an actual self-contained task file and existing workspace. Keep the packet and results in a private folder outside that workspace, so a reviewer does not come across earlier verdicts. Full tools can still read that folder, so do not name it in the packet. For example, with a packet saved as `$run_dir/task.txt`:

```sh
run_dir=~/.local/state/agent-orch/my-task
python3 scripts/bundle.py claude-plan --profile OM --role qa --cwd . --prompt-file "$run_dir/task.txt" --artifacts "$run_dir/review"
python3 scripts/bundle.py claude-plan --profile OM --role implementation --cwd . --prompt-file "$run_dir/task.txt" --artifacts "$run_dir/implementation"
python3 scripts/bundle.py claude-plan --direct --role implementation --cwd . --prompt-file "$run_dir/task.txt" --artifacts "$run_dir/implementation"
python3 scripts/bundle.py claude-plan --mode balanced --profile OM --role implementation --claude-mode orchestration --cwd . --prompt-file "$run_dir/task.txt" --artifacts "$run_dir/adaptive"
python3 scripts/bundle.py claude-plan --preset opus-haiku --mode opus-haiku --profile OH --role implementation --claude-mode orchestration --cwd . --prompt-file "$run_dir/task.txt" --artifacts "$run_dir/team"
```

Choose `--claude-mode orchestration` explicitly for any eligible Claude profile. It uses auto permissions by default. The controller can work alone or choose native subagents and efforts within the assignment's scope and pool. The optional `opus-haiku` preset instead restricts controllers to OH/OX and configures Haiku XHigh workers, full tools and permission bypass. Bypass needs assignment-level authorization.

Implementation has no default elapsed-time cap. Its `idle_timeout_seconds` defaults to 3600: monitor the streamed `events.jsonl`, reset only on actual progress, and extract the terminal event into `result.json`. Consultation defaults to 3600 seconds total. Orchestration defaults to neither timeout. All three omit turn limits by default. The inspector does not run processes: the caller enforces inactivity and any explicit `timeout_seconds` deadline, whichever expires first, across the owned tree and resumes.

Balanced permits general-purpose Opus implementation and independent review in eligible jobs. An author needs fresh independent acceptance, not a provider-based implementation exception. Standalone `--direct` calls have no router pool. They use the companion's configured default model and the user's assigned role, not an exception to an active router. Do not add `--direct` to evade restrictions while the router remains active.

CLI plans apply only to external routes. A native dispatch label now fails launch planning instead of producing a second CLI controller. Use the host's native worker controls. `--design` must describe the actual controller host, not serve as a way to evade this check.

## Checks and publication

```sh
python3 scripts/render_docs.py --check
python3 -B -m unittest tests.test_bundle tests.test_router_documents tests.test_slots_and_generation tests.test_plugin tests.test_preferences -v
```

The tests are offline and spend no model usage. Launch plans do not prove model access, effective effort, Standard tier enforcement, timeout cleanup, or successful cross-provider execution. Report requested versus observed or inherited tier without changing global speed settings. Disclose unavailable tier controls or verification. Run bounded, authorized live tests before making execution claims publicly. This bundle is available under the [MIT License](../LICENSE).
