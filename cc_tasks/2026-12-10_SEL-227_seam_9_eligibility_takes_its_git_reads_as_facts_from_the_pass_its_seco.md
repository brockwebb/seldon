# SEL-227: seam 9, eligibility takes its git reads as facts from the pass, its seconds re-read first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-10. **Authored by:** factory coordinator, check-in OODA-377 (change 3: SEL-219, seam 8, finished with no open successor), filing the next seam of seldon AD-041's migration as OODA-370 filed seam 8 (SEL-219). Seams 1 to 7 have landed (SEL-184, SEL-187, SEL-192, SEL-193, SEL-195, SEL-196, SEL-205); seam 8 was refuted by count and not built (SEL-219: 99 register reads in one whole-suite run, under the plan's 100). This is the plan's seam 9, as written.
**Governing:** AD-041 (R1, R2, R7, R8); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "9. to 12." item 9 in full, and its rule that a landed seam changes the costs of the ones after it, so this item's numbers are re-read before it is built; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; `docs/evidence/sel183/classification_launch.md` rows 3, 13, 14 and 17 (eligibility, 49.9 s alone); the RESULTs of SEL-193, SEL-195, SEL-196 and SEL-205 (the rule-seam form: hypothesis first, rule claims moved in process, one hand-made break per moved claim, a whole-pass test kept for the wiring); `seldon/core/workspace_port.py` (SEL-192).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: the plan sizes items 9 to 12 by gate seconds (about 97 s for this one), smaller than seam 7; SEL-205 (seam 7) recorded about 0.15M for its Part B against 0.6M, SEL-219 (seam 8) about 0.5M estimated.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, seldon/commands/dispatch.py, tests/test_dispatch_launch.py, tests/test_dispatch_parallel.py, tests/test_seam9_eligibility_takes_its_git_reads_as_facts.py, docs/evidence/seam9_eligibility/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch.

Why `Exclusive: no`: the dispatcher runs a promoted release (SEL-114), so a change to `dispatch.py` on a branch does not change what any launch reads (factory DIAG-020 ADDENDUM 02, OODA-343).

## Part A: re-read the numbers, write the hypothesis, refute or predict

1. Write the plan's section 8 "Landed" note, as SEL-219's RESULT asks of its successor: `- **Refuted, not built (SEL-219, measured; docs/evidence/seam8_register_read/prediction.md).** 99 register reads in one whole-suite run, under the plan's 100; 668.8 s at load 45 to 65, 2.8 to 4.0 s a read alone. The cost is in the read itself (1,172 yaml.safe_load calls for 586 register files), not in reading it again.` Commit it alone.
2. Re-read item 9's seconds now, since seams 1 to 8 have changed the costs: run `tests/test_dispatch_launch.py` tests 3, 13, 14 and 17 of `docs/evidence/sel183/classification_launch.md` and the `parse_concurrency` test in `tests/test_dispatch_parallel.py`, each alone on the base, and record their seconds and how many git calls `evaluate` makes for c1 (`is_tracked`), c11 and c12 in each.
3. Write `docs/evidence/seam9_eligibility/prediction.md` before any change: the seconds, the git calls, and the saving with bounds. **Refuted if** the git reads the seam moves account for under 10 test-seconds across those tests now. If refuted, write so in `prediction.md`, do not build Part B (write `before_after.md` with the one line that it was not built and why, so Part B's check reads the record), and say so in the RESULT's first line.
4. Commit, then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/seam9_eligibility/prediction.md` passes.

## Part B: the plan's seam 9 as written (only if Part A did not refute it)

1. Move `evaluate`'s git reads (c1 `is_tracked`, c11, c12) to the pass, so that `evaluate` takes them as facts. No event, criterion, refusal, exit code or merge outcome changes (AD-041-R8).
2. Write the in-process tests first and see them fail; keep the red output in `docs/evidence/seam9_eligibility/`.
3. Move the rule claims of the plan's tests to in-process tests; keep one whole-pass test for the wiring. One hand-made break per moved claim, recorded as SEL-196 and SEL-205 did.
4. Re-run the SEL-169 seeds that failed the files this seam changes (`docs/evidence/sel163/seeds.md`).
5. Run the touched test files on the base and on the branch, each alone; seconds before and after in `docs/evidence/seam9_eligibility/before_after.md`, beside the prediction.
6. Commit, then `seldon dispatch part-complete --part B`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/seam9_eligibility/before_after.md` passes.

## What NOT to do

- Do not run the whole suite, and do not re-record the reach table.
- Do not edit test files outside this task's Touches; list them in `before_after.md` for a later task.
- Do not take up the register's parse cost (SEL-219's pointer); it is not this seam.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: the seconds re-read, predicted against found, refuted or built, seconds before and after.
