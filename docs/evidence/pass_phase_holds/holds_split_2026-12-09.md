# seldon's lock journal, holds released on 2026-12-09

| lock | holds | held, total s | median s | over 60 s | over 300 s |
|---|---|---|---|---|---|
| merge_lock | 29 | 1139 | 14 | 7 | 0 |
| pass_lease | 115 | 29732 | 68 | 64 | 17 |
| worktree_lease | 24 | 90420 | 3836 | 23 | 21 |

## pass_lease holds split by what the pass was doing (29732 s)

| stretch | seconds | share | writes under the primary checkout |
|---|---|---|---|
| release | 2559 | 9% | nothing (the releases home, `current`, consumer links; records) |
| scheduled_gate | 0 | 0% | nothing (already the `gate` phase) |
| rest | 27173 | 91% | task files, the store's ref, a cadence's seldon.yaml, OODA addenda, prior-art lines, worktrees |

## the holds that ran a release step

| acquired | held s | release stretch s |
|---|---|---|
| 00:30:04Z | 459 | 311 |
| 02:11:09Z | 440 | 237 |
| 02:44:17Z | 489 | 333 |
| 06:26:58Z | 932 | 804 |
| 13:19:43Z | 1545 | 518 |
| 16:27:06Z | 349 | 147 |
| 22:51:53Z | 246 | 116 |
| 23:42:51Z | 149 | 94 |
