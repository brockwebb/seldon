# SEL-205: seam 7, finish classification is extracted as a rule and tested in process

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-09. **Authored by:** factory coordinator, check-in OODA-344 (changes 2 and 6: SEL-190 and SEL-187 finished with no open successor), filing the next seam of seldon AD-041's migration as FCT-20 filed seams 5 and 6 (SEL-195, SEL-196) on the operator's word of 2026-12-07 15:49 and 20:31 EST. Seams 1 to 6 have landed (SEL-184, SEL-187, SEL-192, SEL-193, SEL-195, SEL-196). This is the plan's seam 7, as written.
**Governing:** AD-041 (R1, R5, R7, R8); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "7." in full; SEL-188R's `docs/evidence/sel188/plan_extension.md` item R4 (finish classification, re-measured); `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; SEL-188R's classification; the RESULTs of SEL-193, SEL-195 and SEL-196 (the rule-seam form: prediction first, rule module beside the pure function, in-process rule tests, each whole-pass test with a rule claim kept or retired by hand-made breaks of its wiring). `seldon/core/interruption.py` `classify` is the pure neighbour the plan names.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.6M tokens. Basis: the plan sizes it M, as seams 5 and 6; seam 6 (SEL-196) recorded about 0.28M of its 0.8M estimate and seam 4 (SEL-193) about 0.2M at Part A.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/core/finish_rule.py, tests/test_finish_rule.py, tests/test_dispatch_launch.py, docs/architecture/dispatcher_architecture.md, docs/evidence/sel205/

Glob and read every sibling ADDENDUM of this file's own stem first.
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch, and the seeds the plan names.

Why `Exclusive: no`: the dispatcher runs a promoted release (SEL-114), so a change to `dispatch_worktree.py` on a branch does not change what any launch reads. Seams 5 and 6 were filed `Exclusive: yes` with whole directories, and that held the second slot behind them (factory DIAG-020 ADDENDUM 02, OODA-343).

## Part A: count and predict

1. From SEL-188R's classification (`docs/evidence/sel188/`) and the newest JUnit, list the tests whose claim is finish classification (the outcome `finish_session` records), their seconds, one-claim or two-claim. Grep `tests/` for `EVENT_FINISHED` assertions (37 files at filing) and class each finish-outcome assertion found there. Correct SEL-188R's class for any test SEL-196's way showed it wrong, and say so.
2. Write `docs/evidence/sel205/prediction.md` before any change: the saving in SEL-186's terms with bounds, which whole-pass tests you expect to retire and which to keep, and why. Commit it before the first code change.
3. `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/sel205/prediction.md` passes.

## Part B: the plan's seam 7 as written

1. Extract the if/return cascade in `seldon/commands/dispatch_worktree.py` `finish_session` as `classify_finish(facts) -> outcome` in `seldon/core/finish_rule.py`, a pure function of the facts the cascade reads (exit code, RESULT present, RESULT committed, interruption class, stop and spend facts). `finish_session` gathers the facts and calls it. No event, refusal, exit code or merge outcome changes (AD-041-R8).
2. Write `tests/test_finish_rule.py` first, one in-process test per outcome of the cascade, and see it fail before the module exists; keep the red output in `docs/evidence/sel205/`.
3. Move the plan's three tests in `tests/test_dispatch_launch.py` (the failing session, the zero exit with no RESULT, the RESULT not committed): a test with only a rule claim is retired; a two-claim test keeps its pass only if a hand-made break of its wiring shows no other test catches it. Record each break and what caught it in `docs/evidence/sel205/hand_made_breaks.txt`.
4. Finish-outcome assertions in other test files found in Part A step 1 are counted and listed in `docs/evidence/sel205/before_after.md` for a later task; this task does not edit those files.
5. Update the gate-record, merge-rule and finish-classification rows of `docs/architecture/dispatcher_architecture.md` to name `core/gate_record_rule.py`, `core/merge_rule.py` and `core/finish_rule.py` (SEL-195 and SEL-196 left the first two for the next task that touches that file).
6. Run the touched test files and `tests/test_dispatch_serial_transcript.py` on the base and on the branch, and the seeds the plan names, each alone; seconds before and after in `docs/evidence/sel205/before_after.md`.
7. `seldon dispatch part-complete --part B`; the RESULT is the last commit.

Acceptance:
- `check: test -f seldon/core/finish_rule.py` passes.
- `check: grep -q classify_finish seldon/commands/dispatch_worktree.py` passes.
- `check: test -f docs/evidence/sel205/before_after.md` passes.

## What NOT to do

- Do not run the whole suite, and do not re-record the reach table.
- Do not edit test files outside this task's Touches; list them.
- Do not re-record the serial transcript; it must pass unedited.

## RESULT

`cc_tasks/2026-12-09_SEL-205_seam_7_finish_classification_is_extracted_as_a_rule_and_tested_in_process_RESULT.md`: this seam's tests moved and kept, seconds before and after, predicted against actual, and the finish-outcome assertions left for a later seam.
