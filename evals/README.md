# Efficiency cases

`python3 evals/run.py` checks 25 offline cases and lists the recorded results of live comparisons. It launches no models.

Cases come from router work between November 24 and December 24, 2026. Only rounded counts are kept. No prompts, paths, session IDs or outputs are included.

| Family | Split | Checks |
| --- | --- | --- |
| `review-launch` | dev | Reviewer launches omit unused skill, MCP and browser listings and keep model, effort, tools and permissions. |
| `waiting` | dev | An estimate of what one blocking wait saves over consecutive waits. `tests/test_evals.py` checks the instruction itself. |
| `repeat-read` | dev | Text read again while the first copy is still in context, and what carrying it costs. |
| `retry` | dev | A failed command tried again in nearly the same form, and whether it failed again. |
| `slow-tool` | dev | Commands of a minute or more, as total time and as time on the clock. |
| `intervention` | dev | Messages and answers a person sent while the agent was working. |
| `lookalike` | holdout | Patterns that must not be counted: rereading after an edit or a compaction, commands sent together, automatic messages. |
| `capability-guard` | holdout | Jobs that may need integrations keep them. |
| `live-quality` | holdout | Review accuracy, handoffs and builder launches in real Claude sessions. Status says whether the change was kept. |

## Measuring after adoption

`python3 evals/replay.py --cwd <project folder> --since YYYY-MM-DD --until YYYY-MM-DD` reads local Codex sessions started in that folder and prints counts for router-governed controller turns. Compressed sessions need the `zstd` command. Compare a period before the change with one after it:

- `late_direct_share`: tokens spent in direct runs of more than 12 calls past 100,000 tokens of context. It describes a session and is not a target. It was 0.363 in the baseline sample.
- `wait_share`: tokens spent on requests that only wait. Baseline 0.130.
- `tokens_per_turn`: baseline 21.7 million. It varies with the work, so do not read it alone.

It also reports these, with the same baseline period (November 24 to December 24, 50 turns, 5,391 commands):

| Measure | Baseline | Meaning |
| --- | --- | --- |
| `interventions_per_turn` | 0.32 | Messages sent during work (14), answered questions (1) and interrupts (1), per turn. They fell in 11 of the 50 turns. |
| `human_started` | 35 | Turns a person's message started. The other 15 started automatically. A new request and a correction both count here, because telling them apart needs the text. |
| `retries`, `retries_failed_again` | 32, 3 | 173 commands failed. Retry requests held 0.5% of tokens. |
| `rereads` | 186 | Carrying the repeated text cost 1.3% of tokens. Text can be shortened before the model sees it, so this is a ceiling. |
| `slow_seconds`, `slow_wall_seconds` | 35.3 h, 17.4 h | 213 commands, mostly workers and tests. About half the time already overlapped. |

Retries and rereads are too small to justify a new rule. Dispatch already allows a retry only with changed inputs.

## Handoffs were tested and dropped

An earlier version of this branch told controllers to hand long direct work to a fresh worker. A replay of old sessions predicted 12.3% fewer controller tokens. In 15 live pairs the handoff cost more every time, because the fresh worker had to read the code again and needed more requests for the same work. The replay had assumed equal request counts. Threads far above 210,000 tokens, threads left idle until their cache expired, and much longer remainders were not tested.

## Reading the numbers

- Token changes are replays of measured request counts and context sizes. They assume the same work gets done, so they are estimates, not observed savings.
- The cases favor clear examples. Do not average them into an overall saving.
- Trace cases check that the measurement finds a problem and ignores its lookalikes. They do not test whether a controller avoids it.
- Waiting results are a ceiling: they assume nothing actionable arrived between waits.
- Live intervals resample runs or, for reviews, diffs. All tasks come from this repository and one other, so they say little about other kinds of work.
- Prefix sizes use 0.265 tokens per character, fitted to 33 first requests (r = 0.985).
