# Local Antigravity CLI

Read for GHM, GNM, GNH, or GNX. Default to standalone `agy` on the existing Google subscription, not the Gemini API, a relay, Orchestrator (Neon), or `/swarm`. For optional editor integration, see [3D authoring](#3d-authoring).

| Alias | Exact `agy --model` ID | Effort |
| --- | --- | --- |
| GHM | `gemini-4-hydrogen-medium` | Medium |
| GNM | `gemini-4-neon-medium` | Medium |
| GNH | `gemini-4-neon-high` | High |
| GNX | `gemini-4-neon-xhigh` | XHigh |

Check `agy --version`, `agy --help`, and `agy models` in the intended workspace and login context. A listed model does not prove live entitlement. Check for API key, ADC, endpoint, or billing overrides without printing credentials. Stop on route ambiguity, access failure, or quota exhaustion. Do not switch accounts, enable billing, or substitute models.

Use a fresh session. Pass the exact scope, allowed inputs, and required evidence. Research and review do not authorize edits. Verify loaded context and memory before claiming independent review.

Run from the authorized workspace and store prompts and results privately. Set `agy_model` to the exact ID. The following is a scoped example, not a bundled planner or permission requirement. Use `agy_mode=plan` for UI-Pro and as the normal review default. Plan and sandbox do not guarantee read-only tools. For authorized implementation, `agy_mode=accept-edits` is an example with scoped ownership and required checks. Honor the selected controls. Do not widen permissions after a denial.

```sh
jq -cn --rawfile prompt "$run_dir/prompt.txt" '{event:"user",message:{content:$prompt}}' |
  agy --model "$agy_model" --mode "$agy_mode" --sandbox \
    --input-format stream-json --output-format stream-json \
    > "$run_dir/result.jsonl" 2> "$run_dir/stderr.log"
```

Do not disable slash command expansion when relying on plan mode. Start the prompt with a plain-text work-order header, not a slash command.

Check the process exit, reported model selection, terminal result, and conversation ID. Verify material claims against local evidence and inspect any tool actions. Disclose missing route metadata. For continuity, resume only the recorded conversation. Never resume an earlier conversation for independent review.

## 3D authoring

Verify the exact model, effort, subscription route, and tools on the intended authoring host. Prove a disposable edit, save, reopen, and playback or target import before relying on a new route. Screenshot access does not prove authoring or runtime access. Report missing tools before selecting another eligible profile. Do not silently substitute after dispatch.

For Unreal, the [Assistant panel's Custom ACP option](https://dev.epicgames.com/documentation/unreal-engine/run-external-ai-agents-in-the-unreal-assistant-panel-in-unreal-engine) can pair with [Antigravity ACP](https://antigravity.google/docs/ide/extensions/acp/) as a candidate route. Set the command to the installed `agy` and the arguments to `acp --process-per-session` for editor-configured HTTP MCP. ACP links the agent session to the panel. Unreal MCP exposes editor tools. Confirm both on the target installation and verify the cached Google login and selected model/effort. The bundle does not configure or certify this route.

[Google model selector](https://antigravity.google/docs/models) · [Headless CLI](https://antigravity.google/docs/cli/headless/)
