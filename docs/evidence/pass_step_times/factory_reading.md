# SEL-330: the reading SEL-314 asked for, from factory's first 20 launching passes

**No single step takes factory's pass time. SEL-314's hypothesis is refuted by its own limits.** The largest step's share of the time from the lease to the first claim is
28.5 % at the median. The limits were above 50 % (holds) and no step above 30 % (refuted).

**It is close to the limit.** In 8 of the 20 passes the largest step was above 30 %; in none was it above 50 %.

**SEL-314 also said what a refutation would mean: the load is the whole account, and no change to a pass would shorten it. This record does not support that part.** See "The load".

Read 2026-12-27T17:30Z, load 21 on 10 cores. Factory's 20 passes ran from 2026-12-26T20:09Z to 2026-12-27T17:16Z. The journals and event stores were only read.

    python docs/evidence/pass_step_times/read_steps.py /Users/brock/GitHub/factory/.seldon/lock_journal.jsonl --first 20
    python docs/evidence/pass_step_times/factory_shares.py /Users/brock/GitHub/factory

The second prints what the first rounds or leaves out: unrounded shares, the load, and the days before SEL-314.

## Predicted and actual

| | Predicted | Actual |
|---|---|---|
| Largest step's share, median of 20 passes | above 50 % | 28.5 % (25 % to 48 %) |
| Refuted if | no step above 30 % | the highest single step is `premise_review`, 25.2 % at its own median |
| Which steps | one or two hold more than half | three nearly equal ones hold 73 % together |
| On what day | "a loaded day" (median load at launch 80 on 2026-12-25) | median load 24, from 5 to 79 |
| The sensor: steps against `held_s` | within 5 % or 1 s | 224 holds, 0.031 s apart at most |

**The loaded-day condition was only partly met.** In the 8 passes at a load above 30, the largest share is 33.5 % at the median, between the two limits. In the 12 at 30 or
less it is 28.2 %. The verdict is on the 20 passes, as SEL-314 set it.

## Where factory's time goes

Lease to claim: 66.7 s at the median.

| Step | Median share | Largest in |
|---|---|---|
| `premise_review` | 25.2 % | 9 passes |
| `launch_gates` | 23.1 % | 6 |
| `evaluate_queue` | 22.1 % | 4 |
| `land_kept_work` | 5.1 % | 0 |
| `sweep` | 3.6 % | 0 |
| `filing_lock_wait` | present in few passes | 1 |

A pass reviews the premises of 7 tasks at the median before it claims one, at 2.5 s each. That is a count from the rows; why each costs that was not looked into.

| Pass (UTC) | Lease to claim, s | Largest step | Share | The three together | Load at launch |
|---|---|---|---|---|---|
| 12-26 20:09 | 69.7 | `premise_review` | 32.8 % | 78 % | 20.01 |
| 12-27 01:28 | 71.3 | `evaluate_queue` | 27.0 % | 71 % | 17.2 |
| 12-27 05:05 | 37.5 | `premise_review` | 28.7 % | 73 % | 5.02 |
| 12-27 11:56 | 55.7 | `launch_gates` | 29.3 % | 74 % | 14.82 |
| 12-27 12:47 | 63.7 | `premise_review` | 48.1 % | 81 % | 30.26 |
| 12-27 13:05 | 56.0 | `launch_gates` | 26.8 % | 76 % | 24.76 |
| 12-27 13:32 | 81.4 | `evaluate_queue` | 31.2 % | 80 % | 45.21 |
| 12-27 13:39 | 62.5 | `premise_review` | 26.6 % | 75 % | 30.21 |
| 12-27 14:01 | 50.2 | `premise_review` | 28.1 % | 72 % | 11.05 |
| 12-27 14:18 | 86.2 | `evaluate_queue` | 25.2 % | 72 % | 26.08 |
| 12-27 14:25 | 56.8 | `filing_lock_wait` | 33.2 % | 40 % | 11.28 |
| 12-27 14:32 | 93.9 | `premise_review` | 39.6 % | 79 % | 31.02 |
| 12-27 15:07 | 42.0 | `evaluate_queue` | 25.8 % | 72 % | 8.15 |
| 12-27 15:19 | 51.0 | `premise_review` | 28.3 % | 71 % | 22.96 |
| 12-27 15:24 | 131.8 | `premise_review` | 35.8 % | 75 % | 32.28 |
| 12-27 15:33 | 87.1 | `launch_gates` | 27.8 % | 54 % | 78.84 |
| 12-27 16:07 | 58.8 | `premise_review` | 27.2 % | 73 % | 20.17 |
| 12-27 16:34 | 140.9 | `launch_gates` | 25.4 % | 65 % | 58.75 |
| 12-27 16:45 | 259.5 | `launch_gates` | 47.5 % | 59 % | 45.27 |
| 12-27 17:16 | 109.2 | `launch_gates` | 38.5 % | 76 % | 23.36 |

## The load

Within the 20 passes the load matters a great deal: the rank correlation of load and lease-to-claim time is 0.82.

It is not the whole account. At like load, factory's passes take more than twice what they took a few days earlier:

| Day | All launching passes: count, median s, median load | Load 30 or less | Load 15 or less |
|---|---|---|---|
| 2026-12-20 | 40, 19, 5.3 | 39, 19, 5.2 | 36, 18, 5.1 |
| 2026-12-21 | 28, 22, 8.5 | 28, 22, 8.5 | 20, 20, 6.4 |
| 2026-12-22 | 28, 28, 16.1 | 24, 26, 13.1 | 13, 23, 9.9 |
| 2026-12-23 | 31, 62, 31.9 | 15, 51, 20.4 | 2, 81, 12.6 |
| 2026-12-24 | 27, 147, 47.2 | 2, 68, 22.2 | none |
| 2026-12-25 | 45, 198, 79.6 | 10, 105, 18.6 | 2, 91, 9.5 |
| 2026-12-26 | 34, 109, 49.2 | 14, 76, 13.5 | 9, 62, 12.3 |
| 2026-12-27, to 17:30Z | 19, 69, 24.8 | 11, 61, 17.2 | 5, 54, 11.1 |

- The one pass of the 20 at a load near 5 took 37.5 s. On 2026-12-20 the median at that load was 18 s.
- **What this cannot say:** which step grew. No step was timed before 2026-12-26. The growth shows from 2026-12-23.
- **Its limits:** the load is one reading, taken at the launch, after most of the pass is over; the cells at 15 or less from 2026-12-23 on hold 2 to 9 passes; and the
  cuts at 30 and 15 are mine, chosen to compare days, not limits of SEL-314.

## The three journals

| | factory | seldon | squiddy |
|---|---|---|---|
| Launching passes with step rows | 20 (the first 20) | 18 (all there are) | 14 (all there are) |
| Lease to claim, median | 66.7 s | 121.6 s | 40.2 s |
| Largest step's share, median | 28.5 % | 66.6 % | 49.4 % |
| From, to | 25 %, 48 % | 33 %, 89 % | 39 %, 89 % |
| Largest in | `premise_review` 9, `launch_gates` 6, `evaluate_queue` 4, `filing_lock_wait` 1 | `release_step` 9, `launch_gates` 6, `premise_review` 2, `session` 1 | `launch_gates` 13, `filing_lock_wait` 1 |
| Load at launch, median | 24.1 | 14.1 | 25.3 |

- **The hint in the task did not carry over.** `launch_gates` led in 6 of the first 7 passes of seldon and squiddy, and leads in 6 of factory's 20.
- **Seldon's own passes do have one large step,** but it is one factory cannot have. `release_step` builds, smokes and promotes a release only when the project is seldon's own
  checkout (`_release_step`, `seldon/commands/dispatch.py`). It is the largest in 9 of 18, and no one step leads in all.
- Squiddy's 49.4 % is between the limits, over fewer than 20 passes.
