# SEL-219: seam 8, seldon's register is read once per pass through the workspace port, its reads counted first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-10. **Authored by:** factory coordinator, check-in OODA-370 (change 3: SEL-205, seam 7, finished with no open successor), filing the next seam of seldon AD-041's migration as OODA-344 filed seam 7 (SEL-205). Seams 1 to 7 have landed (SEL-184, SEL-187, SEL-192, SEL-193, SEL-195, SEL-196, SEL-205). This is the plan's seam 8, as written.
**Governing:** AD-041 (R3, R5, R7, R8); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "8." in full, and its rule that a landed seam changes the costs of the ones after it, so the next item's numbers are re-read before it is built; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; the RESULTs of SEL-184 and SEL-192 (the port-seam form: count first, a stand-in for tests not about the effect, refutation by count); `seldon/core/workspace_port.py` (SEL-192); `seldon/core/qc.py` `parallel_records` and `parallel_opted_in`.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: the plan sizes it S; seam 3 (SEL-192, a port seam measured first) and seam 7 (SEL-205) each recorded well under their 0.6M estimates.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/qc.py, seldon/core/workspace_port.py, seldon/commands/dispatch.py, tests/test_seam8_register_read_through_the_workspace_port.py, docs/evidence/seam8_register_read/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch.

Why `Exclusive: no`: the dispatcher runs a promoted release (SEL-114), so a change to `dispatch.py` on a branch does not change what any launch reads (factory DIAG-020 ADDENDUM 02, OODA-343).

## Part A: count the reads, and refute or predict

1. Count the calls of `qc.parallel_records` in one whole-suite run as the gate runs it (instrument by a counter that writes to the session's temporary directory, not to the tree), and their seconds. The plan measured 2.1 s per read (330 records from 545 files) and two reads per `status`; re-read both now, since seams 1 to 7 have landed.
2. Write `docs/evidence/seam8_register_read/prediction.md` before any change: the count, the seconds, and the saving with bounds. **Refuted if** fewer than 100 reads happen in the suite run (under 200 s), as the plan says. If refuted, write so in `prediction.md`, do not build Part B (write `before_after.md` with the one line that it was not built and why, so Part B's check reads the record), and say so in the RESULT's first line.
3. Commit, then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/seam8_register_read/prediction.md` passes.

## Part B: the plan's seam 8 as written (only if Part A did not refute it)

1. The pass reads the opt-in records once through the workspace port and hands `parallel_opted_in` its records. No event, refusal, exit code or merge outcome changes (AD-041-R8).
2. Write the port's test first and see it fail; keep the red output in `docs/evidence/seam8_register_read/`.
3. Tests that are not about opt-in get a stand-in register through the port. A test whose claim is opt-in keeps the real read.
4. Run the touched test files on the base and on the branch, each alone; seconds before and after in `docs/evidence/seam8_register_read/before_after.md`, beside the prediction.
5. Commit, then `seldon dispatch part-complete --part B`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/seam8_register_read/before_after.md` passes.

## What NOT to do

- Do not run the whole suite more than the one counted run in Part A, and do not re-record the reach table.
- Do not edit test files outside this task's Touches; list them in `before_after.md` for a later task.
- Do not commit the Part A counter.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: the count, predicted against found, refuted or built, seconds before and after.
