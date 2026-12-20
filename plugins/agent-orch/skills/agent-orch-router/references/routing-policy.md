# Routing policy compatibility note

Read the [router entrypoint](../SKILL.md), [shared dispatch](dispatch.md), and selected mode, plus conditional provider references when selected. Existing Claude companion links may land here. This compatibility note adds no required policy read.

For a burn assignment, retain the selected mode's account, endpoint, backlog, provider pool, and external-session ownership. Burn does not enable Orchestration or change the selected permissions.

For an explicit on-call trial outside the selected pool, select the exact catalog profile with user-authorized pool and role/lifecycle exceptions. The optional inspector records these as `--allow-out-of-pool --role-override`.

For an eligible delegated Fable assignment, follow the [usage-cap exception](fable-prompting.md#automatic-usage-cap-fallback). It never overrides a user's exact pin, no-substitute instruction, or funding restriction. Use the selected mode's current table for eligibility.

Other in-pool role/lifecycle exceptions require an explicit profile and user-authorized `--role-override`. Do not use standalone `--direct` calls to evade an active router.

Custom pools and the optional Opus/Haiku preset are documented in [configuration](../../../docs/configuration.md).
