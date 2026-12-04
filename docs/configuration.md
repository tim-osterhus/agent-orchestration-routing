# Configuration and installation

Python 3.10+ is required for offline inspection. Dispatch requires the selected host, native subagent support, and an already authorized CLI account. No API key is required by these scripts because they never call a model.

## Install only what you use

Retain this checkout as the canonical source. Expose `skills/agent-orch-router` and optionally `skills/claude-delegation` through your host's skill installation mechanism. Codex discovers user skills under `~/.agents/skills`; Claude Code supports `.claude/skills` for project-local skills. Use directory links to the source folders where supported. On Windows, use a directory junction or the host's installer rather than copying only a link file.

Ordinary native routing reads `agent-orch-router/SKILL.md`, its shared dispatch reference, and one selected `modes/*.md` file. Provider references load only for selected providers. Copying that skill folder intact supports this path. Keep the full checkout for optional configuration, offline scripts, controller adapters, or the Claude companion, whose external tooling uses shared files. Do not overwrite an existing installation without reviewing it. This package does not install itself or modify global settings.

For Claude Code, invoke the router explicitly and do not add it to always-loaded instructions. This package does not silently create Claude-specific frontmatter or preload the skill. Set `disable-model-invocation: true` in a host-specific installed copy if automatic Claude invocation must be technically disabled. The Claude Code plugin below is such a copy. Codex's `agents/openai.yaml` already keeps both skills explicit-only.

## Claude Code plugin

The `agent-orch` plugin packages the router for Claude Code with one pinned agent per Codex and Claude catalog profile. It needs Node.js 18.18 or later and a signed-in `codex` CLI. Install it once for all projects:

```sh
claude plugin marketplace add tim-osterhus/agent-orchestration-routing
claude plugin install agent-orch@agent-orchestration-routing
```

Invoke it explicitly with `/agent-orch:agent-orch-router` and select design `claude-plugin`. The plugin's router copy sets `disable-model-invocation: true`. Claude Delegation and other skills in this checkout are not part of the plugin.

Codex profile agents are Haiku relays for the vendored Codex companion runtime. For provenance, see `runtime/codex/VENDORED.md` inside the plugin. Each assignment starts or resumes a persistent app-server thread with your existing Codex login. The relay supports full access, workspace write, and read-only via `codex.sandbox_by_role`. It requires `approval_policy: never` and verifies the returned policy before starting the turn. Claude profile agents pin the exact model and effort and inherit the parent session's permissions. [Claude Code ignores `permissionMode` in plugin agents](https://code.claude.com/docs/en/sub-agents#plugin-subagents). HK's `autoCompactWindow` remains a soft target.

Each relay runs one single-line command, `node "<plugin-root>/runtime/codex/scripts/codex-companion.mjs" task --detach …`, with the work order in a file outside the project. A detached worker runs the Codex turn. The command returns within about 100 seconds, under Claude Code's 2-minute default Bash timeout, or after 30 seconds once Codex reports new activity. The relay repeats it until Codex finishes, so the relay stays active with an accurate elapsed time. The plugin's `settings.json` also supplies a `subagentStatusLine` command. In a trusted workspace in the terminal UI, it rewrites each running Codex relay's agent row about every 5 seconds with Codex's current action, Codex token total, and elapsed time. A user or managed `subagentStatusLine` setting takes precedence, and only one plugin can supply one. A single call that outlived the timeout would be moved to the background, and the relay would look finished while Codex was still working. The worker writes the task's JSON result, including Codex token totals, beside the work order as `<work order file>.result.json`, so the controller does not rely on the relay repeating it. Permission prompts from background relays appear in the main session with the relay's name. To skip them, allow the command in your Claude Code settings, for example `Bash(node *codex-companion.mjs" task *)`; the quote is part of the command text. That rule matched the relay command in tests with Claude Code 2.1.322. If a later version warns about the leading wildcard, confirm the rule with one test dispatch. It also matches the official Codex plugin's helper, which uses the same command form. Both plugins can be installed together; this one keeps its own state directory and environment names.

After editing the router skill, `docs/`, `config/`, or `scripts/bundle.py`, check the generated plugin copy:

```sh
python3 scripts/bundle.py plugin --check
```

Regenerate it with the same `plugin` action without `--check`. Generation copies tracked and untracked-unignored files only, so ignored local material such as `config/local.json` never enters the plugin. To try local changes without installing, start Claude Code with `claude --plugin-dir plugins/agent-orch`.

## Editable controls

`config/routing.json` is the canonical registry for the offline inspector, external CLI plans, and generated Markdown tables. Its bundled catalog and pools match the router's Markdown tables. Edit the registry, regenerate its table blocks, and run the tests. Do not edit generated tables manually. Custom configurations need only be loaded when selected.

| Field | Effect |
| --- | --- |
| `controller_design` | Chooses `codex-first` or `claude-first` routing labels. It does not change the current app/model. |
| `catalogs` | Disjoint frontier, specialist, conditional, and compatibility groups. Catalog presence does not authorize dispatch. |
| `slots`, `bindings` | Stable job descriptions and mode-specific exact-profile assignments. Eligibility remains on the pool entry. |
| `adapters` | Availability by exact `provider:access_mode` route. A known adapter does not establish current account access, tools, or permissions. |
| `profiles` | One master catalog of exact model, provider, effort, target tier, soft context target, and descriptions. Aliases use `alias_of`. |
| `default_variant`, `variants` | Custom variants may add pools independently of host design. |
| `modes` | Shared mode pools and custom/preset pools. Entries define role, lifecycle, review, and fallback eligibility. |
| `selection.bias` | Low/default/high selection preference. It never changes model effort or sorts unknown benchmark values. |
| `execution_style` | Pure orchestration or supporting delegation. |
| `max_parallel_workers` | Optional positive assignment-wide worker ceiling across descendants. Null or omitted adds no router ceiling. |
| `max_external_sessions_per_assignment` | Optional positive active external-session ceiling across descendants and providers. Null or omitted adds no router ceiling. |
| `claude.modes` | Tools, permission mode, timeout, turn cap, and optional worker policy. |
| `codex` | Sandbox by task role, approval policy, explicit bypass, and optional timeout. |

Keep your edits in an ignored `config/local.json` and pass `--overlay config/local.json`, or pass a complete replacement with `--config`. Recursive object merge preserves unspecified fields. Arrays replace rather than append. Later presets/overlays win. Presets load before overlays, so local policy can narrow a preset. Validate the final merged configuration.

Bundled concurrency caps are null. Actual runtime, provider, project, and explicit assignment limits still apply. Existing positive numeric overlays remain assignment-wide ceilings. Idle persistent threads consume no active-session capacity. Claude helpers may delegate within selected permissions, tools, pool, role, and ownership. This does not enable disabled Orchestration, change permission defaults, or authorize nested Codex controllers.

All built-in mode pools are shared. If you define custom variants, top-level mode pools take precedence. Variant selection does not change controller design, permissions, or bias.

The modes use one shared catalog. The [router entrypoint](../skills/agent-orch-router/SKILL.md) links the common dispatch contract and each mode's pool, task-fit guidance, workflow, and acceptance rules. Native routing does not require reading JSON. Pool sizes are bundled choices, not hard limits on custom configuration.

[UI-Pro](../skills/agent-orch-router/modes/ui-pro.md) uses SX/OX/MFX for same-build review. GNH replaces MFX when its route is unavailable or on explicit selection. AL captures and checks interaction. The inspector can see configured adapter routes but cannot detect live account or tool failure.

[3D](../skills/agent-orch-router/modes/3d.md) shares one workflow across Browser and Complex without selecting a controller model. Use `--mode browser-3d` or `--mode complex-3d` in the inspector. GNH is first for suitable authoring with verified tools. Select GNX explicitly for implementation or diagnosis that warrants escalation.

[Swarm](../skills/agent-orch-router/modes/swarm.md) uses Antigravity's native `/swarm`. Inspect the fixed GNX coordinator with `--mode swarm --role planning`. SH and OH are explicit review seats for Gemini Gauntlet Thorough only. GNX selects the Neon worker pairs and efforts at runtime; the inspector does not launch or size the swarm.

Balanced uses FM for difficult implementation. FH can reason, implement, or review in Performance. FX/FMAX remain on-call. No Fable profile appears in the Opus/Haiku preset.

The [Fable usage-cap policy](../skills/agent-orch-router/references/fable-prompting.md#automatic-usage-cap-fallback) preauthorizes FM→OH, FH→OX, FX→OMAX, and FMAX→OMAX only after explicit provider usage exhaustion. Pool catalogs remain unchanged. Coordinators apply the trigger, terminal-run, neutral-review, diversity, and disclosure rules. The mapped Opus profile continues the original authorized Fable role/lifecycle, overriding its normal eligibility fences without expanding authority or capabilities. Offline tools neither detect exhaustion nor execute retries. Record mapped role/lifecycle exceptions with `--role-override` even in-pool. Add `--allow-out-of-pool` when needed, retaining the original role and selected Claude workflow.

[Frontier Research](../skills/agent-orch-router/modes/frontier-research.md) uses AMAX to propose, GNX for a competing explanation, FH to challenge evidence, SX to build a probe, and GNH for named escalation. OX replaces FH only on qualifying Fable usage exhaustion.

[Council](../skills/agent-orch-router/modes/council.md) requires SMAX, OX, and GNX.

[Council Max](../skills/agent-orch-router/modes/council-max.md) adds FH and AX, plus MFX if available. Each appointed member must endorse the same final version.

`resolve` returns exact external-provider labels with adapter-required metadata. Bundled launch plans reject providers other than Codex and Claude. Use a separately verified adapter and verify its effective permissions. The shared default requests maximum supported access but does not override provider limits or user settings.

The existing `muse:muse_code_subscription` adapter route supports MFH in Balanced and MFX in Council Max and UI-Pro. Its known route does not verify the current account or model entitlement. Perform the selected mode's dispatch preflight. `muse:public_api_standard` remains unavailable by default, so Code availability cannot enable EX or other Muse API profiles. Provider-wide flags do not override an explicit access route.

Bundled Codex profiles target Standard tier without enforcing it. Launch plans do not set a tier and may inherit runtime settings. Verify and report the effective or inherited tier, or disclose unavailable verification. Do not change global speed settings.

`bulk`, `fast`, and `tokenburn` are retired modes, not aliases. Select `efficient`, `performance`, or `balanced` explicitly, or select the relevant provider burn mode. Retired Fast codes (`LF`, `SF`, `SMF`, `SHF`, `SXF`, `ALF`, `AMF`, `AHF`, `AXF`, `AUF`) fail with migration guidance. Their remaining Standard counterparts retain model and effort. `AU` is no longer bundled. Its exact runtime compatibility was not established, and lookup fails without substitution.

`CMAX` is retired. Select `SNX` for XHigh or `SNMAX` for the newly verified Max configuration explicitly. Remove retired entries from complete configs and overlays before validation.

## Bindings and generated instructions

Pool entries name a stable `slot` and retain their own role/lifecycle fences. `bindings.VARIANT.MODE.SLOT` selects its exact profile. Shared modes use `bindings.shared.MODE.SLOT`. Two slots may bind to one model without merging their eligibility. Legacy explicit `{profile: CODE}` pools still work, including presets and top-level overrides.

For example, this local overlay rebinds only Balanced's general implementation slot:

```json
{"bindings": {"shared": {"balanced": {"general": "SX"}}}}
```

An exact `--profile SM` request still means Sol Medium, not the rebound slot. Use `--slot standard` to follow the active binding. Pool and role exceptions remain explicit. Slot bindings never modify permission profiles.

If several slots bind to the requested exact profile, an explicit profile request uses the first role/lifecycle-eligible slot. It produces one launch target and does not merge authority flags from other slots. Select a named slot when its specific job matters. Automatic inspection keeps separate slot identities.

Render from the same merged configuration used by the inspector:

```sh
python3 scripts/render_docs.py --overlay config/local.json
python3 scripts/render_docs.py --overlay config/local.json --check
```

The renderer replaces only marked table blocks, not workflow prose. `--skill-root` targets an installed or temporary skill folder. `--root` controls preset lookup. An explicit `--config` is the only registry read when supplied. Render-only private registries can use the renderer API without adopting public runtime settings.

Run `--check` with the selected overlay for local drift checks. Run it without overlays for committed defaults. Rendering never calls a provider or validates account access. A private runtime must supply its private registry instead of loading public JSON.

## Approvals are a separate choice

Invoke the router with its full-access defaults only in trusted workspaces. For routed work, Codex requests `danger-full-access` with approvals set to `never`, and Claude requests full tools with `bypassPermissions`. This applies to review tools as well as authoring. A review work order still grants no write authority. Native workers may inherit stricter host or managed settings. Claude Code subagents can run in bypass only when the parent session does. Select the intended host permissions before dispatch.

Model routing is opinionated. Permissions are not tied to a model or hard-locked to a task role. For each Claude mode, configure `permission_mode`, `permission_prompts`, `tools`, `allowed_tools`, `disallowed_tools`, `restricted`, `suppress_mcp`, and `no_chrome`. Consultation also configures its reviewer tools, model, prompt, and requested permission mode. Empty tool lists disable task tools. `default` means the native tool pool, not approval for every action.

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

Codex separately configures `sandbox_by_role`, `approval_policy`, `bypass_approvals_and_sandbox`, and `timeout_seconds`. The separate bypass switch overrides both Codex settings in an external launch plan and still needs explicit authorization. Claude Orchestration likewise remains opt-in. No route retries with broader permissions after a denial. For narrower plugin Codex settings, regenerate and load the plugin with your overlay. For native Claude workers, use a parent session with the intended permissions. A planner-only override cannot change a loaded agent or its parent.

## Examples

```sh
python3 scripts/bundle.py validate
python3 scripts/bundle.py resolve --mode efficient --role research
python3 scripts/bundle.py resolve --mode balanced --slot browser --role browser
python3 scripts/bundle.py resolve --mode balanced --profile MFH --role qa --final-review
python3 scripts/bundle.py resolve --mode council-max --role planning
python3 scripts/bundle.py resolve --mode balanced --profile OH --role qa
python3 scripts/bundle.py resolve --mode balanced --profile SM --role implementation --design claude-first
python3 scripts/bundle.py resolve --design claude-first --mode balanced --profile OH --role implementation --bias high
python3 scripts/bundle.py resolve --mode codex-burn --role browser --burn-account codex-work --burn-endpoint "next account reset"
python3 scripts/bundle.py resolve --mode claude-burn --profile HMAX --design claude-first --burn-account claude-work --burn-endpoint "authorized queue exhausted"
python3 scripts/bundle.py resolve --mode codex-burn --profile OH --role qa --allow-out-of-pool --role-override --burn-account codex-work --burn-endpoint "next account reset"
python3 scripts/bundle.py validate --preset opus-haiku
python3 scripts/bundle.py resolve --preset opus-haiku --mode opus-haiku --profile OH --role implementation --claude-mode orchestration
```

`resolve` returns eligible candidates, not a dispatch or suitability decision. External adapters need live preflight. Specialists take precedence for their roles. Unknown or ineligible requests fail without silent substitution. For UI-Pro final QA, the inspector includes GNH automatically only if the configured MFX adapter is unavailable; after a live Muse failure, select GNH explicitly with `--final-review`.

An explicit out-of-pool profile requires both `--allow-out-of-pool` and `--role-override`. The active pool has no entry defining that profile's role/lifecycle eligibility. The second flag acknowledges this unspecified eligibility, not a global model restriction inferred from another mode.

An in-pool role/lifecycle exception requires only `--role-override` with an explicit profile. These switches record an exception. They do not obtain user authorization or expand task scope. Use them only for the user's explicit request.

`codex-burn`, `claude-burn`, and `gemini-burn` require explicit `--mode`, a non-secret `--burn-account`, and `--burn-endpoint`. The mode identifies the worker provider, not the parent host. Before launch, establish the intended account, reset/deadline or queue endpoint, and authorized backlog/scope from available instructions or evidence. Ask only for missing required inputs. Preserve the prior mode and restore it at the endpoint or queue end. Do not invent work to consume allowance.

The offline inspector records these identifiers but cannot verify account access or resets. It never reads quotas, pools accounts, or changes authentication.

Burn pools stay provider-specific. Automatic burn choices use only the selected provider. General-purpose Opus entries permit implementation. Native bounded Haiku workers are available under Claude-first without enabling Orchestration. Unknown remaining allowance stays unknown. No numeric quota prerequisite or tracking infrastructure is imposed. Never switch authentication or enable paid extra usage automatically.

Existing out-of-pool and role/lifecycle override controls remain available for explicit user-authorized exceptions. The inspector marks cross-provider exceptions. These exceptions do not consume the selected provider's allowance. Verify their own account route separately.

## Claude plans and the optional preset

Use an actual self-contained task file and existing workspace. For example, if a task packet has been saved as `task.txt` at this checkout's root:

```sh
python3 scripts/bundle.py claude-plan --profile OH --role qa --cwd . --prompt-file task.txt --artifacts .runs/review
python3 scripts/bundle.py claude-plan --profile OH --role implementation --cwd . --prompt-file task.txt --artifacts .runs/implementation
python3 scripts/bundle.py claude-plan --direct --role implementation --cwd . --prompt-file task.txt --artifacts .runs/implementation
python3 scripts/bundle.py claude-plan --preset opus-haiku --mode opus-haiku --profile OH --role implementation --claude-mode orchestration --cwd . --prompt-file task.txt --artifacts .runs/team
```

The optional preset defaults to permission bypass and full tools. Its approvals and tools can be overridden like any other mode. Loading it does not launch or authorize an assignment. The controller must obtain an explicit request for orchestration, and bypass needs assignment-level authorization when selected. The preset defaults to Opus 5.5 High with Haiku 5.5 XHigh workers; change these fields if your account supports other exact models.

Consultation and Implementation default to 60 minutes with no turn limit. Orchestration defaults to no timeout and no turn limit. `null` is deliberate, not a missing value. A plan's timeout is metadata: the caller must enforce a non-null deadline across its owned process tree. Actual execution limits and account errors still apply. Resumes share the original assignment deadline if one exists.

Balanced permits general-purpose Opus implementation and independent review under either variant's eligible bindings. An author needs fresh independent acceptance, not a provider-based implementation exception. Standalone `--direct` calls have no router pool. They use the companion's configured default model and the user's assigned role, not an exception to an active router. Do not add `--direct` to evade restrictions while the router remains active.

CLI plans apply only to external routes. A native dispatch label now fails launch planning instead of producing a second CLI controller. Use the host's native worker controls. `--design` must describe the actual controller host, not serve as a way to evade this check.

## Checks and publication

```sh
python3 scripts/render_docs.py --check
python3 -m unittest tests.test_bundle tests.test_router_documents tests.test_slots_and_generation -v
```

The tests are offline and spend no model usage. Launch plans do not prove model access, effective effort, Standard tier enforcement, timeout cleanup, or successful cross-provider execution. Report requested versus observed or inherited tier without changing global speed settings. Disclose unavailable tier controls or verification. Run bounded, authorized live tests before making execution claims publicly. This bundle is available under the [MIT License](../LICENSE).
