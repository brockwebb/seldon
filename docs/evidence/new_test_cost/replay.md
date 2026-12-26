# Replay: the same 21 gates, budgeted before and after (SEL-329 step 6)

**Predicted:** FAC-668's merge gate of 11:17:36Z runs the guard test. **Actual: it does.** Refutation condition: the guard is still left out.

The old code makes all 21 plans exactly as recorded, so the replay stands for the gates. The guard was then run alone on that gate's commit,
`b518de4a`, in a throwaway clone: 1 failed (`test_no_reader_takes_the_rows_past_the_one_function`), 13 passed. The merge would have
been refused.

**The cost.** Planned test-seconds do not change, but a new file is now charged in the gate's own seconds, where the reach table's unit seconds
are about 12 times the gate's in factory (`estimators.md`, "the two clocks"). So a full budget holds about four times the real test time.

The gate of 10:57 leaves out as many as before: files that must run whatever they cost had already passed the budget.

Script: `replay.py`.

| gate (2026-12-26) | new files (named by the change) | new left out, before | after | planned s, before | after | other files run, before | after | guard test, before | after |
|---|---|---|---|---|---|---|---|---|---|
| 10:08:41 stop_gate | 18 (0) | 12 | 1 | 246 | 246 | 1 | 1 | no candidate | no candidate |
| 10:16:56 stop_gate | 19 (0) | 14 | 4 | 249 | 250 | 3 | 2 | no candidate | no candidate |
| 10:17:57 stop_gate | 19 (0) | 13 | 2 | 250 | 250 | 2 | 1 | no candidate | no candidate |
| 10:47:03 stop_gate | 20 (0) | 14 | 1 | 241 | 249 | 1 | 1 | no candidate | no candidate |
| 10:57:00 stop_gate | 21 (2) | 19 | 19 | 612 | 556 | 7 | 7 | runs | runs |
| 11:16:07 stop_gate | 21 (0) | 16 | 7 | 247 | 250 | 4 | 1 | no candidate | no candidate |
| 11:17:36 regate | 22 (2) | 17 | 7 | 249 | 250 | 4 | 1 | left out | runs |
| 11:20:39 stop_gate | 21 (0) | 15 | 2 | 241 | 245 | 1 | 1 | runs | runs |
| 11:37:01 stop_gate | 22 (0) | 20 | 15 | 246 | 249 | 2 | 2 | left out | runs |
| 11:53:11 stop_gate | 22 (0) | 16 | 1 | 242 | 248 | 1 | 1 | left out | runs |
| 12:47:58 stop_gate | 22 (0) | 16 | 0 | 242 | 247 | 1 | 0 | runs | runs |
| 12:49:24 stop_gate | 22 (0) | 16 | 1 | 249 | 250 | 1 | 2 | runs | runs |
| 12:51:27 stop_gate | 22 (0) | 16 | 0 | 249 | 243 | 1 | 1 | runs | runs |
| 12:51:36 stop_gate | 22 (0) | 16 | 0 | 242 | 247 | 1 | 2 | runs | runs |
| 12:52:25 stop_gate | 22 (0) | 16 | 0 | 242 | 248 | 1 | 4 | runs | runs |
| 12:59:48 stop_gate | 22 (2) | 17 | 0 | 246 | 249 | 3 | 3 | runs | runs |
| 13:18:38 stop_gate | 22 (0) | 16 | 0 | 246 | 250 | 1 | 4 | runs | runs |
| 13:42:26 stop_gate | 22 (0) | 16 | 0 | 249 | 243 | 2 | 2 | runs | runs |
| 13:50:04 stop_gate | 22 (0) | 17 | 0 | 250 | 248 | 3 | 6 | runs | runs |
| 14:02:57 stop_gate | 22 (0) | 16 | 0 | 243 | 243 | 1 | 3 | runs | runs |
| 14:06:01 stop_gate | 22 (0) | 16 | 0 | 249 | 250 | 2 | 8 | runs | runs |

before: new files left out 334 of 447; named ones left out 4 of 6; planned 5530 test-seconds, which by each file's newest gate took 1302 s (median gate 52 s); never timed 447; plans equal to the recorded one 21 of 21.

after: new files left out 60 of 447; named ones left out 1 of 6; planned 5510 test-seconds, which by each file's newest gate took 4308 s (median gate 222 s); never timed 4; plans equal to the recorded one 1 of 21.
