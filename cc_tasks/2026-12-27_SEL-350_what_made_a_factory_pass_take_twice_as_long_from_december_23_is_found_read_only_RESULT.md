# RESULT: SEL-350, factory's passes got slower because they repeat work that keeps growing

**The cause is mostly repeated work, not seldon's code.** Every pass looks again at each task that waits for a date, and reads again everything the machine's sessions wrote
that week. Both grew from 2026-12-22 on.

**Of the added 35 s, about 24 s are explained:**
- **About 11 s: more waiting tasks.** There were 2 to 3 on 12-22 and 6 to 8 by 12-27. Each costs about 3.4 s on every pass until its date.
- **About 7 s: factory's own launch premise,** `cost_manager.py status`. It reads more files (5 to 6 s), and factory's code for it got slower (about 2 s).
- **About 4 s: a slightly busier machine.** This is the weakest figure.
- **About 1 s: a larger event store. Under 1 s: seldon's release moves,** in the code I timed.

**About 11 s are not explained.** They lie in steps that nobody timed before 12-26.

**How sure:** the cost of each piece was measured. The split is good to a few seconds. The record alone cannot separate the waiting tasks from the date, because they rose together.

**2026-12-22 was not the normal level.** From 12-14 to 12-18 a pass took 51 to 61 s at a low load. The 26 s came at the end of a fast week.

**Done: Part A.** The finding is `docs/evidence/pass_slower_since_1223/finding.md`. No code was changed.

**Date:** 2026-12-27. **Task:** `cc_tasks/2026-12-27_SEL-350_what_made_a_factory_pass_take_twice_as_long_from_december_23_is_found_read_only.md`, no addendum.

Recall used: seldon:2026-12-26_SEL-330_the_step_that_takes_a_pass_s_time_is_read_from_factory_s_first_20_laun_RESULT, seldon:2026-12-25_SEL-314_a_pass_and_a_finish_record_how_long_each_of_their_steps_took_RESULT, seldon:2026-12-23_SEL-276_filing_cee8e866_is_answered_no_merge_gate_runs_while_a_pass_holds_the_RESULT, seldon:LESSON-004

## What a fix would change

Three fixes are worth filing, in this order. I filed none; the check-in decides.

| Fix | Where | Expected | The number that shows it |
|---|---|---|---|
| A task whose recorded wait names a later date is not reviewed again until that date, or until its file changes. The record already holds the date (`until`) | seldon, `review_launches` | About 2.5 s less for each such task: 12 to 15 s a pass today | `premise_review` in launching passes: 16 s at the median now, under 5 s after |
| The launch premise stops reading the whole week again on each pass | factory, `cost_manager.py` | Up to 10 s or more a pass, in each of the five repositories that run it | `launch_gates`: 17 s at the median in factory's launching passes, 10 s in seldon's passes that launch nothing |
| `seldon.yaml` is parsed once a pass instead of several times for each candidate | seldon, `governing_unverified` and `prior_art.settings` | Most of 0.95 s for each candidate, 5 to 8 s a pass | `evaluate_queue`: 15 s at the median now |

- **The overall number:** the median time from lease to claim at a load of 30 or less, from `factory_shares.py`. It was 61 s when SEL-330 read it and is 68 s over the whole of 12-27.
- **The refutation:** if the first fix lands and that time does not fall by about 2.5 s for each waiting task, this finding is wrong about the largest cause.
- The savings are estimates from tonight's timings, at loads of 22 to 41.

## What this means for the two filings

- **`b77fa2c8` (36 minutes with no factory launch):** partly explained. Seldon's pass is what held factory, and about a quarter of it (10 of 42 s) is the same launch premise, so
  the second fix shortens that hold. It does not answer whether the hold is needed.
- **`646834be` (two filings refused on 12-22):** not explained by this. That pass held the filing lock for about 25 minutes, far beyond anything here. SEL-276 has since moved
  merge gates out from under that lock. Premise reviews and the launch premise run after the lock is released; only `evaluate_queue` runs under it.

## Which leads held

- **The release move at 12-23T01:40Z: no.** There is no clean step there, and old and new code take the same time on the same input. The first launch after a move is slow
  (133 to 211 s on 12-23) because the pass tries its limits again, but that moves a day's median by 1 s at most.
- **Premise reviews: yes,** the largest cause. Most of each one is three copies of the whole event store in memory, not the check itself (0.03 s).
- **Stores and trees that grow: yes** for the launch premise, little for the event store.

## Limits

- **Not timed old against new:** the steps that write (`land_kept_work`, `sweep`, `push`, `seal`), because running them would have changed a real repository.
- **Not separated:** factory's move to two lanes on 12-25. The rise began before it.
- **One comparison failed:** passes just before and after a task began its wait were too noisy to read.
- **An early timing of mine was wrong and is not used:** it left out a memory that a real pass keeps, and read `evaluate_queue` at 87 s.
- The comparisons took about 8 minutes in all, more than the few the task asked for.

## Files and checks

- `test -s docs/evidence/pass_slower_since_1223/finding.md`: passes.
- Seven scripts stand beside the finding. All only read; `gate_input.py` also makes links in a scratch folder.
- No test was run, since nothing seldon runs was changed. **Files outside Touches:** none but this RESULT.
