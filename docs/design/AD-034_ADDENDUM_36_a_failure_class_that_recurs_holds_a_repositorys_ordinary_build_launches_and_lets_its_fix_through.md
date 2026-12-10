# AD-034 ADDENDUM 36: a failure class that recurs holds a repository's ordinary build launches, and lets its fix through

**Date:** 2026-12-10. **Status:** Accepted. Decided in the task that builds it, SEL-213
(`cc_tasks/2026-12-10_SEL-213_the_dispatcher_holds_new_build_launches_in_a_repository_when_one_failu.md` and its
ADDENDUM 01), from the after-action of 2026-12-06 (SEL-157, report section 9, proposal 3). The operator may override
it afterwards.
**Amends:** DN-006 decision 2 (the criteria): a nineteenth criterion, c19.
**Reads, does not amend:**
`docs/design/AD-034_ADDENDUM_35_a_fix_for_a_fault_that_has_recurred_launches_after_finished_work_and_before_the_rest.md`
(SEL-162: the recurring-fix class and its register); AD-034 ADDENDUM 30 (finished work goes first); AD-038-R40 (the
coordination lane); the stop file (`dispatch.stop_file`, c8).
**Code:** `seldon/core/recurring_hold.py`; `seldon/core/fix_first.py` `read_register` (`classes`);
`seldon/core/dispatch.py` `load_dispatch_config`, `first_refusal_reason`, `REFUSAL_REASONS`;
`seldon/commands/dispatch.py` `evaluate_queue`, `_recurring_hold`, `_recurring_hold_records`, `_stuck_refusals`.
**Config:** `seldon.yaml` `dispatch.recurring_class_hold`. **Tests:**
`tests/test_a_recurring_class_holds_build_launches_but_not_its_fix.py`.
**Evidence:** `docs/evidence/recurring_class_hold/` (`observed.md`, `red.txt`, `replay.py`, `replay.out.txt`,
`replay_grid.out.txt`, `replay.md`).

## 1. Why

Over 2026-12-01 to 12-06 nothing stopped a line except the operator: one stop by him (the stop files, 2026-12-06
02:42Z), none by the machine, while fixed classes recurred 24 times between a fix's filing and its landing (report
sections 3 and 9). The one machine stop, the stop file, holds every launch, the fix too. SEL-162 orders the fix first;
this is the other half: while one class keeps recurring, new ordinary build work waits and the fix goes.

## 2. Prior art

- Jidoka. Sugimori et al. 1977 (held as `factory_kg:sugimori1977tps`, p. 557): "to make the equipment or operation
  stop whenever an abnormal or defective condition arises", and (p. 557) "It will only be necessary to make
  improvements by directing attention to the stopped equipment and the worker who did the stopping." Factory F-080
  names it: "stopping the line when defects appear and resuming only once their cause is fixed". Notes:
  `docs/reviews/2026-12-06_after_action/evidence/published_work_notes.md` A21.
- The andon. Graban 2026 (held, secondary; quotes Toyota's 1992 booklet, not held): the line "only stops if the
  problem isn't resolved"; his test of a stop mechanism, "whether anyone used it in the past month". Notes A22. Ohno's
  book: **requires verification** (catalogued, no copy).
- An error-budget policy. Google, SRE workbook appendix (held as
  `factory_kg:google_sre_workbook_error_budget_policy`; authors and year **require verification**): past the budget
  over a window, "halt all changes and releases"; and "Halting change is undesirable; this policy gives teams
  permission to focus exclusively on reliability". Here the halt is of new ordinary builds, and the reliability work
  (the fix class) goes on. Notes A35.
- A trip on a count of failures inside a moving window, as in a circuit breaker (Nygard, *Release It!*): **requires
  verification**, not held.
- The count is the register's own measure: distinct tasks per class (`instance_tasks`), which SEL-162 also reads. Only
  failure classes count, never candidate groups (factory FAC-272).

## 3. Ruling

<a id="AD-034-ADDENDUM-36-SEL-213"></a>Amendment 36.1: with `dispatch.recurring_class_hold: {count, window_h, scope}`
set, a failure class is held when factory's register (the one `dispatch.recurring_fix_first.register` names, read by
`fix_first.read_register`, no second reader) shows at least `count` distinct tasks with an instance of it inside the
last `window_h` hours. While any class is held, every ordinary candidate carries c19, not ok, so no ordinary build
launches. Not ordinary, and so not held: the coordination lane, finished work waiting to land (the `first` set
`fifo` is given), and every member of the recurring-fix class (AD-034 ADDENDUM 35). A member for a class other than
the held one goes too: ADDENDUM 35 defines ordinary work as everything outside those tiers, and a fix for a recurring
fault is reliability work either way. The hold is a filter on `fifo`'s output in `evaluate_queue`, so the order SEL-162
and ADDENDUM 30 set is unchanged, and both passes and every status view see it.

Amendment 36.2 (scope): `scope: repository` counts only instances whose `repo` is this repository
(`qc.repository_name`). A line stops for an abnormality on that line, and the register is cross-repository:
`kind:regate:fail` has instances in four. `scope: all` is offered and refused by the data: at 3 in 6 h it held 35 to 40
per cent of every repository's build launches (`replay.out.txt`), over the task's bound of a fifth.

Amendment 36.3 (the end): the hold ends by code, whichever comes first: the class's count inside the window falls
below `count` (`count_below`), or its fix took effect (`fix_merged`). "A fix has merged" is read as the register's
`cause.in_place`, when the cause's fix took effect: only instances after it count. So a fix whose class keeps
recurring is held again on the recurrences after it (factory's `instances_since_cause`), which is the reading the
task's rule needs for a fix that did not work. `later_causes` carry no `in_place` and are not read.

Amendment 36.4 (the record): one `dispatch_recurring_class_hold` per pass in which the hold starts, ends, or changes
the classes or tasks it holds, naming the classes, their counts, `count`, `window_h`, `scope` and the tasks held; for
an end, which ended it. Never one per pass while nothing changes (DN-006 decision 7). A task c19 alone holds is not
counted by the stuck streak, for the same reason. Nothing on a dry run.

Amendment 36.5 (fail open): a project without the key launches exactly as before. An unreadable register holds
nothing, and one record (`state: unreadable`, with the error) names it, and one more when it is read again. The hold
is refused at load without `recurring_fix_first` and its `register`: without the class, the hold would stop the fix
too, which is the stop file's defect.

Amendment 36.6 (lifts nothing): the hold never reads, writes or removes the stop file; c19 is added to a row and never
replaces a criterion, so a task another criterion holds stays held by it.

Amendment 36.7 (the values): seldon sets `count: 3`, `window_h: 6`, `scope: repository`, from the replay grid
(`replay_grid.out.txt`; counts 3 to 10, windows 6 to 48 h). The rule for choosing: of the settings that hold at most a
fifth of any repository's build launches in the window, the one that prevents the most recurrences. 3 in 6 h prevents
5 (4 for counts 4, 5 or 6 in 6 h; 0 for 8 or 10), and holds 10 per cent of seldon's build launches and 16 per cent of
factory's. Wider windows cross the fifth (3 in 12 h: factory 30 per cent). Three is also the first count past SEL-162's
`min_seen` of 2: a class that recurred once more after it became a recurrence.

## 4. Predicted and refuted by

Replayed over 2026-12-01 to 12-06 (`replay.md`): the machine would have placed 6 stops (seldon 2, factory 3,
squiddy 1, critical-thinking-ai 0), against the operator's 1; held 29 of 284 build launches; and of the 27
recurrences after the threshold, 5 fell on a task whose first launch the hold would have held (an upper reading: a
held task runs later and may meet the class then).

The numbers that show it worked, from the records: `dispatch_recurring_class_hold` records with `state: started`
against operator stops, per week; and recurrences after the threshold, from the register. Refuted if, over the first
full week with the key on, the share of seldon's build launches held exceeds a fifth, or recurrences after the
threshold on tasks launched during a hold are not fewer than on tasks launched outside one.
