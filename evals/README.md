# Efficiency cases

`python3 evals/run.py` checks 25 offline cases and lists 3 live quality cases that have not been run. It launches no models.

Cases come from router work between November 24 and December 24, 2026. Only rounded counts are kept. No prompts, paths, session IDs or outputs are included.

| Family | Split | Checks |
| --- | --- | --- |
| `review-launch` | dev | Reviewer launches omit unused skill, MCP and browser listings and keep model, effort, tools and permissions. |
| `controller-run` | dev | Long direct work in a large thread is handed to a fresh worker; short work is not. |
| `waiting` | dev | An estimate of what one blocking wait saves over consecutive waits. `tests/test_evals.py` checks the instruction itself. |
| `controller-run-heldout` | holdout | The same rule on threads not used to choose its thresholds. |
| `stay-direct` | holdout | Small contexts and short runs stay with the controller. |
| `capability-guard` | holdout | Jobs that may need integrations keep them. |
| `live-quality` | holdout | Review accuracy and handoff quality. Requires authorized model runs. |

## Measuring after adoption

`python3 evals/replay.py --cwd <project folder> --since YYYY-MM-DD --until YYYY-MM-DD` reads local Codex sessions started in that folder and prints counts for router-governed controller turns. Compressed sessions need the `zstd` command. Compare a period before the change with one after it:

- `late_direct_share`: tokens spent in direct runs past the handoff threshold. It was 0.363 in the baseline sample.
- `wait_share`: tokens spent on requests that only wait. Baseline 0.130.
- `tokens_per_turn`: baseline 21.7 million. It varies with the work, so do not read it alone.

## Reading the numbers

- Token changes are replays of measured request counts and context sizes. They assume the same work gets done, so they are estimates, not observed savings.
- The cases favor clear examples. Do not average them into an overall saving.
- Handoff replays charge 30,000 tokens of reloaded context, 5 extra worker requests and 4 controller requests. Fresh workers in the same traces grew by a median 20,000 tokens in 5 requests and 36,000 in 10.
- Replayed over all 50 router-governed controller turns in the sample, the handoff rule saves an estimated 12.3% of controller tokens. The 95% interval is 4% to 20% resampling turns and about 0% to 26% resampling the 8 threads. Five turns cost more. At a 60,000-token reload the estimate is 5.2%.
- Waiting results are a ceiling: they assume nothing actionable arrived between waits.
- Prefix sizes use 0.265 tokens per character, fitted to 33 first requests (r = 0.985).
