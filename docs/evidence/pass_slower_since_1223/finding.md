# SEL-350: what made a factory pass twice as slow from 2026-12-23

**Mostly work that grows with the queue and the records, not seldon's code.** Three causes are measured and explain about 24 of the added 35 s. About 11 s are not explained.

| Cause | Added s | Share | How sure |
|---|---|---|---|
| More tasks waiting for a date, each looked at again on every pass (2 to 3, then 6 to 8) | about 11 | 31 % | Cost per task measured; the count is from the record |
| Factory's own launch premise reads more: its transcripts and dispatch logs grew (5 to 6 s), and its code got slower (about 2 s) | about 7 | 20 % | Both timed on the files as they stood |
| The machine was a little busier, also among the passes at a load of 30 or less | about 4 | 12 % | From a fit; weak |
| A larger event store (35,800 to 45,400 lines) | about 1 | 3 % | Measured, small |
| Seldon's release moves, in the code that evaluates the queue and reviews premises | under 1 | 2 % | Timed old against new |
| **Not explained** | **about 11** | **32 %** | See the end |

The 35 s is SEL-330's: 26 s on 2026-12-22 and 61 s on 2026-12-27, at a load of 30 or less. The added seconds were measured now, at loads of 22 to 41, and carried back, so
read each as good to a few seconds. Read 2026-12-27, 23:10Z to 23:50Z. Real repositories were only read: no pass, launch, lock or filing was made.

## 1. When it changed

`by_release.py`, launching passes at a load of 30 or less:

| Release | From | Passes | Median s (quartiles) | Median load |
|---|---|---|---|---|
| `0429ec9d` | 12-14 06:11Z | 16 | 61 (56 to 76) | 6.9 |
| `08a0e2d7` | 12-15 18:15Z | 30 | 51 (41 to 73) | 6.6 |
| `fe1cda8b` | 12-18 12:12Z | 50 | 19 (17 to 26) | 5.2 |
| `cbd9b0bd` | 12-21 18:15Z | 27 | 26 (21 to 31) | 12.9 |
| `70635814` | 12-23 01:40Z | 3 | 57 | 23.3 |
| `f1c08b3d` | 12-23 06:29Z | 4 | 91 | 16.1 |
| `3aa0d9ec` | 12-23 12:16Z | 3 | 48 | 19.9 |
| `8cc96b07` | 12-23 20:12Z | 5 | 52 (44 to 85) | 20.4 |
| `0c288196` | 12-25 00:43Z | 8 | 99 (94 to 116) | 18.6 |
| `13a4c86b` | 12-25 16:46Z | 15 | 77 (60 to 98) | 13.7 |
| `ac6d4b5f` | 12-27 13:51Z | 19 | 73 (56 to 93) | 17.5 |

- **2026-12-22 was the end of a fast week, not the normal level.** From 12-14 to 12-18 a pass took 51 to 61 s at a load near 7.
- **There is no clean step at the release move of 12-23T01:40Z.** The last passes on the old release already took 31, 35 and 53 s (21:01Z to 22:59Z). Passes on the
  first three new ones took 30 to 57 s, apart from the first launch below and two that did long work before their claim. Three to five passes a release are too few to say more.
- **The first launch after a release move is a cost of its own.** The pass tries the launch line's limits again, inside the time measured: 133 to 211 s on each of the four
  moves of 12-23, and in 12 of the 16 moves since 12-21. Leaving those passes out changes the daily medians by 1 s at most.

## 2. What the three steps do, and what each grows with

| Step | What it runs | Grows with |
|---|---|---|
| `premise_review` | Per task: `git` on squiddy and seldon and their settings (0.4 s), the task's own check (0.03 s), then for a waiting task **three full copies of the event store in memory** (0.5 to 0.9 s each) in `_premise_timeouts`, `_premise_wait_expired` and `_premise_wait` | Waiting tasks, times the store's size |
| `evaluate_queue` | Per candidate about 0.95 s, most of it `governing_unverified`, which parses `seldon.yaml` again for each candidate and several times within one. Tasks that are no candidates cost nothing. About 6 s are fixed | Candidates; a waiting task is one |
| `launch_gates` | Factory's `cost_manager.py status`: every Claude Code transcript written since the allowance week opened, that week's dispatch logs, seven days of dispatch logs again, and every repository's event store | What the machine's sessions wrote that week |

A review of a waiting task took 2.0 to 2.3 s at the median in real passes (1,074 reviews of the eight that waited longest) and 2.5 s in SEL-330's launching ones. With its evaluation it costs about 3.4 s on every pass until its date.

**Seldon's own passes run the same launch premise.** `cost_manager.py status` is the project premise of factory, seldon, squiddy, critical-thinking-ai and aacps-ai-policy.
In seldon, `launch_gates` is 10 s of a median 42 s for a pass that launches nothing (273 passes) and 22 s in one that launches (26). Seldon has two waiting tasks, at 1.4 s each.

**Waiting tasks per day,** from the store (`fit.py`, passes at a load of 30 or less):

| Day | Passes | Median s | Waiting, mean | Candidates, mean | Load, mean |
|---|---|---|---|---|---|
| 12-20 | 37 | 18 | 1.5 | 3.0 | 6.8 |
| 12-21 | 26 | 22 | 2.0 | 3.5 | 10.4 |
| 12-22 | 22 | 25 | 2.6 | 4.8 | 15.7 |
| 12-23 | 13 | 49 | 4.9 | 7.9 | 21.0 |
| 12-25 | 10 | 105 | 6.1 | 17.9 | 18.2 |
| 12-26 | 14 | 76 | 7.9 | 9.4 | 14.9 |
| 12-27 | 23 | 68 | 5.8 | 8.0 | 17.3 |

The extra ones are readings filed days or weeks early, such as FAC-539 (due 2027-01-05), FAC-620 (2027-01-08) and FAC-639.

**What the launch premise read,** with today's factory code on the files as they stood (`gate_input.py`, two rounds, load 36 to 41):

| Moment | Transcripts, MB | Seven days of logs, MB | Seconds |
|---|---|---|---|
| 12-20 12Z | 97 | 290 | 2.2 and 2.8 |
| 12-22 12Z | 311 | 249 | 3.8 and 4.8 |
| 12-23 12Z | 614 | 382 | 6.5 and 7.8 |
| 12-25 18Z | 1,668 | 760 | 15.4 and 20.2 |
| 12-26 12Z | 556 | 1,065 | 6.7 and 9.7 |
| 12-27 12Z | 792 | 1,125 | 9.0 and 10.9 |

It climbs through each allowance week and drops when the week resets, Saturdays at 02:00Z. That fits an older drop too: passes that launched nothing fell from 32 to 13 s
(10th percentile) around the reset of 12-19, with one waiting task before and after and no release move.

## 3. Old code against new, on the same input

Trees made by `git archive` under `$TMPDIR`, run in turn against factory as it stood tonight.

| Compared | Before | After | Load |
|---|---|---|---|
| `evaluate_queue`, `cbd9b0bd` and `ac6d4b5f`, CPU s | 16.9, 12.4, 12.8 | 15.2, 13.5, 13.4 | 23 to 34 |
| The same, wall s | 18.7, 13.8, 14.1 | 17.9, 14.8, 15.9 | |
| One premise review without its bookkeeping, CPU s | 0.61, 0.61, 0.41 | 0.52, 0.62, 0.66 | |
| Factory's launch premise, factory's code of 12-22 20:00 EST and of tonight, wall s | 20.5, 20.2 | 22.6, 21.9 | 23 to 27 |

- The review's bookkeeping functions are identical in the two releases (compared by hash), so they were not timed old against new.
- `ac6d4b5f` holds every change of the releases of 12-23, so those were not timed one by one.

## 4. Which account holds, and what would refute it

**The account:** a pass does the same work again for each waiting task and for each byte written that week, and both grew from 12-22 on.

**How each share was made**
- Waiting tasks: 3.2 more, at 2.5 s to review and 0.95 s to evaluate, is 11 s.
- Launch premise: 5.2 to 6.1 s of reading and 1.7 to 2.1 s of code, 7 to 8 s.
- Load: 1.0 s for each unit of load (standard error 0.26), times 4.1 units, is 4 s.

**What speaks against it**
- **Counts and dates rose together, so the fit cannot tell them apart.** Seconds on waiting tasks and load give R² 0.59; load and "after 12-23 01:40Z" give 0.62. With all
  three, the date takes 31 s (standard error 8) and a waiting task 3.2 s (1.7). The 3.2 s agrees with the direct measurement; the 31 s holds all else that changed then.
- I compared passes just before and after a task began or ended its wait (`at_each_change.py`). That came out too noisy to use: -11 to +33 s over five changes, because
  a pass whose lanes are full reviews nothing.

**It would be refuted** if the waiting tasks reach their dates, or a fix stops reviewing them, and the time from lease to claim at like load does not fall by about 3 s for each.

**The unexplained 11 s.** They lie in steps nobody timed before 12-26: `land_kept_work`, `sweep`, `push`, `seal`, `main_red_regate` and the time under `pass`, about 18 s of
a launching pass today. They write, so I did not run the old ones for comparison. Factory also went to two lanes on 12-25 (FAC-616), which I did not separate; the rise began before
that. The one reading that would separate them is the step rows at like load before and after the waiting tasks are gone: what then remains above 26 s is not theirs.

## Files

- `by_release.py`: the time per release.
- `queue_by_day.py`: the counts beside passes that launched nothing.
- `fit.py`: the fit and the day table.
- `at_each_change.py`: the comparison that was too noisy, and `--list`.
- `time_reads.py`, `time_parts.py`: the timings of seldon's code. `gate_input.py`: the launch premise's reading.

The method for telling code from load is an interleaved comparison on one input, read in CPU seconds.
