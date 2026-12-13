# SEL-238: seam 10, reconcile's classify becomes a pure function of entries, texts and the time, the seconds it moves re-read first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-13. **Authored by:** factory coordinator, check-in OODA-388 (change 7: the plan's W10 ready, none of its items open), filing the next seam of seldon AD-041's migration as OODA-377 filed seam 9 (SEL-227). Seams 1 to 7 have landed (SEL-184, SEL-187, SEL-192, SEL-193, SEL-195, SEL-196, SEL-205); seams 8 and 9 were refuted by measurement and not built (SEL-219, SEL-227). This is the plan's seam 10, as written.
**Plan:** cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md#W10
**After:** 0c1eb71b
**Governing:** AD-041 (R1, R2, R7, R8); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "9. to 12." item 10 in full, and its rule that a landed seam changes the costs of the ones after it, so this item's numbers are re-read before it is built; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; `docs/evidence/sel183/classification_launch.md` rows 28, 30, 31, 32 and 35 (reconcile; row 28 names `classify(entries, registered, texts, now)` as the pure form); the RESULTs of SEL-193, SEL-195, SEL-196 and SEL-205 (the rule-seam form: hypothesis first, rule claims moved in process, one hand-made break per moved claim, a whole-pass test kept for the wiring); SEL-227's RESULT (the plan's seconds were the tests' whole gate time, not the time of the reads the seam moves, so the bound is set on the moved reads). The functional-core, imperative-shell split (Bernhardt, "Boundaries", 2012) is the form AD-041 R1 names. Nothing new is designed.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: SEL-227 (seam 9, est. 0.5M) is the task of this shape; the plan sizes item 10 at about 61 gate seconds, smaller than seam 9's 97.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/reconcile.py, seldon/commands/dispatch.py, tests/test_dispatch_launch.py, tests/test_seam10_reconcile_classify_is_pure.py, docs/evidence/seam10_reconcile/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch.

Why `Exclusive: no`: the dispatcher runs a promoted release (SEL-114), so a change to `dispatch.py` or `reconcile.py`
on a branch does not change what any launch reads (factory DIAG-020 ADDENDUM 02, OODA-343).

## Part A: re-read the numbers, write the hypothesis, refute or predict

1. Write `SEL-238` into the plan's W10 `Filed as` cell, and commit it alone.
2. Re-read item 10's seconds now, since seams 1 to 9 have changed the costs: run `tests/test_dispatch_launch.py`
   tests 28, 30, 31, 32 and 35 of `docs/evidence/sel183/classification_launch.md` (by name, each alone, three times
   on the base), and record each test's call-phase seconds. Inside them, record how many times `classify` runs and
   the seconds it spends in the reads the seam would move out of it: file texts, mtimes (`_quiet_for`), and any git
   call it makes itself. The `_reconcile` precondition (tests 32 and 35) is not in `classify`; count it separately.
3. Write `docs/evidence/seam10_reconcile/prediction.md` before any change: the seconds, the reads, and the saving with
   bounds. **Refuted if** the reads the seam moves account for under 10 test-seconds across those tests now (SEL-227's
   bound and its lesson: the plan's figure is the tests' whole time). If refuted, write so in `prediction.md`, do not
   build Part B (write `before_after.md` with the one line that it was not built and why, so Part B's check reads
   the record), write the plan's section 10 note in SEL-227's form, and say so in the RESULT's first line.
4. Commit, then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/seam10_reconcile/prediction.md` passes.

## Part B: the plan's seam 10 as written (only if Part A did not refute it)

1. Turn `core/reconcile.py:classify` into a pure function of entries, texts and the time: the caller reads the file
   texts and mtimes and passes them in. No event, criterion, refusal, exit code or merge outcome changes (AD-041-R8).
2. Write the in-process tests first in `tests/test_seam10_reconcile_classify_is_pure.py` and see them fail; keep the
   red output in `docs/evidence/seam10_reconcile/`.
3. Move the rule claims of the plan's tests to in-process tests; keep one whole-pass test for the wiring. One
   hand-made break per moved claim, recorded as SEL-196 and SEL-205 did.
4. Re-run the SEL-169 seeds that failed the files this seam changes (`docs/evidence/sel163/seeds.md`).
5. Run the touched test files on the base and on the branch, each alone; seconds before and after in
   `docs/evidence/seam10_reconcile/before_after.md`, beside the prediction. Write the plan's section 10 "Landed" note
   in the form the earlier seams used.
6. Commit, then `seldon dispatch part-complete --part B`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/seam10_reconcile/before_after.md` passes.

## What NOT to do

- Do not run the whole suite, and do not re-record the reach table.
- Do not edit test files outside this task's Touches; list them in `before_after.md` for a later task.
- Do not take up seam 11 or the `_reconcile` precondition; they are later items.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: the seconds re-read, predicted against found, refuted or built, seconds
before and after.
