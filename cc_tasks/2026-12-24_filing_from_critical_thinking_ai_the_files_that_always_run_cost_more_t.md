# Filing from critical-thinking-ai: the files that always run cost more than the merge budget by themselves in 12 of 40 replayed merges

**Kind:** filing
**Filed by:** critical-thinking-ai
**Date:** 2026-12-24. **Authored by:** critical-thinking-ai CTAI-154, whose ADDENDUM 01 step 6 asks for this to be filed when it is found.

This filing reports what was seen. It designs no fix.

## What was seen

CTAI-154 declared `dispatch.gate` with a budget of 250 test-seconds and planned the last 40 merges again with seldon's own planner (release f1a4842e). None would run the whole suite and the median is 249 test-seconds. In 12 of the 40 the always-run set cost more than 250 by itself, so the plan was that set and nothing else.

| Merge | Test-seconds | Seconds in the newest whole gate | What always ran |
|---|---:|---:|---|
| CTAI-131 | 3,618 | 1,041 | 15 files of `last_failed`: the gate just before was another task's red (CTAI-132, 16 files) |
| CTAI-121 | 1,037 | 418 | `changed_tests`: tests/test_ctai112.py (686) and tests/test_the_pages_order_renders_every_checked_generated_file.py (136) |
| CTAI-143 | 501 | 107 | `changed_tests`: tests/test_ctai067.py |
| CTAI-122, 123, 130, 133, 137, 149 | 330 to 364 | 77 to 81 | `changed_tests`: the pages-order test (136), with this repository's own `must_run` (195 to 230) |
| REVIEW-015-F1, CTAI-148, CTAI-134 | 252 to 289 | 53 to 62 | a changed test or a last failure, with `must_run` |

- `must_run` is this repository's own list. `changed_tests` and `last_failed` are seldon's rule and have no ceiling.
- One red of 16 files belonged to a task whose change reached none of them, by the table. The next merge, of another task, paid 1,041 seconds for it.
- With `failure_window_s: 86400`, squiddy's value, the same red was paid for by each of the next ten merges at about 1,000 seconds. CTAI-154 declared 0 for that reason; it stopped the same five of ten past reds.

## Where the record is

critical-thinking-ai `docs/evidence/gate_pause/replay.md`, `data/replay.json` and `data/replay_window_86400.json`, once CTAI-154 merges.
