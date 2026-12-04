# Local Antigravity CLI

Read for GHM, GNM, GNH, or GNX. Default to standalone `agy` on the existing Google subscription, not the Gemini API, a relay, or Orchestrator (Neon). Use native `/swarm` only for explicit [Swarm mode](../modes/swarm.md) via its [launch reference](antigravity-swarm.md). For optional editor integration, see [3D authoring](#3d-authoring).

| Alias | Exact `agy --model` ID | Effort |
| --- | --- | --- |
| GHM | `gemini-4-hydrogen-medium` | Medium |
| GNM | `gemini-4-neon-medium` | Medium |
| GNH | `gemini-4-neon-high` | High |
| GNX | `gemini-4-neon-xhigh` | XHigh |

Check `agy --version`, `agy --help`, and `agy models` in the intended workspace and login context. A listed model does not prove live entitlement. Check for API key, ADC, endpoint, or billing overrides without printing credentials. Stop on route ambiguity, access failure, or quota exhaustion. Do not switch accounts, enable billing, or substitute models.

Use a fresh session. Pass the exact scope, allowed inputs, and required evidence. Research and review do not authorize edits. Verify loaded context and memory before claiming independent review.

Run from the authorized trusted workspace and store prompts and results privately. Set `agy_model` to the exact ID. Apply full access for the assignment unless narrower settings apply. These controls are session-only. Do not change global settings or widen permissions after a denial.

```sh
jq -cn --rawfile prompt "$run_dir/prompt.txt" '{event:"user",message:{content:$prompt}}' |
  agy --model "$agy_model" --dangerously-skip-permissions \
    --settings '{"agentMode":"","enableTerminalSandbox":false,"allowNonWorkspaceAccess":true}' \
    --input-format stream-json --output-format stream-json \
    > "$run_dir/result.jsonl" 2> "$run_dir/stderr.log"
```

For narrower assignments, omit both full-access options and apply the selected controls. If using plan mode, leave slash command expansion enabled. For standalone work, start the prompt with a plain-text work-order header, not a slash command.

Check process exit, reported model and permission mode, terminal result, and conversation ID. Verify required tool access and material claims separately. For continuity, resume only the recorded conversation with the same controls. Never resume an earlier conversation for independent review.

## 3D authoring

Verify the exact model, effort, subscription route, and tools on the intended authoring host. Prove a disposable edit, save, reopen, and playback or target import before relying on a new route. Screenshot access does not prove authoring or runtime access. Report missing tools before selecting another eligible profile. Do not silently substitute after dispatch.

For Unreal, the [Assistant panel's Custom ACP option](https://dev.epicgames.com/documentation/unreal-engine/run-external-ai-agents-in-the-unreal-assistant-panel-in-unreal-engine) can pair with [Antigravity ACP](https://antigravity.google/docs/ide/extensions/acp/) as a candidate route. Set the command to the installed `agy` and the arguments to `acp --process-per-session` for editor-configured HTTP MCP. ACP links the agent session to the panel. Unreal MCP exposes editor tools. Confirm both on the target installation and verify the cached Google login and selected model/effort. The bundle does not configure or certify this route.

[Google model selector](https://antigravity.google/docs/models) · [Headless CLI](https://antigravity.google/docs/cli/headless/)
