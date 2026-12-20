# Muse provider checks

Read only when selecting Muse work. Use an available provider adapter, including a configured durable adapter, only after checking its actual controls and lifecycle.

A read-only Muse 1.4.14 provider-catalog check on 2026-10-30 listed `muse-wonder-full-1.0` variants `minimal`, `low`, `medium`, `high`, `xhigh`, and `max`. Its reported default was `max`, not `high`. The catalog did not advertise `ultra`. The check sent no model turn and does not prove inference access. Configuration syntax validation does not verify model-specific efforts.

T3 Code's [versioned catalog adapter](https://github.com/pingdotgg/t3code/blob/v0.1.5/packages/provider-muse/src/server/modelCatalog.ts) derives reasoning choices from each model's advertised variants and default. Its [turn adapter](https://github.com/pingdotgg/t3code/blob/v0.1.5/packages/provider-muse/src/server/adapter.ts) reads and validates the selected `reasoningEffort` option. These sources describe adapter behavior, not universal model availability.

Before dispatch, verify the intended account route, exact model, requested effort, tools, and result metadata through the selected adapter. Set MFH to `high` and MFX to `xhigh` explicitly. Do not accept a default, fallback model, or unverified effort as an exact match. Stop if the adapter cannot establish the required route.

EX/EMAX use `muse-ember-1.0` XHigh/Max. MWM uses `muse-wonder-1.0` Max. MSX/MSMAX use `muse-spark-1.3` XHigh/Max. These public Standard API configurations require a verified API adapter and account. Spark Contributor does not support Max.

MFMAX selects the verified Muse Code ID `muse-wonder-full-1.0` at Max. Full requires Power/Maximum subscription access and has no public API ID. Subscription access can support headless execution. Do not substitute Wonder API for Full or impose an interactive-only or read-only route. Verify the selected Code adapter and effective permissions.

MFH/MFX default to investigation. Implementation is eligible when the work order authorizes edits. Reviewers do not author fixes without reassignment.

Permissions are independent of model and role. Default to the adapter's maximum supported access for trusted work. Honor explicit narrower profiles and verify effective controls. Tool access does not expand work-order authority.

Before sending private repository inputs, verify effective Contributor mode is off and confirm the route's data-handling terms permit the work. [Meta's subscription documentation](https://dev.meta.ai/docs/muse-code/subscriptions) describes training use when Contributor mode is on and host-specific saved settings. A catalog check does not establish this privacy setting. Contributor mode off does not establish zero retention. Do not change global settings without authorization. Stop confidential work if effective data handling remains unknown.

Keep credentials and private account, host, and session details out of public evidence. Use only authorized inputs and checks. Preserve configured permissions, concurrency, timeouts, cancellation ownership, and completion handling. Do not promise background continuation without a verified originating assignment and working completion mechanism.

The offline inspector labels Muse as `external-muse` with adapter-required metadata. The bundled launch planner rejects Muse instead of generating a Codex or Claude command. It does not implement a Muse launcher.

## Local Muse Code

For a configured `local.muse` binary, confirm `muse exec --help`, `muse usage --json`, subscription routing and no conflicting credential or endpoint overrides. Preserve privacy checks above. Replace `muse` in this recipe with the verified binary.

## Assignment-scoped launch

Use provider `meta` and model `muse-wonder-full-1.0`. Select `high` for MFH, `xhigh` for MFX, or `max` for MFMAX explicitly. Never inherit an ambient/default effort. Stop on authentication, model-access, or quota errors. Do not retry through substitute models, providers, accounts, or routes.

Pass `--contributor-mode off` on every run. This per-run override avoids changing global Contributor settings. Do not claim zero retention or another unverified privacy guarantee. Use `--no-foreign-personal-context` to exclude imported Codex/Claude personal context and reduce routing recursion. Preserve project instructions in the explicit trusted-workspace packet.

Prefer `--yolo` when current policy permits maximum available permissions in this trusted workspace. Muse documents this flag as disabling approval prompts and sandboxing for that run. It does not grant account access or expand work scope. If the user selects a narrower permission profile, omit `--yolo` and pass `--permission-profile "<selected-profile-id>"` instead. Verify the selected profile's effective tools and controls before dispatch. Do not change global defaults.

Create a private run directory outside the project. Save the prompt, JSONL output, stderr, exit status, owned process/process-group identity, exact session UUID, and launch metadata there. Keep private code and logs out of public repositories. Use an owned process group when the launch interface supports one so cancellation targets only this assignment.

Example foreground launch, after preflight and an authorized prompt file exist:

```bash
muse exec \
  --provider meta \
  --model muse-wonder-full-1.0 \
  --reasoning-effort high \
  --session-id "<recorded-session-uuid>" \
  --prompt-file "<private-run-directory>/prompt.md" \
  --workspace "<trusted-absolute-workspace>" \
  --worktree off \
  --no-foreign-personal-context \
  --contributor-mode off \
  --yolo \
  --json > "<private-run-directory>/output.jsonl" \
  2> "<private-run-directory>/stderr.log"
```

Use `xhigh` for MFX or `max` for MFMAX. For a narrower profile, replace `--yolo` with `--permission-profile "<selected-profile-id>"`. Record the exit status immediately when this process ends. Use the launch interface's actual PID/process-group information, not a process found by a similar command name.

MFH/MFX/MFMAX default to investigation. Authorized implementation may use available tools and edit owned files. Do not force read-only or tools-disabled flags merely because Muse defaults to investigation. Review-only authority still prohibits edits without reassignment. Full tool access does not authorize uncontrolled fan-out, nested managers, a second coordinator, or unrelated external actions.

## Completion and acceptance

Verify returned provider, model, and effort metadata against the requested profile. Inspect the installed JSONL completion schema and confirm a terminal completion or failure record. If metadata or terminal state cannot be verified, report that gap rather than assuming success. A zero exit status alone proves neither correct behavior nor acceptance.

Verify the returned diff or candidate identity, tests, and observed results against the same final candidate. The parent integrates changes and performs final acceptance. Preserve host concurrency limits and the shared deadline. Do not reset the deadline or impose unrequested step, turn, or time caps.

Prefer native completion events. Before promising automatic continuation, verify that an asynchronous job survives the originating turn and its callback resumes the exact idle coordinator. Otherwise save the result paths and explain that the user must return. Do not poll unchanged logs repeatedly.

Use a fresh recorded session UUID for each bounded `exec` assignment. Retain that UUID for ownership and later inspection, not as an assumed resume mechanism. The verified headless help does not list `muse exec --resume`. Installed `muse resume --help` describes an interactive command: `muse resume [--last|<session-ref>]`. Before continuation, verify a supported route to the exact session. Do not use `--last`, reuse `exec --session-id` as resume, or redispatch uncertain work blindly.

Primary documentation: [Muse extensions](https://dev.meta.ai/docs/muse-code/extending), [configuration](https://dev.meta.ai/docs/muse-code/configuration), and [subscriptions](https://dev.meta.ai/docs/muse-code/subscriptions). Installed help governs the local command surface.
