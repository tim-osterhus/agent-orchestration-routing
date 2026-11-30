# Efficient

Apply [shared dispatch](../references/dispatch.md).

Favor economical profiles for work with clear acceptance checks. Escalate within the pool when evidence or scope requires stronger judgment. A clear outcome does not by itself make the solution path known.

<!-- BEGIN GENERATED:pool:efficient -->
| Slot | Exact profile | Eligibility | Task fit |
| --- | --- | --- | --- |
| claude-extraction | HL: claude-haiku-5-5 / low | general | Extract or organize facts from supplied inputs. Check claims against their source. |
| routine | GHM: gemini-4-hydrogen / medium | verified adapter | Make routine edits and run focused tests when the intended behavior and implementation pattern are clear. |
| bounded | GNM: gemini-4-neon / medium | research, planning, qa, spec-review; verified adapter | Diagnose a bounded issue. Return source locations and the smallest check that distinguishes likely causes. |
| claude-general | CNH: claude-sonnet-5-5 / high | general | Make small patches where local conventions, edge cases, or incomplete requirements call for judgment. |
| general | SM: gpt-6.2-sol / medium | general | Handle more involved work across related files or a separate QA pass. Do not review your own work. |
| browser | AL: gpt-6.2-astra / low | browser; specialist | Use for browser interaction and visual desktop control. Verify actual tools and session access before dispatch. |
<!-- END GENERATED:pool:efficient -->

Return unresolved framing or repeated UI loops with the current state, attempts, and open decision. Do not spend more on an unchanged approach.
