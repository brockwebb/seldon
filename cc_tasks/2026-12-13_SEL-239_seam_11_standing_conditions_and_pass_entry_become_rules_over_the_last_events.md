# SEL-239: seam 11, standing conditions and pass entry become rules over the last events, the seconds they move re-read first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-13. **Authored by:** factory coordinator, check-in OODA-391 (change 3: the plan's W11 ready, none of its items open), filing the next seam of seldon AD-041's migration as OODA-388 filed seam 10 (SEL-238). Seams 1 to 7 have landed (SEL-184, SEL-187, SEL-192, SEL-193, SEL-195, SEL-196, SEL-205); seams 8, 9 and 10 were refuted by measurement and not built (SEL-219, SEL-227, SEL-238). This is the plan's seam 11, as written.
**Plan:** cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md#W11
**After:** 2b8d9a55
**Governing:** AD-041 (R1, R2, R7, R8); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "9. to 12." item 11 in full, and its rule that a landed seam changes the costs of the ones after it, so this item's numbers are re-read before it is built; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; `docs/evidence/sel183/classification_launch.md` rows 9, 10, 19, 20 and 21 (pass entry and standing conditions; row 10 names the rule over the stop's presence and the last events); the RESULTs of SEL-193, SEL-195, SEL-196 and SEL-205 (the rule-seam form: hypothesis first, rule claims moved in process, one hand-made break per moved claim, a whole-pass test kept for the wiring); the RESULTs of SEL-227 and SEL-238 (the plan's seconds were the tests' whole gate time, not the time of what the seam moves, so the bound is set on the moved reads; a refuted seam is recorded with a verdict line, a short `before_after.md`, a plan note and the W row's line). The functional-core, imperative-shell split (Bernhardt, "Boundaries", 2012) is the form AD-041 R1 names. Nothing new is designed.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: SEL-227 and SEL-238 (seams 9 and 10, est. 0.5M each) are the tasks of this shape; the plan sizes item 11 at about 45 gate seconds.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, tests/test_dispatch_launch.py, tests/test_seam11_standing_conditions_are_rules.py, docs/evidence/seam11_standing_conditions/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch.

Why `Exclusive: no`: the dispatcher runs a promoted release (SEL-114), so a change to `dispatch.py` on a branch does
not change what any launch reads (factory DIAG-020 ADDENDUM 02, OODA-343).

## Part A: re-read the numbers, write the hypothesis, refute or predict

1. Write `SEL-239` (or the number this file was registered under) into the plan's W11 `Filed as` cell, and commit it
   alone.
2. Re-read item 11's seconds now, since seams 1 to 10 have changed the costs: run the tests of
   `docs/evidence/sel183/classification_launch.md` rows 9, 10, 19, 20 and 21 (by name, each alone, three times on the
   base), and record each test's call-phase seconds. Inside them, record how many times `_stop_already_observed`,
   `_lease_acquisition_already_refused` and `dispatch_once`'s early refusals run, and the seconds they spend in the
   reads the seam would move out of them (the event-store reads, file stats, any git call). Use SEL-238's plugin
   form (`docs/evidence/seam10_reconcile/measure_plugin.py`: a read is charged only while the function is on the
   stack). SEL-238 found that tests 31 and 35 of that table spend their time in the pass around `classify`, not in
   it; do not count those tests' seconds here unless a measurement puts them in one of these three functions.
3. Write `docs/evidence/seam11_standing_conditions/prediction.md` before any change: the seconds, the reads, and the
   saving with bounds. **Refuted if** the reads the seam moves account for under 10 test-seconds across those tests
   now (SEL-227's and SEL-238's bound). If refuted, write so in `prediction.md`, do not build Part B (write
   `before_after.md` with the one line that it was not built and why, so Part B's check reads the record), write the
   plan's section 11 note and the W11 row's line in SEL-238's form, and say so in the RESULT's first line.
4. Commit, then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/seam11_standing_conditions/prediction.md` passes.

## Part B: the plan's seam 11 as written (only if Part A did not refute it)

1. Make `_stop_already_observed`, `_lease_acquisition_already_refused` and `dispatch_once`'s early refusals rules over
   the last events: the caller reads the store and the files and passes the facts in. No event, criterion, refusal,
   exit code or merge outcome changes (AD-041-R8).
2. Write the in-process tests first in `tests/test_seam11_standing_conditions_are_rules.py` and see them fail; keep
   the red output in `docs/evidence/seam11_standing_conditions/`.
3. Move the rule claims of the plan's tests to in-process tests; keep one whole-pass test for the wiring. One
   hand-made break per moved claim, recorded as SEL-196 and SEL-205 did.
4. Re-run the SEL-169 seeds that failed the files this seam changes (`docs/evidence/sel163/seeds.md`).
5. Run the touched test files on the base and on the branch, each alone; seconds before and after in
   `docs/evidence/seam11_standing_conditions/before_after.md`, beside the prediction. Write the plan's section 11
   "Landed" note in the form the earlier seams used.
6. Commit, then `seldon dispatch part-complete --part B`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/seam11_standing_conditions/before_after.md` passes.

## What NOT to do

- Do not run the whole suite, and do not re-record the reach table.
- Do not edit test files outside this task's Touches; list them in `before_after.md` for a later task.
- Do not take up seam 12 (the launch environment); it is the next item.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: the seconds re-read, predicted against found, refuted or built, seconds
before and after.
