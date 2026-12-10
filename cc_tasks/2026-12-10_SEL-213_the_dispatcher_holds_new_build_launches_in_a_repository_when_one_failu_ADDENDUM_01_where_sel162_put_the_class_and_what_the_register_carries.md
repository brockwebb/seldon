# ADDENDUM 01 to 2026-12-10_SEL-213_the_dispatcher_holds_new_build_launches_in_a_repository_when_one_failu: where SEL-162 put the class, and what the register carries for a window

**Author:** OODA knowledge source on 9b2e3ae0 (AD-038-R16)
**Date:** 2026-12-09
**Source:** SEL-162's RESULT (`cc_tasks/2026-12-06_SEL-162_a_fix_for_a_fault_that_has_recurred_launches_ahead_of_other_work_as_a_class_named_once_in_configuration_RESULT.md`) and HEAD as merged (`f0db82cb`).

SEL-162 has merged. Its RESULT and the code it landed change four things this task names. None changes the task's
rule; each changes where the work goes or what it reads.

## 01.1 The pass's order and records live in `seldon/commands/dispatch.py`

The task's Part A step 1 and its Touches line place the pass in `seldon/core/dispatch.py`. At HEAD:

- `evaluate_queue` (line 255), `pass_alarms` (line 319) and `_fix_first_records` (line 330) are in
  `seldon/commands/dispatch.py`. `evaluate_queue` builds the fix class and calls `D.fifo(rows, lane, first=..., fixes=...)`.
- Only `fifo` (line 3563) is in `seldon/core/dispatch.py`.

SEL-162 recorded `seldon/commands/dispatch.py` as "outside the Touches line". The hold is read and recorded in the same
pass. So read step 1's "where `evaluate_queue` and `pass_alarms` order and record a pass" as `seldon/commands/dispatch.py`.
Expect to change that file, and name it in the RESULT's "Outside the Touches line" if the header is not amended.

## 01.2 The hold cannot sit in `_launch_gates`

`_launch_gates` (`seldon/commands/dispatch.py` line 4227) ends the whole pass before any launch. The stale-reach-table
hold (the other AD-034 ADDENDUM 35, below) uses it. A hold there would also stop the fix class and the lane, and step
2 forbids that. The hold filters ordinary build rows after `evaluate_queue` has judged the fix class. It does not stop
the pass.

## 01.3 Keep `fifo`'s signature; the stubs break on it

SEL-162 added `fixes=` to `fifo`. That broke six tests across three files whose harnesses stub `D.fifo` with the old
signature (`test_sel086_part_a`, `test_sel083_held_reservation_remedy`, `test_sel075_parallel_ruling`, fixed in
`cdd1b496`). The task also says not to change the order SEL-162 and ADDENDUM 30 set. So apply the hold as a filter
on `fifo`'s output in `evaluate_queue`, not as a new `fifo` argument. If the signature must change, run those three
files before the gate does.

## 01.4 The register reader drops what a window needs

Step 3 says to reuse SEL-162's register reader. `fix_first.read_register` keeps only `{id, tasks}` (`instance_tasks`)
per key, and it skips candidate groups (FAC-272). A count inside a window needs more. In factory's
`state/failure_classes.json` as of 2026-12-09, each failure class also carries:

- `instance_list`: one row per instance, `{repo, code, line, at, key}`, where `at` is ISO UTC;
- `fix_list`: `{repo, code, date, change, ...}`;
- `cause`: `{filed, in_place, ...}`;
- `first` and `last`.

Make these changes:

- Extend the reader so it also returns each class's instances, with `at` and `repo`. `judge`'s result for every
  SEL-162 test must stay as it is, and `tests/test_sel162_a_recurring_faults_fix_launches_first.py` must still pass
  22 of 22.
- Count only failure classes, never candidate groups. SEL-162's replay found that 10 of the 15 claims it refused were
  candidate keys with 0 failures.
- An unreadable register already has a reason, `fix_first.REGISTER_UNREADABLE`. The hold's "unreadable, named in the
  pass record" uses the same reading, with no second reader.

**Not decided by the task:** whether "in that repository" counts the class's instances from every repository or only
those whose `repo` is this one. The register is cross-repository: `kind:regate:fail` has instances in factory,
critical-thinking-ai, squiddy and seldon. Decide this in the AD-034 addendum, with its reason. Run the step 4 replay
both ways and give both counts in `replay.md`.

**For "a fix for it has merged":** the register gives `cause.in_place`, which is when the cause's fix took effect. It
also gives `instances_since_cause`, which is the recurrence after the fix. A merged fix whose class keeps recurring
does not end the hold under the task's rule as written ("whichever is first"). Say in the addendum whether
`cause.in_place` is the merge the rule means.

## 01.5 Name the governing addendum by file, and number the new one past 35

There are two files numbered AD-034 ADDENDUM 35:

- `docs/design/AD-034_ADDENDUM_35_a_fix_for_a_fault_that_has_recurred_launches_after_finished_work_and_before_the_rest.md`
  (SEL-162, the one this task's Governing line means);
- `docs/design/AD-034_ADDENDUM_35_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_holds_new_launches_once_the_table_is_stale.md`.

Cite the first by its file name. At HEAD, 36 is the lowest unused AD-034 addendum number (37 and 38 exist). Check again
at writing, because another session may take it.

## 01.6 The gate red SEL-162 met is not this task's

SEL-162's first merge was blocked `regate_red` by
`tests/test_dispatch_parallel.py::test_a_supervisor_killed_alone_has_its_orphaned_session_terminated`. That test is
issue a639de6e. It failed on SEL-136 too, and it passes alone. If it reds this task's gate, cite a639de6e. Do not
change `_reap_stale`.
