# SEL-297: the prediction, written before any code changed

**Date:** 2026-12-25. **Base:** seldon main at `56769e79`. No test was run and no model was called: events, git and the
committed tables were read. Tools are in `tools/`; their output is `replay.jsonl`, `drift.jsonl`, `drift.txt`,
`runs_a_week.txt`.

## 1. The hypothesis is refuted

A row is out of date only when its test file changed, a function it reached changed, its last row was refused, or it is
new. Replayed over the 25 recordings that ran from 2026-12-11 to 12-25:

| Minutes | Spent | By the rule | Saved |
|---|---:|---:|---:|
| seldon (11 recordings) | 812 | 719 | 11% |
| factory (10) | 132 | 84 | 36% |
| squiddy (4) | 402 | 394 | 2% |
| **All** | **1,347** | **1,197** | **11%** |

The refutation line was a third. The merge gate's own selection used as the rule (narrower on a module's top-level
lines) saves 14%, and it missed a function a later commit changed (one pair, seldon's first table). So it is not built.

**Why.** A day of merges in seldon or squiddy changes a function or an import block that nearly every test file
runs. The rule is right about which rows are stale. Nearly all of them are, a little, every day.

- Rows the rule kept were almost always right: of 1,240 kept rows, 6 lacked a pair the recording found (9 pairs), and no
  later commit in the window touched one.
- Three recordings are counted whole because the row format changed (SEL-274, 12-22). Without them the rule saves 13%.
- A lost recording is replayed as if it had been saved, with the rows before it standing in. That can only count too many
  runs. It does not move 11% near a third.

## 2. So: how old may the map be?

`tools/drift.py` takes 72 commits that changed measured code (24 in each repository), and asks which test files the newest
map chooses and an older one does not. This is what a merge gate loses by reading an older map.

| Age of the older map | Test files chosen | Lost | Share |
|---|---:|---:|---:|
| 1 to 2 days | 1,342 | 3 | 0.2% |
| 2 to 5 days | 6,078 | 21 | 0.3% |
| 5 to 7 days | 3,050 | 9 | 0.3% |
| 7 to 14 days | 6,992 | 230 | 3.3% |

Flat to seven days, then ten times as much. 170 of the 230 are one commit read with one table, so the last row is one
event more than a rate; it still sets the limit. The newest map is itself up to days old, so these are losses against
the map in use, not against the truth.

What an old map does cost is new test files: the planner always wants one the map does not hold, and seldon gained 32
and 36 changed or new ones between the last recordings.

## 3. The decision

- **The whole map is drawn on a passing run once it is 5 days old.** Seven is where the loss begins. Two days are left
  for a red or failed run (7 of 32 were red).
- **Between two, only the test files it cannot speak for are recorded:** new, changed themselves, refused or failing
  last time. Everything else keeps its row.
- **A changed recorder voids nothing.** Only a changed row format does.
- **The map's age makes no run due and is no cause in `owed`.** `runs_a_week.txt`: main's whole runs a week are 9 to 11 in
  seldon and 8 to 12 in factory and squiddy, the same with and without a daily rule, with a longest gap of 24 to 31 h.
  An idle pass comes every day. So no daily rule replaces it. The price is in a queue that is never idle:
  `full_overdue_s`, two days, instead of one.

## 4. Predicted

The replay covers 14.1 days: 1,347 minutes is 670 a week at the old rate of 12.4 recordings a week. SEL-294 predicts 25 to
35 whole runs a week in the three; all of them passing and recording as today would be 1,350 to 1,900 minutes a week
at the same mean of 54 minutes. The one-third test above uses the recordings made, that is the old rate.

| | Now | Predicted | Refuted when |
|---|---:|---:|---|
| Minutes a week drawing the map, three repositories, old rate | 670 | 195 (388 of 1,347 in the replay) | over 445, a saving of less than a third |
| The same at 25 to 35 runs a week | 1,350 to 1,900 | 340 to 380 | over 900 |
| Whole drawings a week in each repository | 2 to 6 | 1 to 2 | over 2 |
| Test files a gate loses to the map's age | 0.2% | 0.3% | over 1% |
| Whole gates or runs caused by a change to the recorder | 50 gates on 12-23 and 12-24 | 0 | any |

The seconds are those of recordings made with no session in flight. A recording now runs beside sessions at `nice` 10,
so minutes before and after SEL-294's release are not one series. Compare counts of files run and kept.

## 5. What this does not show

- Whether a lost test file would have failed. Main's whole run is what finds that.
- Drift past seven days in squiddy, whose first table is from 12-18.
- The commits were sampled evenly, not weighted by how often a gate runs.
