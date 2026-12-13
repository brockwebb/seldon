# SEL-240: seam 12, the launch environment becomes `session_env(environ, allowlist, child_id, extra)`, the seconds it moves re-read first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-13. **Authored by:** factory coordinator, check-in OODA-392 (change 4: the plan's W12 ready, none of its items open), filing the last numbered seam of seldon AD-041's migration as OODA-391 filed seam 11 (SEL-239). Seams 1 to 7 have landed (SEL-184, SEL-187, SEL-192, SEL-193, SEL-195, SEL-196, SEL-205); seams 8 to 11 were refuted by measurement and not built (SEL-219, SEL-227, SEL-238, SEL-239). This is the plan's seam 12, as written.
**Plan:** cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md#W12
**After:** 13ce27c5
**Governing:** AD-041 (R1, R2, R7, R8); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "9. to 12." item 12 in full, and its rule that a landed seam changes the costs of the ones after it, so this item's numbers are re-read before it is built; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; `docs/evidence/sel183/classification_launch.md` rows 3 and 4 (row 4 names the rule: strip `SELDON_NETWORK_ALLOWLIST` unless the task declared hosts, and names `session_env(environ, allowlist, child_id, extra) -> dict`); the RESULTs of SEL-193, SEL-195, SEL-196 and SEL-205 (the rule-seam form: hypothesis first, rule claims moved in process, one hand-made break per moved claim, a whole-pass test kept for the wiring); the RESULTs of SEL-227, SEL-238 and SEL-239 (the plan's seconds were the tests' whole gate time, so the bound is set on what the seam actually moves; a refuted seam is recorded with a verdict line, a short `before_after.md`, a plan note and the W row's line). The functional-core, imperative-shell split (Bernhardt, "Boundaries", 2012) is the form AD-041 R1 names. Nothing new is designed.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: SEL-227, SEL-238 and SEL-239 (seams 9 to 11, est. 0.5M each) are the tasks of this shape; the plan sizes item 12 at about 33 gate seconds.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, tests/test_dispatch_launch.py, tests/test_seam12_launch_environment_is_a_rule.py, docs/evidence/seam12_launch_environment/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch.

Why `Exclusive: no`: the dispatcher runs a promoted release (SEL-114), so a change to `dispatch.py` on a branch does
not change what any launch reads (factory DIAG-020 ADDENDUM 02, OODA-343).

## How this seam differs from seams 9 to 11

Seams 9 to 11 moved *reads* out of a function into the pass. Passing facts in only moved those reads to the caller, so
the bound was set on the reads, and each one was too small. Seam 12 is a rule seam like seams 4 to 7: what it removes is
whole-pass test time. The claim "a task with no hosts never inherits an allowlist, and a task with hosts gets exactly
them" moves from whole-pass launches (rows 3 and 4) into in-process tests of a pure function, and one whole-pass test
stays for the wiring. So the saving to predict is the call-phase seconds of the whole-pass tests (or halves of them)
the seam retires, minus the in-process tests that replace them. It is not the seconds spent building the environment.

## Part A: re-read the numbers, write the hypothesis, refute or predict

1. Write `SEL-240` (or the number this file was registered under) into the plan's W12 `Filed as` cell, and commit it
   alone.
2. Re-read item 12's seconds now, since seams 1 to 11 have changed the costs. Run `test_an_allowlist_task_is_launched_with_its_hosts`
   and `test_a_none_task_never_inherits_an_allowlist` (rows 3 and 4 of `docs/evidence/sel183/classification_launch.md`)
   each alone, three times on the base, and record each test's call-phase seconds. Find the lines that build the
   child's environment now (the plan's `:3209-3214` has moved; read `_run` and the `SELDON_NETWORK_ALLOWLIST` handling
   in `seldon/commands/dispatch.py`). Name which test, or which half of row 3, the seam would retire to in-process
   tests, and which stays as the one whole-pass wiring test.
3. Write `docs/evidence/seam12_launch_environment/prediction.md` before any change: the seconds, the tests retired and
   kept, and the saving with bounds. **Refuted if** the whole-pass test-seconds the seam retires, net of the in-process
   tests that replace them, come to under 10 test-seconds alone (the bound of SEL-227, SEL-238 and SEL-239). If refuted,
   write so in `prediction.md`, do not build Part B (write `before_after.md` with the one line that it was not built and
   why, so Part B's check reads the record), write the plan's section 12 note and the W12 row's line in SEL-239's form,
   and say so in the RESULT's first line.
4. Commit, then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/seam12_launch_environment/prediction.md` passes.

## Part B: the plan's seam 12 as written (only if Part A did not refute it)

1. Turn the child's environment into `session_env(environ, allowlist, child_id, extra) -> dict`, a pure function;
   `_run` calls it. No event, criterion, refusal, exit code or merge outcome changes, and no variable a session sees
   changes (AD-041-R8).
2. Write the in-process tests first in `tests/test_seam12_launch_environment_is_a_rule.py` and see them fail; keep
   the red output in `docs/evidence/seam12_launch_environment/`.
3. Move the rule claims of rows 3 (its second half) and 4 to in-process tests; keep one whole-pass test for the
   wiring. One hand-made break per moved claim, recorded as SEL-196 and SEL-205 did.
4. Re-run the SEL-169 seeds that failed the files this seam changes (`docs/evidence/sel163/seeds.md`).
5. Run the touched test files on the base and on the branch, each alone; seconds before and after in
   `docs/evidence/seam12_launch_environment/before_after.md`, beside the prediction. Write the plan's section 12
   "Landed" note in the form the earlier seams used.
6. Commit, then `seldon dispatch part-complete --part B`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/seam12_launch_environment/before_after.md` passes.

## What NOT to do

- Do not run the whole suite, and do not re-record the reach table.
- Do not edit test files outside this task's Touches; list them in `before_after.md` for a later task.
- Do not take up release, promotion or the check-in (`core/stations.py`), nor SEL-239's `ensure_installed` finding.
  The plan orders those after this item; they are the next check-in's, from this RESULT.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: the seconds re-read, predicted against found, refuted or built, seconds
before and after. Its last section says the plan's numbered items are all done and names what the plan leaves to be
ordered next (release and promotion, the check-in, and SEL-239's `ensure_installed` at about 0.25 s a pass), so the
next check-in can amend the plan.
