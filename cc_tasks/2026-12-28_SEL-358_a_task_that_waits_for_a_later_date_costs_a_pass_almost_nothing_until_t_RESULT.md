# RESULT: SEL-358, a waiting task now costs a pass about 1 second instead of 7

**Now: about 0.5 s to review a waiting task and 0.6 s to evaluate it. Before: 4.3 s and 2.5 s.** Old and new code were timed in turn on factory's real queue tonight,
at loads of about 90 to 120. SEL-350's 3.4 s for both was measured on a quieter machine. In CPU seconds, which the load does not move, a review went from 2.9 to 0.4.

**The check still runs on every pass.** So a task whose check passes before its date still launches early, and nothing about which tasks launch has changed.

**A whole evaluation of factory's queue takes less than half the CPU time,** 20 s before and 8.7 s after, because each project's `seldon.yaml` is now parsed once a pass.

**Date:** 2026-12-28. **Task:** `cc_tasks/2026-12-28_SEL-358_a_task_that_waits_for_a_later_date_costs_a_pass_almost_nothing_until_t.md`, no addendum.

Recall used: seldon:2026-12-27_SEL-350_what_made_a_factory_pass_take_twice_as_long_from_december_23_is_found_read_only_RESULT, seldon:2026-12-04_SEL-137_filings_0cb59fb7_and_de4c18d2_are_answered_a_task_whose_premise_waits_gives_its_slot_to_the_next_task_in_the_same_parallel_pass_RESULT, seldon:LESSON-003

## What was done

- **Part A: the wait.** I took change (b): the event store is read once and its answer is shared by every waiting task. Copies of the store for factory's 6 waiting
  tasks went from 18 to 0.
- **Why not (a), passing the task over until its date.** It would save the last half second. In return a check that can pass early would need special handling, and a second
  premise that turns false would be found only at the date.
- **Part B: the configuration.** Each configuration file is still read every time, but the same text is parsed once a pass. A file that changes during a pass is seen at once, so
  SEL-352's fault cannot return. The evaluation also stopped asking `git` where a project lives about 18 times a candidate.
- **The rows are the same before and after:** 35 in factory and 21 in seldon. Only the free disk space differs, which moves by itself.
- **The rule** is AD-038 ADDENDUM 37, an amendment of AD-038-R27, with its record in the register.

## Predicted, and how to read it

- **The number:** the median time from lease to claim in factory at a load of 30 or less falls by about 2.5 s for each waiting task. It was 68 s over 12-27 by SEL-350's
  reading. If it does not fall, SEL-350 is wrong about its largest cause.
- **When:** once factory runs a release that holds this and has launched about ten times at a load of 30 or less, one to two days at the recent rate.
- **The command,** from the seldon checkout: `python docs/evidence/pass_step_times/factory_shares.py ~/GitHub/factory`. The second group of its day table is the passes at a load of 30 or less.
- **A caution:** factory's six waits end between 12-30 and 01-09, so the time will fall then whatever this change does. The `premise_review` step separates the two. For one waiting
  task it should drop from about 2.5 s to under 0.6 s on the first passes of the new release.

## Filing `b77fa2c8`

**It still needs its own answer.** This makes seldon's passes shorter, and with them the time they hold factory. It does not say whether seldon's pass needs to hold factory at all.

## Checks

- Both `check:` lines of Part A and Part B pass, and `after.md` is there.
- 784 tests passed and 1 was skipped, in seven runs of the files that reach the changed code. The new file has 12, and six of them failed before the change.
- **Files outside Touches:** `seldon/core/events.py` and `seldon/core/workspace_port.py`, where the two shared readings live. The addendum has another file name than the
  one in Touches, because that name states change (a). `dispatch_worktree.py` and `dispatch_lane.py` needed no change.

## Left as it is

- The model registry and lock are parsed five times for each candidate (`seldon/models.py`). They are small, and the task did not name them.
- `seldon dispatch status` runs outside a pass and still reads everything each time.
