# Thorough review

Use only when the user selects **Balanced + Thorough** or **Performance + Thorough** for an artifact. Keep the selected mode, profile pool, and permissions. Thorough is not a mode, authoring pipeline, or decision Council.

1. Assign one accountable author and two independent reviewers. Each reviewer must use a provider distinct from the author and from the other reviewer. The three seats must cover Codex, Claude, and Gemini. The controller, another session on the same provider, and specialist advice cannot fill a missing seat.

2. Give both reviewers the same frozen candidate, requirements, and raw evidence. Start each with fresh context. Hide author discussions and peer findings. Give the reviewers different questions, such as failure cases and invariants versus scope, maintainability, or missing proof.

3. Use profiles from the active mode and preserve role restrictions. In Balanced, GNM fills the Gemini review seat for focused verification. GNH may supply diagnostic evidence, not fill that seat. Assign general acceptance to the other reviewer. Review-only work never grants edit authority.

4. Resolve material findings using the smallest useful correction. Verify affected behavior and obtain both reviewers' coverage of the same final candidate. Material changes need fresh independent review of the changed behavior. Reuse earlier evidence only where inputs and assumptions still hold.

Use [coding acceptance](coding-acceptance.md) for evidence and findings. If a provider, check, or required review is unavailable, report the gap and do not claim a completed Thorough pass. Stop at acceptance, an applicable limit, or a material blocker. Do not add a deliberation round by default.
