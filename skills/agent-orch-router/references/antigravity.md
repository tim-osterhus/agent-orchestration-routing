# Local Antigravity CLI

Read for Helium or Neon. Use the verified `local.agy` executable when set. Use standalone `agy` on the existing Google subscription, not the Gemini API, a Claude relay, T3, or Orchestrator (Neon). Use native `/swarm` only for explicit [Swarm mode](../modes/swarm.md) or a separately authorized, bounded GNX [Fleet](../modes/fleet.md) packet. For 3D integration see [authoring](#3d-authoring). For swarm, follow the [launch reference](antigravity-swarm.md).

| Alias | Exact `agy --model` ID | Effort |
| --- | --- | --- |
| GHL | `gemini-helium-low` | Low |
| GHM | `gemini-helium-medium` | Medium |
| GHH | `gemini-helium-high` | High |
| GHX | `gemini-helium-xhigh` | XHigh |
| GNM | `gemini-4-neon-medium` | Medium |
| GNH | `gemini-4-neon-high` | High |
| GNX | `gemini-4-neon-xhigh` | XHigh |

Check `agy --version`, `agy --help`, and `agy models` in the intended workspace and login context; reuse current applicable evidence. A listed model does not prove live entitlement. Check for API key, ADC, endpoint, or billing overrides without printing credentials. Stop the affected route on ambiguity, access failure, or quota exhaustion; tell the coordinator the specific cause. Do not switch accounts, enable billing, or substitute models inside the worker. The coordinator follows [availability rules](availability.md) for ordered roles.

Start with a fresh session. Apply the [shared work-order instructions](dispatch.md) in the launch prompt and any authorized follow-up. Investigation and review prohibit edits by work order, even with full tools. Verify auto-loaded instructions and memory before claiming an independent review.

Run from the authorized trusted workspace. Store prompt and results privately. Set `agy_model` to the exact ID above. Where [shared dispatch](dispatch.md) defaults to full access, use session-only settings and skip approval prompts as below, regardless of role. Never apply these settings globally. Existing provider, OS, and project controls still apply.

```sh
jq -cn --rawfile prompt "$run_dir/prompt.txt" '{event:"user",message:{content:$prompt}}' |
  agy --model "$agy_model" --dangerously-skip-permissions \
    --settings '{"agentMode":"","enableTerminalSandbox":false,"allowNonWorkspaceAccess":true}' \
    --input-format stream-json --output-format stream-json \
    > "$run_dir/result.jsonl" 2> "$run_dir/stderr.log"
```

For an explicit narrower profile, omit the full-access flags and use the requested controls. For plan mode, use `--mode plan --sandbox` and leave slash command expansion enabled. Start the work order with plain text.

Check process exit, `init.model`, terminal result, and conversation ID. Full access should report `init.permission_mode=always-proceed`. Check required access separately and report policy limits. Inspect tool actions and verify material claims. For shared deliberation, resume only the verified conversation with `--conversation ID` and the same model and permissions. If continuity fails, use a fresh packet with the debate and candidate version. Never resume for an independent opening or review.

## 3D authoring

Verify the exact model, effort, subscription route, and tools on the intended authoring host. Prove a disposable edit, save, reopen, and playback or target import before relying on a new route. Screenshot access does not prove authoring or runtime access. Report missing tools before selecting another eligible profile. Do not silently substitute after dispatch.

For Unreal, the [Assistant panel's Custom ACP option](https://dev.epicgames.com/documentation/unreal-engine/run-external-ai-agents-in-the-unreal-assistant-panel-in-unreal-engine) can pair with [Antigravity ACP](https://antigravity.google/docs/ide/extensions/acp/) as a candidate route. Set the command to the installed `agy` and the arguments to `acp --process-per-session` for editor-configured HTTP MCP. ACP links the agent session to the panel. Unreal MCP exposes editor tools. Confirm both on the target installation and verify the cached Google login and selected model/effort. The bundle does not configure or certify this route.

[Google model selector](https://antigravity.google/docs/models) · [Headless CLI](https://antigravity.google/docs/cli/headless/)
