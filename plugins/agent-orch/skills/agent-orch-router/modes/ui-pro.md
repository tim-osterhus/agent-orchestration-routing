# UI-Pro

Apply [shared dispatch](../references/dispatch.md).
Opt in for UI improvement through independent critique, focused implementation, and fresh visual/functional evidence.

## Ordered pool

<!-- BEGIN GENERATED:pool:ui-pro -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| browser | AL: gpt-6.2-astra / low | browser; specialist | Capture screenshots and run interaction, keyboard, and focus checks with browser/computer-control tools. Record build, route, viewport, theme, and state for each capture. |
| visual-deep | AL: gpt-6.2-astra / low | research, planning, qa, spec-review | Diagnose concrete defects in supplied screenshots during baseline and intermediate critique, escalating unresolved framing to the coordinator. This role does not replace the final council. |
| standard | SM: gpt-6.2-sol / medium | implementation, frontend, integration | Own focused UI implementation in the project's existing design system and idioms. |
| opus-medium | OM: claude-opus-5-5 / medium | implementation, frontend, integration | Own substantial scoped UI implementation or refactoring across related components. |
| max-code | SX: gpt-6.2-sol / xhigh | qa, spec-review; independent review | Final council. Review the final candidate independently against the requirements, rubric, and evidence. |
| opus-deep | OX: claude-opus-5-5 / xhigh | qa, spec-review; independent review | Final council. Critique visual design, interaction, and the rendering code from a separate provider's perspective. |
| investigate-deep | MFX: muse-wonder-full-1.0 / xhigh | qa, spec-review; independent review; verified adapter | Default design seat. Critique the final build against its design system, hierarchy, wording, and interaction flow. |
| neon-design-fallback | GNH: gemini-4-neon / high | qa, spec-review; independent review; verified adapter; final review; alternate for investigate-deep | Fill the same design seat on confirmed MFX or Muse-route unavailability, or on explicit request. Apply the same rubric and report a verdict on the final build. |
<!-- END GENERATED:pool:ui-pro -->

The browser binding defaults to AL. Verify actual browser/computer-control tools and session access, not merely shell access. If unavailable, report visual/interaction acceptance as blocked. Do not silently substitute another model or shell-only capture route. Explicit user choices and configured bindings override defaults.

SM or OM implements. AL critiques in a fresh session, separate from capture. SX, OX, and MFX form the final council and may give fresh intermediate reviews. Reviewers do not edit unless reassigned. These jobs are workflow choices, not measured model specialties.

## Independent review packets

Give each reviewer the same neutral inputs:

- Requirements, product intent, acceptance criteria, and relevant project instructions.
- Existing design-system components, tokens, and patterns.
- Baseline/candidate revision or diff identity and build.
- Unannotated screenshots at matching route, viewport, theme, and UI state.
- Relevant raw functional/test evidence and the rubric below.

Exclude implementation chat, earlier findings, verdicts, scores, coordinator preferences, and target scores. Keep the coordinator's findings ledger outside normal reviewed-source browsing and instruct reviewers not to seek it. A filesystem location alone is not an access barrier. Sequential reviewers receive the same neutral packet without earlier replies.

A targeted check may name a known defect. Label it verification, not an independent review or vote. If a relevant installed frontend-design skill is supplied, give the same pointer to all council members. Do not require a separate design skill.

## Rubric and iteration

Apply [coding acceptance](../references/coding-acceptance.md) to implementation proof, review output, and delivery. Extend its finding format with the UI fields below.

Review task clarity, hierarchy, typography/readability, spacing/density, contrast/color, interaction states, and design-system consistency. Report each finding with artifact/location, viewport/theme/state, severity, evidence, and a concrete correction. Name uninspected states.

Blockers prevent or mislead the intended task or fail an applicable accessibility requirement. Material findings substantially impair use or consistency. Separate these from minor, optional, or out-of-scope suggestions. Scores, if used, are advisory. Do not chase a numeric target.

1. Capture representative baseline evidence and agree on criteria.
2. Obtain fresh independent critique of the baseline or current candidate.
3. Verify, deduplicate, and prioritize material findings against the agreed criteria before assigning fixes.
4. Assign focused implementation with disjoint surface ownership and one owner for shared tokens, styles, or components.
5. Capture fresh screenshots and functional evidence for the exact updated revision.
6. Repeat while new actionable findings justify changes, then run the final council.

Review the supplied candidate without reimplementing it. Separate capture, viewport, build, and evaluator failures from UI defects. Keep criteria stable unless requirements or evidence change. If product and evaluator changed together, rerun the corrected evaluator on unchanged behavior.

Track finding IDs and outcomes. Reopen only for changed inputs or new evidence. AL or any default council profile may critique intermediate builds in fresh context. Intermediate checks do not replace final review.

Check the scoped diff for unrelated churn without dropping coverage. Freeze it during review.

## Final council and acceptance

Required default members are the max-code, opus-deep, and investigate-deep bindings: **SX, OX, MFX**. Each reviews the identical final revision/build independently in a fresh context. Record that identity in every packet and confirm each reply names it. Withhold council findings and verdicts until all assigned members return.

Run sequentially when real limits require it. If MFX or its verified Muse route is unavailable, replace MFX with GNH. Explicit GNH selection also replaces MFX. Never seat both together or replace MFX because of its verdict. Verify screenshot access and give GNH the same final build, rubric, and review authority. GNH uses the [Antigravity CLI](../references/antigravity.md) with the selected permission profile. AL retains browser checks.

If another required seat or the alternate is unavailable, report an incomplete council. Do not substitute another profile without authorization, count multiple sessions of one model as diversity, or claim consensus from a partial panel.

Resolve disagreements through artifact inspection, interaction checks, and the user's requirements or taste. Majority vote alone is insufficient. Ask the user only when a material preference cannot be resolved from the requirements.

Acceptance also requires same-build evidence of:

- The intended journey working end to end.
- Supported viewport sizes and light/dark themes where applicable.
- Keyboard operation, visible focus, and applicable contrast/accessibility checks.
- Relevant regression checks.
- If motion materially affects use, give reviewers a short same-build recording or a replayable interaction alongside screenshots so they can inspect the transition in motion.

**For model-generated UI only:** Keep generated output within approved components and actions. Keep data validation and authorization in the application. Give reviewers the same build and replayable inputs. Verify the live journey during streaming, after completion, and when output is slow, interrupted, or invalid. Capture time to first usable UI and verify the fallback. A cached screenshot is not evidence that live generation works.

A screenshot alone does not prove usability or accessibility. Material design/behavior changes require fresh evidence and council review for affected surfaces. Unrelated text changes need updated-build verification, not an automatic full rerun. Report the reviewed build and verification of later changes.

Stop on verified acceptance, an applicable limit, or no useful next improvement. Report gaps. UI-Pro adds no caps, account or global changes, or publication authority.
