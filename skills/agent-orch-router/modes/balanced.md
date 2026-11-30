# Balanced

This is the default pool. Low favors economical fits. Default chooses the smallest suitable profile, accounting for likely rework. High favors deeper reasoning when justified. All biases use the same profiles and efforts.

Use GNM for bounded checks and GNH for unresolved diagnosis at any bias level. High prefers relevant specialists: AL for browser work and MFH for final artifact QA. Do not add workers just to use the pool.

## Default jobs

<!-- BEGIN GENERATED:pool:balanced -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| general | SM: gpt-6.2-sol / medium | general | Implement scoped features or fixes. Run focused behavior checks against clear acceptance criteria. |
| bounded | GNM: gemini-4-neon / medium | research, planning, qa, spec-review; verified adapter | Trace bounded issues and verify focused changes against source evidence and concrete checks. Do not implement or sign off on general acceptance. |
| opus-author | OM: claude-opus-5-5 / medium | general | Lead planned integration or maintenance-sensitive changes. Fit the work to existing contracts and conventions. |
| complex | OH: claude-opus-5-5 / high | general | Own multi-file fixes with interacting constraints. Preserve affected contracts and verify behavior across the changed components. |
| fable-build | FM: claude-fable-5-2 / medium | escalation | Take the hardest implementation work when the standard build lane cannot settle both the approach and the patch. Prove the result against the same acceptance criteria. |
| neon-diagnosis | GNH: gemini-4-neon / high | research, planning; verified adapter | Diagnose ambiguous failures or critique a proposed fix. Return source anchors and a check that distinguishes competing causes. Do not sign off on general acceptance. |
| codex-acceptance | SH: gpt-6.2-sol / high | general | Lead independent acceptance review. Compare the final candidate and test evidence against the requirements. Report gaps without editing. |
| adversarial-review | AH: gpt-6.2-astra / high | general | Adversarial technical verification. Challenge a high-stakes candidate with failure cases, cross-system invariants, and neglected assumptions. |
| browser | AL: gpt-6.2-astra / low | browser; specialist | Use for visual desktop control and browser interaction. Verify actual tools and session access before dispatch. Report missing capabilities rather than silently substituting another profile. |
| fable | FH: claude-fable-5-2 / high | general | Architectural reframing. Compare materially different approaches and test the most consequential tradeoff with a bounded probe. |
| muse-artifact-review | MFH: muse-wonder-full-1.0 / high | qa; independent review; verified adapter; final review | Specialist final QA for copywriting, documentation, and UI design only. Review the final candidate against the brief. Use rendered evidence for UI design and report what remains unverified. |
<!-- END GENERATED:pool:balanced -->

General jobs are routing defaults, not required stages. Use OH for interacting fixes and FM for the toughest implementation, not a second author by default. FH challenges the approach. AH challenges the candidate.

SH leads general acceptance. If SH contributed to the candidate, appoint another eligible fresh, author-independent reviewer. MFH covers only its listed artifact types and does not edit.

Start with the profile for the job, then use [shared dispatch](../references/dispatch.md) to break close ties. Do not force an even provider split or weaken acceptance to spread usage.
