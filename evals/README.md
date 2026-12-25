# Efficiency cases

`python3 evals/run.py` checks 14 offline cases and lists the recorded results of live comparisons. It launches no models.

Cases come from router work between November 24 and December 24, 2026. Only rounded counts are kept. No prompts, paths, session IDs or outputs are included.

| Family | Split | Checks |
| --- | --- | --- |
| `review-launch` | dev | Reviewer launches omit unused skill, MCP and browser listings and keep model, effort, tools and permissions. |
| `waiting` | dev | An estimate of what one blocking wait saves over consecutive waits. `tests/test_evals.py` checks the instruction itself. |
| `capability-guard` | holdout | Jobs that may need integrations keep them. |
| `live-quality` | holdout | Review accuracy, handoffs and builder launches in real Claude sessions. Status says whether the change was kept. |

## Measuring after adoption

`python3 evals/replay.py --cwd <project folder> --since YYYY-MM-DD --until YYYY-MM-DD` reads local Codex sessions started in that folder and prints counts for router-governed controller turns. Compressed sessions need the `zstd` command. Compare a period before the change with one after it:

- `late_direct_share`: tokens spent in direct runs of more than 12 calls past 100,000 tokens of context. It describes a session and is not a target. It was 0.363 in the baseline sample.
- `wait_share`: tokens spent on requests that only wait. Baseline 0.130.
- `tokens_per_turn`: baseline 21.7 million. It varies with the work, so do not read it alone.

## Handoffs were tested and dropped

An earlier version of this branch told controllers to hand long direct work to a fresh worker. A replay of old sessions predicted 12.3% fewer controller tokens. In 15 live pairs the handoff cost more every time, because the fresh worker had to read the code again and needed more requests for the same work. The replay had assumed equal request counts. Threads far above 210,000 tokens, threads left idle until their cache expired, and much longer remainders were not tested.

## Reading the numbers

- Token changes are replays of measured request counts and context sizes. They assume the same work gets done, so they are estimates, not observed savings.
- The cases favor clear examples. Do not average them into an overall saving.
- Waiting results are a ceiling: they assume nothing actionable arrived between waits.
- Live intervals resample runs or, for reviews, diffs. All tasks come from this repository and one other, so they say little about other kinds of work.
- Prefix sizes use 0.265 tokens per character, fitted to 33 first requests (r = 0.985).
