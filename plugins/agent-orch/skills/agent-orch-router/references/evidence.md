# Selection evidence

The [Artificial Analysis capability–cost chart](https://artificialanalysis.ai/evaluations/artificial-analysis-intelligence-index) compares measured capability with API benchmark-task cost. A configuration is nondominated when no alternative has at least its capability at lower or equal cost, with one strict improvement. Apply task fit, tools, latency, context, account access, and expected repair work after frontier discovery.

On 2026-12-22, 18 of 59 priced configurations on AA Intelligence Index v5.1 were nondominated using unrounded scores and standard cost per task. Compare the [OpenAI](https://artificialanalysis.ai/models/creators/openai), [Anthropic](https://artificialanalysis.ai/models/creators/anthropic), [Google](https://artificialanalysis.ai/models/creators/google) and [Meta](https://artificialanalysis.ai/models/creators/meta) charts. Scope: Luna, Terra, Sol, Astra, Haiku, Sonnet, Opus, Fable, Helium, Neon, Carbon, Ember 1.1 and Wonder. Include measured minimal and non-reasoning settings; exclude missing values, alternate service tiers and superseded releases.

The [catalog](catalog.md) lists 14 matching aliases. Opus Low and Ember 1.1 High/XHigh/Max have no matching profile. Opus Medium and Low both display 59 but Medium scores slightly higher before rounding. Neither a frontier point nor a model name implies an executable profile.

[AA's methodology](https://artificialanalysis.ai/methodology) uses benchmark token consumption and API pricing. It does not measure subscription quota per completed assignment. Rounded scores can change dominance conclusions. Do not reconstruct exact raw values from chart pixels or treat API benchmark cost as accepted-task economics.

## GPT-6.2 execution evidence — checked 2026-11-17

[Theo's early-access Astra report](https://x.com/theo/status/2122760447103484410) describes a filename question that stopped work, hard-to-parse explanations, and a compiler performance run that pursued a secondary size metric. He also reports strengths in review and 3D. This is one practitioner's experience, not a controlled comparison or a Sol trial.

[Artificial Analysis](https://artificialanalysis.ai/es/articles/openai-has-the-2-model-in-the-intelligence-index-with-the-release-of-gpt-6-2-astra-and-gpt-6-2-sol) found Sol 6.2 down 3 points on its Coding Agent Index versus Sol 6.1 at Max in Codex. Sol Max lost 14 points on SWE-Atlas-QnA-AA, with more key facts omitted. Astra 6.2 was flat versus Astra 6 on the coding index and led AA-3D at release. These results do not establish regressions at other efforts or measure unattended project delivery.

[OpenAI's system card (§4.1.4.2)](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/agentreplay) reports higher instruction-following flag rates versus each predecessor in a filtered historical internal replay: Sol 3.21% to 4.66%, Astra 1.96% to 2.87%. These are per-turn replay rates, not live task-failure rates. The findings support stronger work orders and checks without changing model pools.

If building a direct GPT-6.2 API adapter, append corrections rather than rewriting the conversation prefix. [OpenAI Docs](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.2-astra) notes that prefix edits or model downgrades can discard retained reasoning. Keep accepted task state outside the conversation so the next worker can recover it. Do not infer Codex or T3 session behavior from this API rule.

## Task fit and specialists

[Model fit and specialist evidence](model-fit.md) records specialist and conditional records, evidence types, and limitations. Family traits appear there once. A narrow benchmark or human preference result supports a targeted comparison, not universal superiority. A retained compatibility profile is not automatically a specialist.

Mode pools are workflow choices, not alternative measured frontiers. See the selected mode for exact assignments and the current evidence boundaries.

The 2026-11-12 role cleanup removes inherited Astra browser-only and general-mode cross-provider review-only restrictions. Earlier mode recommendations did not establish model-specific capability limits. Sol effort descriptions likewise express selection preferences, not measured specialties.

[OpenAI's Terra guidance](https://developers.openai.com/api/docs/guides/latest-model) supports visual reasoning, computer use, and source-grounded writing. Start at Medium and raise effort when checked gains justify extra time and tokens. No controlled comparison establishes universal Low/Medium/High task rankings.

### 3D authoring — checked 2026-11-30

[Meshy](https://www.meshy.ai/blog/gemini-4-3d-benchmark) tested 12 web and asset tasks through vendor CLIs. Neon XHigh tied Astra Max on the web track and led on assets. Neon High led [Spline Arena](https://spline.design/arena) scene ratings but took about three times as long as Sol High there. Astra Max led [AA-3D](https://artificialanalysis.ai/evaluations/aa-3d) on eligible interactive web scenes.

These results support GNH as a starting author, GNX for selected escalation, and AMAX for hard spatial work. They do not isolate the benefit of extra Neon effort or establish production rigging or engine reliability. For local comparisons, hold inputs and tool access constant. Compare time to accepted result, human corrections, and maintainability.

## Terra practitioner anecdote

Matt Maher reports successful [established-workflow implementation](https://www.youtube.com/watch?v=KwHKVA9fjd4&t=254). He prefers Terra over Sol for [structuring his own dictated material](https://www.youtube.com/watch?v=KwHKVA9fjd4&t=406). He also reports [problem-framing failures](https://www.youtube.com/watch?v=KwHKVA9fjd4&t=566) and [loops in unfamiliar UI](https://www.youtube.com/watch?v=KwHKVA9fjd4&t=821).

Reviewed 2026-11-10 from captions and 49 scene frames. These are practitioner anecdotes, not independently verified task runs or a controlled comparison. The presenter specifies neither trial counts nor Terra effort. They support task-fit and escalation preferences, not TL/TM/TH rankings, a creativity ban, or changed pools and permissions.

## Fable interpretation

FH/FX select `claude-fable-5-2`. [Official model guidance](https://platform.claude.com/docs/en/models/fable-5-2/overview) and [effort documentation](https://platform.claude.com/docs/en/build-with-claude/effort) support the exact configuration contract and High preference.

No priced Fable 5.2 effort is on this v5.1 frontier. Opus 5.6 XHigh scores slightly above Fable Max before rounding, at a lower benchmark cost. Keep alternate framing distinct from score-based selection; the earlier practitioner comparison below did not test Opus 5.6.

## Claude 5.6

[Anthropic](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) reports stronger Medium-effort coding for both models and improved visual and spatial work. Its [Opus guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6) recommends starting at Medium, naming visual polish when needed, and clarifying when to proceed.

[Matthew Berman’s demos](https://youtu.be/8uLH3ik23T0?t=52) show cohesive games and visual design. He also describes [unverified CI assumptions](https://youtu.be/8uLH3ik23T0?t=470), [scope drift](https://youtu.be/8uLH3ik23T0?t=591) and [Max-effort churn](https://youtu.be/8uLH3ik23T0?t=690). These anecdotes inform briefs, not comparative success rates or universal effort rankings.

Theo reports [optimization wins](https://youtu.be/ezKv7ToxU60?t=924) and [creative UI range](https://youtu.be/ezKv7ToxU60?t=608) with Opus 5.6, often using [Astra for review](https://youtu.be/ezKv7ToxU60?t=746). His [game handoff](https://youtu.be/ezKv7ToxU60?t=1241) illustrates why source access and target-runtime checks matter. These are workflow observations, not controlled model comparisons.

## Configuration versus execution

Catalog IDs and efforts are documented separately from adapter availability. `S` selects [Sol 6.2](https://learn.chatgpt.com/docs/whats-new/gpt-62-astra-sol); `A` selects [Astra 6.3](https://developers.openai.com/api/docs/models/gpt-6.3-astra). The bundled profiles cover Low through Max; Ultra is not bundled.

Native behavior and external planning follow [OpenAI subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [Codex exec](https://learn.chatgpt.com/docs/developer-commands#codex-exec), and the [Claude CLI reference](https://code.claude.com/docs/en/cli-reference). Offline plans never prove account access, effective effort, tools, service tier, timeout cleanup, or completed-task outcomes. Requested Standard tier must be verified on the actual route without changing global speed settings.

Muse Wonder API and Muse Wonder Full Code subscription are distinct routes. Read [Muse provider checks](muse.md) only for selected Muse work. Effective privacy and permissions require separate verification.

Refresh this registry only when requested. Record source/date, exact model and effort, comparison scope, benchmark version, fallback behavior, and measured values when available. Leave missing measurements unknown. Review registry changes, regenerate table blocks from the selected overlays, and run drift checks before replacing installed instructions.

## Opus/Fable practitioner anecdote

Before Opus 5.6, Theo described complementary workflows in [I think I figured it out](https://youtu.be/XtykeVoSmP8): [High for his everyday Opus work](https://youtu.be/XtykeVoSmP8?t=463), [XHigh for exhaustive checks](https://youtu.be/XtykeVoSmP8?t=799), and [Fable for materially different approaches](https://youtu.be/XtykeVoSmP8?t=2141).

In his [T3 Code retrospective](https://youtu.be/XtykeVoSmP8?t=1667), Opus built a more complete reproduction environment. Fable found a different state projection that reportedly reduced transferred data roughly 150-fold in some cases, despite building the weaker test environment. That comparison does not specify effort. His [review-loop warning](https://youtu.be/XtykeVoSmP8?t=1864) supports triaging material findings before requesting fixes, not approving unverified code.

Reviewed 2026-11-13 using captions and all 20 sampled frames of the 42-minute video. Captions cover the full talk; visual coverage is sparse. The account is retrospective, not a controlled comparison, and he reports only two days with Fable. These anecdotes inform task-fit trials without changing model pools, role fences, permission settings, or required acceptance evidence. Subscription-value and universal-ranking claims were not independently established.
