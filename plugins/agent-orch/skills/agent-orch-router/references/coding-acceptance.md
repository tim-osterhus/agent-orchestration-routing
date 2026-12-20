# Coding acceptance

Read for code/documentation changes, implementation reviews, or commit/push/release delivery. Council deliberation and Frontier Research retain their own output and acceptance protocols.

## Proof

- Before work, record the baseline, intended behavior, relevant invariants, scope, and non-goals. Name owners, required proof, and any required independent sign-off. Identify each candidate by revision or scoped diff, including relevant untracked files.
- For bug fixes, reproduce the failure and rerun the same reproduction after fixing it when feasible. A focused regression test should detect the original defect. Explain removed or weakened coverage.
- Run existing affected and required project checks. For UI/runtime claims, exercise the actual application. Mocked tests or screenshots alone do not establish the complete user experience.
- Match proof to the change. Documentation may need link or generation checks, not an application launch. Report missing proof and pre-existing failures separately.
- Reuse verified worker evidence while its candidate, inputs, and assumptions remain valid. The coordinator checks provenance and coverage without automatically repeating every command.

Example: a revoked share must reject the next protected request. Hiding its button is not proof of revoked access.

## Reviewer output

For implementation reviews, use this compact form. Include any mode-specific evidence needed to reproduce a finding.

```text
Candidate: <revision or scoped diff identity>
Verdict: APPROVE | CHANGES | BLOCKED
Checked: <checks or scenarios covered>
R1 [blocker|material|minor] <location>: <failure and impact>
Basis: <requirement or invariant | candidate regression | pre-existing | optional hardening>
Evidence: <source, reproduction, or check>
Next step: <smallest correction or check that could settle the finding>
Unverified: <relevant gaps, or none>
```

Classify severity by impact and credible reachability, not by basis or frequency alone. A source-traced data-loss path can be material even without an explicit requirement or a reproduced failure. Put unsupported possibilities under Unverified. Optional minor findings need not block approval. Unresolved material findings, missing required proof, or missing required sign-off prevent acceptance.

## From findings to repairs

1. Check findings against scope, invariants and evidence. Keep stable IDs, dispositions and reasons in a private ledger; reopen only for relevant changes or new evidence.
2. Give the author accepted IDs, expected outcomes and focused checks, not raw verdicts. Seek missing proof before patching. Escalate out-of-scope material risks without expanding authority.
3. Authors return evidence per ID. Resolve disputes against evidence. Keep ledgers and prior verdicts out of independent review. Targeted rechecks are not fresh acceptance. Require final-candidate coverage.
4. Check the cumulative diff against the baseline at repair checkpoints and before acceptance. Tie extra abstractions, guards and tests to requirements, accepted findings or required proof. Remove unjustified additions without weakening coverage. Stop at acceptance; otherwise pursue a useful authorized step or report the gap.

## Requested finish state

Finish at the requested state: verified changes, committed work, pushed work, or an explicitly requested release/deployment. Report the achieved state and remaining blockers. Verification alone grants no publication authority.

Before delivery, confirm accepted evidence covers the delivered candidate and no material issue remains unresolved. Inspect concurrent changes for invalidated assumptions, including shared interfaces beyond overlapping files. Repeat affected checks or reviews when necessary, not every check automatically.

Before an authorized commit/push, inspect the final diff, staging, and current branch/head. Include only owned changes and verify the resulting commit and requested remote update. Preserve unrelated staged work. Do not require a branch, worktree, rebase, or merge.

Before pushing, inspect the complete outgoing commit range against the intended remote. If it includes unauthorized work, stop before pushing and report.

Example: “verify only” leaves changes uncommitted. “Commit/push once green” includes publication after acceptance, not a new PR workflow.
