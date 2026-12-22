# UI-Pro

Select explicitly for UI design, implementation, or acceptance based on the rendered product. Assign only the roles the work needs. There is no default panel. Apply [shared dispatch](../references/dispatch.md), including tool checks and cross-provider preference for fresh author-independent review. Use [Thorough](../references/thorough.md) only when explicitly requested.

<!-- BEGIN GENERATED:pool:ui-pro -->
| Role | Primary | Fallback 1 | Fallback 2 | Task fit |
| --- | --- | --- | --- | --- |
| UI Designer | `OH` | `GNH` | `AH` | Set art direction, hierarchy, flows and states within the design system. Design interactions and motion where they aid the task. |
| UI Builder | `AM` | `OM` | `GNH` | Implement focused UI changes and verify affected states. |
| Complex UI Builder | `AH` | `OX` | `GNX` | Own cross-component UI changes and verify end-to-end behavior. |
| Browser Operator | `AL` | `GNH` | `OH` | Use verified browser or computer tools to exercise the live candidate and capture repeatable evidence. |
| Visual Critic | `GNX` | `OH` | `AH` | Identify concrete visual or interaction defects from rendered evidence; do not edit. |
| Technical Reviewer | `SH` | `GNH` | `OH` | Independently check UI behavior, accessibility evidence, and regressions; do not edit. |
<!-- END GENERATED:pool:ui-pro -->

<!-- BEGIN GENERATED:exceptions:ui-pro -->
- `MFH` (Visual Critic only): Optional specialist visual or artifact QA; not a required seat.
- `MFX` (Visual Critic only): Optional specialist deeper visual or artifact QA; not a required seat.
<!-- END GENERATED:exceptions:ui-pro -->

## Evidence and iteration

1. Pin the baseline and requirements, including the relevant design system, user journey, and supported viewports and themes. Preserve approved copy unless asked to change it. Avoid filler text and decoration that competes with the task. Give each surface and shared asset a single implementation owner.
2. Exercise the actual candidate in verified browser or computer tools. Record the build, route, viewport, theme, and state. Capture matching before/after screenshots where useful. Check the intended task, applicable keyboard/focus/contrast, responsive states, and regressions. If motion materially affects use, include a recording or replayable interaction from the same build. A screenshot alone does not prove interactive behavior. If required tools or states cannot be verified, report the gap.
3. Give fresh reviewers the pinned candidate, neutral requirements, baseline, and raw evidence. Visual Critic looks for concrete hierarchy, typography, density, contrast, state, and interaction issues. Technical Reviewer checks behavior, accessibility evidence, and regressions without editing. Ask for the artifact/location, impact, evidence, and correction; disclose uninspected states. Do not require scores or votes.
4. Triage findings using [coding acceptance](../references/coding-acceptance.md#from-findings-to-repairs). Verify material repairs against updated evidence and obtain independent coverage of affected behavior on the final candidate. Stop when required proof and review are complete or report the blocker.

For model-generated UI, also verify live generation and interrupted, invalid, or slow output against approved components and actions. Keep validation and authorization in the application and verify fallback behavior with replayable inputs.
