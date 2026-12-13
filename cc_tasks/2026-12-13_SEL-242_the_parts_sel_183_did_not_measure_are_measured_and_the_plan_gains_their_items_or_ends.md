# SEL-242: the parts of the dispatcher SEL-183 did not measure (release and promotion, the check-in, `ensure_installed`, the launch pass itself) are measured, and the plan gains their ordered items or ends

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-13. **Authored by:** factory coordinator, check-in OODA-393 (change 5: SEL-240 finished, the plan's twelve numbered items all closed). SEL-240's RESULT, last section, names what the plan leaves to be ordered: release and promotion, the check-in (`core/stations.py`), and SEL-239's `hooks.ensure_installed` (about 0.25 s a pass). The plan's own line after item 12 says these "will be ordered when the items above have landed". They have.
**Plan:** cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md#W13
**After:** cec24359
**Governing:** AD-041 (R7, R8: the dispatcher is migrated one seam at a time in the plan's order, set by measured seconds); the plan `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`, its closing line on release, promotion and the check-in, and its rule that an item's numbers are measured before it is ordered; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: SEL-183's measurement and its tools (`docs/evidence/sel183/tools/`, among them `junit_rank.py`, `per_test_seconds.py`, `reach_all.py`, and `docs/evidence/sel183/tools/reach_share.py`'s selection share); `docs/evidence/sel183/classification_launch.md` for the form of a class-and-stage table; the RESULTs of SEL-239 (`ensure_installed` at 2.83 s across five tests, about 0.25 s a pass) and SEL-240 (a stub launch pass costs about 5.7 to 6.4 s alone at load 9 to 11; "any further saving on the launch tests now has to come from the pass itself"); the RESULTs of SEL-219, SEL-227, SEL-238 and SEL-239 for the 10 s refutation bound. Nothing new is designed: this is SEL-183's measurement applied to the parts it left out.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: SEL-227, SEL-238, SEL-239 and SEL-240 (a measure-then-refute-or-predict task each, est. 0.5M each); this task measures and writes rows, and builds nothing.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/unmeasured_seams_release_checkin/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run only the test files named below, each alone.

## Why this task

Seams 8 to 12 were each refuted by a measurement under the 10 s bound. The plan's predicted savings came from seams 1
to 7. What SEL-183 never measured is release and promotion, the check-in, and (from SEL-239 and SEL-240) the cost a
launch pass carries before any rule runs. Either one of them holds a saving worth a seam, and the plan gains it as an
ordered item, or none does, and the plan says it has ended. Both are outcomes of this task.

## Part A: measure, then amend the plan

1. Add the row `| W13 | The parts SEL-183 did not measure (release and promotion, the check-in, ensure_installed, the launch pass) are measured and ordered, or the plan ends | W12 | - | SEL-242 | added by OODA-393 from SEL-240's RESULT |`
   to the plan's item table (use the number this file was registered under), and commit it alone.
2. From the latest whole-suite or selected gate JUnit on main (name the file and its date), list the test files of
   release and promotion (for example `tests/test_sel114_promotion.py`, `test_sel114_release_pin.py`,
   `test_sel127_release_pass.py`, `test_sel161_a_release_is_promoted_after_the_consumers_gate.py`,
   `test_a_task_runs_on_a_release_that_holds_its_change.py`) and of the check-in (`tests/test_disp001r_stations.py`,
   `test_friction001_stations_tree.py`, `test_a_serial_pass_launches_a_build_beside_its_check_in.py`, and any other
   that imports `seldon.core.stations`), with each file's test-seconds. Find the list by import, not only by name.
3. Run the costliest of those files alone, three times on the base, and record call-phase seconds and the load
   average for each run, as SEL-240 did.
4. Measure the per-pass cost of `hooks.ensure_installed` and of a stub launch pass (the 5.7 to 6.4 s SEL-240 found),
   split by stage with SEL-183's instrumented tools, so the part of a launch test that no rule seam can move is named.
5. Write `docs/evidence/unmeasured_seams_release_checkin/prediction.md`: a table of each candidate seam (its kind, port
   or rule; the tests it would retire or stand in for; their seconds; the saving net of replacements; its bound). A
   candidate under the 10 s bound is refuted here, in one line, with its numbers. A candidate above it becomes a new
   plan row `W14`, `W15`, ... in order of its saving, each with origin `added by SEL-242 from its measurement`, waiting
   on the row before it, and a plan section in the form of sections 9 to 12. If none is above the bound, add one line
   under the plan's closing paragraph: the plan's seams have ended, with the numbers and this task's code.
6. Write the W13 row's line in SEL-240's form ("Measured: task <id>, <what it found>"). Commit, then
   `seldon dispatch part-complete --part A`. The RESULT is the last commit.

Acceptance:
- `check: test -s docs/evidence/unmeasured_seams_release_checkin/prediction.md` passes.
- `check: grep -q "W13" cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` passes.

## What NOT to do

- Do not build any seam; a candidate above the bound is a plan row the next check-in files.
- Do not run the whole suite, and do not re-record the reach table.
- Do not change any file under `seldon/` or `tests/`.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`. Its first line says whether any candidate holds a saving above the bound,
names the rows added (or says the plan has ended), and gives the seconds that decided it.
