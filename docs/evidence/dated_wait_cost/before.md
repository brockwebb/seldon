# What a waiting task cost a pass before SEL-358

**About 4.3 s to review and 2.5 s to evaluate, on a busy machine tonight.** SEL-350 measured 2.5 s and 0.95 s at loads of 22 to 41.

Read 2026-12-28 with `time_review.py` against factory (6 waiting tasks, 9 to 11 candidates) and seldon (1 waiting task), on seldon at `8596052b`. Nothing was
launched, locked or filed, and every write in the review was replaced by a counter.

| Repository | Load | Review of one waiting task, wall s (median) | The same, CPU s | One candidate, wall s (median) | Whole evaluation, wall / CPU s |
|---|---|---|---|---|---|
| factory | 47 | 3.20 | 2.81 | 2.08 | 28.1 / 17.9 |
| factory | 94 | 5.23 | 2.80 | 3.73 | 57.3 / 19.7 |
| factory | 119 | 4.12 | 3.07 | 2.17 | 33.8 / 20.5 |
| factory | 92 | 4.53 | 2.90 | 2.93 | 48.1 / 19.9 |
| seldon | 41 | 3.96 | 2.37 | 1.95 | 20.9 / 13.1 |
| seldon | 114 | 7.06 | 2.18 | 2.86 | 34.1 / 12.3 |

Wall seconds follow the load. CPU seconds do not, so compare those.

## The pieces

| Piece | How often, for each | What it cost |
|---|---|---|
| The whole event store copied in memory | 3 times a waiting task (18 for factory's 6) | Most of the review |
| YAML parsed | 5 times a waiting task: factory's list of repositories, two siblings' `seldon.yaml`, the guard's default list twice | Most of the rest |
| `git` on two sibling repositories, and the check itself | 6 calls and 1 | What is left now, see `after.md` |
| YAML parsed | about 14 times a candidate, `seldon.yaml` among them several times | Most of a candidate |
| `git` asked where the project lives | about 18 times a candidate, for an answer that cannot change | Second largest part of a candidate |

The first two rows are why the check's own 0.03 s became seconds.
