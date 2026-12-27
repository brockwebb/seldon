# SEL-334: predicted beside actual

**What was run.** `replay.py`, over every pass of squiddy and factory between each task's registration and its launch on
2026-12-26. At each pass the changed code read only the events recorded by then. It read the stores, the pass logs and git and
wrote nothing. Output: `replay.txt`. The prediction was written first, in `prediction.md`.

| Ring | Predicted | Actual, with that day's containment test | Actual, with SEL-333's |
|---|---|---|---|
| squiddy SQ-285, 13:54 | rung | rung at 13:53:46, pass 3 | launched at its first pass, 13:43:07 |
| factory FAC-678, 18:22 | not rung | not rung: waits for the release, then for factory's trial, until 19:54:09 | the same |
| squiddy SQ-288, 20:25 | not rung | not rung: SEL-325 was `in_progress` | not rung |
| squiddy SQ-288, later | rung on its third full pass after 21:05:16 | rung at 21:19:24, its third pass after 21:05:16 | launched at 21:05:43 |

"Launched" means c20 was met at that pass; a free slot and the other criteria are not replayed.

**One wording differs.** The task says "third full pass", which would be 21:47:47. A pass that ends as
`refused: environment_in_flight` had already counted its streak: SQ-288's ring at 20:25 was the third of three such passes. So
the third pass is 21:19:24.

**The hypothesis stands.** No ring was removed for a task that no later pass could have cleared, and none was kept for a task
whose ending event was still ahead.

**How the first column could ring at all.** That day's test read the arrived release as lacking the change. The reader takes
the arrival from the promotion's record and not from the containment test, so a fault in that test still rings.
