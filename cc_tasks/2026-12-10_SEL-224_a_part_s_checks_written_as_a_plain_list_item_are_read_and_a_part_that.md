# SEL-224: a Part's checks written as a plain list item are read, and a Part that declares no check opens no check_unrunnable huddle

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-10. **Authored by:** factory OODA-372 (the coordinator's check-in), from the hold SEL-213 placed on seldon's build queue at 2026-12-10T05:10:31Z.
**Governing:** AD-037-R1, AD-037-R22 (SEL-058: a bare marked line in a Part is read), AD-037-R24, AD-034-R26 (a return's merge evidence is the project's gate), SEL-167's RESULT (the finish announcement), AD-034 ADDENDUM 36 (SEL-213: the recurring-class hold); `~/GitHub/CLAUDE.md` sections 5 and 16.
**Prior art:** internal. SEL-058 met the same gap for a bare `check:` line at column 0 (hazbrief HB-221, HB-222) and chose to read it, not refuse it; this task follows that decision for the list-item form. SEL-065's `parts_section_refusal` is the registration refusal for checks no Part owns. The fail-safe default of AD-034-R26 (an absent check denies) is why a check nobody reads is a defect.
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: two functions in two modules and one test file, the size of SEL-167 (one reader change plus one finish change).
**Parts:** A 1.0.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: how a Part's checks are read and announced).
**Exclusive:** no
**Touches:** seldon/core/stations.py, seldon/commands/dispatch.py, tests/test_a_parts_plain_list_checks_are_read_and_a_part_with_none_opens_no_huddle.py, docs/evidence/part_checks_read/
**Failure class:** kind:huddle:check_unrunnable | seen before: 9 (seldon:QC-002, seldon:SEL-006, seldon:DESK-003, critical-thinking-ai:CTAI-033R2, seldon:SEL-164, seldon:SEL-170, seldon:SEL-215, seldon:SEL-210, seldon:SEL-216) | cause: four of today's five instances are no failed check. Three are Parts that declare no check: the returns SEL-164 and SEL-210, whose template leaves Part A without a check by design (AD-034-R26), and the authored SEL-170. SEL-167's finish opens a `check_unrunnable` huddle for such a Part (`checks_unrunnable: []`, `parts_with_no_check_run: ["A"]`). The fourth is SEL-215, whose two checks are list items with no `Acceptance:` label, which `part_criteria` does not read (`checks: []` at its Stop gate) (record: seldon .git/seldon/events.jsonl lines 23334, 23488, 23498, 23658; seldon cc_tasks/2026-12-10_SEL-215_the_ceilings_in_seconds_inside_seldon_s_tests_that_drive_real_processe.md lines 96 to 97) | change: removes the cause | sfv: none (a reader that missed a list form and an announcement that counted a Part with nothing to run; no pipeline state was lost, invented or superseded)

## Why

SEL-213's hold started on seldon at 2026-12-10T05:10:31Z on `kind:huddle:check_unrunnable` (5 tasks in 6 h). By
05:54Z it held seven ordinary build tasks (SEL-214, SEL-217, SEL-218, SEL-219, SEL-220, SEL-222, SEL-223). No fix for
the class was queued, so only time would end the hold. Four of the five instances that started it were not checks
that failed to run:

- SEL-164 and SEL-210 are returns written by `seldon cc return`. Their `## Part A: apply it` carries no check on
  purpose: the merge's evidence is the gate (AD-034-R26). SEL-167 counts "a declared Part that has no checks at
  all" as not run and opens a huddle for it. So every return that finishes adds one instance, and three returns in
  6 h hold seldon's queue.
- SEL-170 is an authored task whose Part A has no check either.
- SEL-215 wrote ``- `check: test -s ...` passes.`` twice under its Part, with no `Acceptance:` label above them.
  `part_criteria` reads labelled lists and bare column-0 lines (SEL-058), not an unlabelled list item, so its Stop
  gate recorded `checks: []`. Its author's checks were never run. SEL-214, SEL-217 and SEL-218 are filed the same
  way and are still open. OODA-372 wrote an addendum on each one telling its session to run its checks by hand.

The fifth instance, SEL-216, is a real unrunnable check: its session stopped at its stop condition before writing
the test file its check names. This task does not change that case.

## Part A: read the list form, and keep the announcement for checks that could not run

1. Read SEL-058's and SEL-167's RESULTs, `stations.part_criteria`, `stations.bare_marked_lines`,
   `criteria.acceptance_criteria`, `dispatch._unrunnable_reading` and `dispatch._announce_unrunnable`. Check that the
   readings above still hold on main, using the four Stop gate events those huddle lines name. Write what you find
   to `docs/evidence/part_checks_read/observed.md`.
2. Tests first, red, in `tests/test_a_parts_plain_list_checks_are_read_and_a_part_with_none_opens_no_huddle.py`,
   with planted task texts and planted finishes and no model calls:
   - A Part whose section holds ``- `check: CMD` passes.`` with no label yields `CMD` from `part_criteria`, once.
   - A premise line (`- premise: ... | check: ...`) inside a Part is not read as a check.
   - A line in a fenced block is not read as a check.
   - A labelled list and a bare line are still read as before.
   - `unowned_checks` and `parts_section_refusal` see the new form the same way.
   - A finish whose Parts declared no check opens no `check_unrunnable` huddle.
   - A finish whose Parts declared no check still carries `parts_with_no_check_run` on `dispatch_finished`, as now.
   - A finish with a declared check that could not run still opens the huddle, with the same payload SEL-167 gave
     it (SEL-216's `check_unrunnable_missing_file` case).
   - SEL-167's own tests still pass.
3. Make them pass.
   - In `stations.py`, add the unlabelled list-item form to the Part reader beside `bare_marked_lines`, following
     SEL-058's reasoning.
   - In `dispatch.py`, open the huddle only when a check was declared and did not run: `checks_unrunnable` is not
     empty, or a Part declared checks and none of them recorded pass or fail.
   - Do not refuse anything at registration that is not refused today.
   - Run the tests this change touches (`test_sel058*`, `test_sel065*`, `test_sel167*`, the new file), not the
     whole suite.
4. Re-read every open task file in every project with a `seldon.yaml` under `~/GitHub`, using the new reader and
   reading only. Count the Parts whose checks change from none to some, and list them in
   `docs/evidence/part_checks_read/open_scan.md`. SEL-214, SEL-217 and SEL-218 are expected among them.
5. RESULT:
   - State the Failure class line again, flush left and outside a fence, with the same key and the cause as found.
   - Name the number to watch afterwards: `check_unrunnable` huddles per day whose `checks_unrunnable` is empty
     (expected 0).
   - Add a `## For factory` section saying that factory's register now counts only declared checks that could not
     run under this key, so SEL-213's hold on it reads real recurrences.

Do not: change SEL-213's hold, its configuration or its count; add a stop or a limit; edit another registered task's
file; run the whole suite.

Acceptance:
- `check: python -m pytest tests/test_a_parts_plain_list_checks_are_read_and_a_part_with_none_opens_no_huddle.py -q` passes.
- `check: test -s docs/evidence/part_checks_read/open_scan.md` passes.
