# SEL-334: the prediction, written before the code and the replay

From the task, with the containment test as it stood on 2026-12-26 (plain ancestry, before SEL-333):

| Ring | Predicted | Why |
|---|---|---|
| squiddy SQ-285, 13:54 | rung | its release was `current` since 13:41:33 and c20 still failed |
| factory FAC-678, 18:22 | not rung | factory's link moves at a trial, and none for that release had run |
| squiddy SQ-288, 20:25 | not rung | SEL-325 was open |
| squiddy SQ-288, later | rung on its third full pass after 21:05:16 | its release had arrived and c20 still failed |

With SEL-333's containment test (on main now): SQ-285 and SQ-288 are launched instead of rung.

Refuted by a ring removed for a task no later pass could have cleared, or a ring kept for one whose ending event was ahead.
