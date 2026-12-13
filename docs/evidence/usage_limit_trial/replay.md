# SEL-237 Part A step 6: 2026-12-12 replayed over the record with the built code

Run 2026-12-13 by the SEL-237 session: `tools/replay.py` (output `replay.json`). It drives this branch's
`seldon.core.usage_limit` on a temporary record: `remember`, `hold`, `bind_trial`, `observe_trial`. The interval is
read from the registry (`refresh.usage_limit_trial_every_s` = 3600 s).

## The fixed points

- The record: written 08:40:27Z by factory OODA-382, `seven_day`, `resetsAt` 2026-12-19T02:00:00Z.
- The limit's answers, from step 2 (`before.md` section 2): refused from 08:15:52Z. Serving from his reset R. No
  reading dates R, so the replay takes the two bounds the notes give: **R = 17:15:00Z**, the latest (FCT-23: 4% used at
  12:15 EST), and **R = 13:00:00Z**, the start of "the morning" EST.
- The passes: factory every 316 s from 08:45:35Z (its median fire to fire, DIAG-010) and seldon every 300 s from
  09:11:59Z (its first pass that printed the hold).
- A trial's launch is 15 s after its claim. A refused trial finishes 21 s after its claim (both from OODA-382). A
  served trial is retired at its session's first inspection, 300 s (`poll_interval_s`) after its launch.
- Found: the record held until he renamed it at 22:10Z.

## Predicted beside found

| | R = 17:15Z | R = 13:00Z |
|---|---|---|
| trials made | 9 (8 refused, 1 served) | 5 (4 refused, 1 served) |
| trial claims, UTC | 09:41:59 s, 10:46:43 f, 11:49:55 f, 12:51:59 s, 13:56:19 f, 14:56:59 s, 15:57:27 f, 17:00:39 f, **18:01:59 s served** | 09:41:59 s, 10:46:43 f, 11:49:55 f, 12:51:59 s, **13:56:19 f served** |
| least gap between two trials | 3,600 s or more (every one) | same |
| passes held | 204 | 112 |
| retired at (replay) | 18:07:14Z | 14:01:34Z |
| **reset to retire, replay** | **3,134 s (0.87 h)** | **3,694 s (1.03 h)** |
| predicted reset to retire | at most about 1.1 h | at most about 1.1 h |
| reset to the hand's rename, found on 2026-12-12 | 17,700 s (4.9 h) | 33,000 s (9.2 h) |
| `held_s` on the event | 34,007 s | 19,267 s |
| `stale_s` on the event (from the last refused trial) | **3,974 s** | **4,154 s** |
| predicted `stale_s` | at most 3,900 s (`trial_every_s` + one poll) | at most 3,900 s |

(`s` seldon's pass, `f` factory's.)

## What the replay found

1. **Claims 2 and 3 hold.** Two dispatchers make one trial between them in each interval. No two trials are closer
   than 3,600 s. A record that no longer refused was retired 0.87 h and 1.03 h after the reset, inside the predicted
   1.1 h, where on 2026-12-12 it held 4.9 h to 9.2 h more.
2. **The `stale_s` prediction is missed, by up to 254 s in this replay.** `stale_s` runs from the last refused trial,
   recorded 21 s after its claim. The next trial is due one interval after that record. The first pass after it
   fires up to one pass interval later (316 s for factory). The trial launches 15 s after its claim, and a served
   trial is retired at its first inspection, one `poll_interval_s` (300 s) after launch. So the bound is the interval
   plus one pass interval plus one inspection interval plus the launch (3,600 + 316 + 300 + 15 = 4,231 s at these
   values), not the interval plus one poll. The prediction left out the inspection tick and the launch. The rule was
   not changed to meet the prediction. The hypothesis's refutation lines (a refused trial that bills, two trials in
   one interval, a served trial that leaves the record, a redriven task launched under a record) were not met. The
   corrected bound is what AD-038-R56's re-read of the interval reads `stale_s` against.
3. **Claim 4 (the redrive) is not in this replay.** The replay has no graph. It is shown by
   `tests/test_a_usage_limit_hold_is_tried_and_retired.py::test_a_refused_trial_holds_again_and_its_task_is_redriven_only_after_a_later_trial_retires_the_record`:
   the refused task stays blocked through the pass whose trial retires the record, and it is redriven and completed on
   the next pass. Factory's OODA-382 is released the same way on factory's first pass that runs this code: no record
   is in force there now.
4. **The cost of the hold that day under the rule**, at R = 17:15Z: 8 refused trials, which is 8 launches, about 170
   s of passes, about 80 records and 8 empty kept worktrees (from `before.md` section 1), and no token.
