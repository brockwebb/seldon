# SEL-243: seam 13, the commit gate's `ensure_installed` is answered by a stand-in in whole-pass tests not about the hooks, measured first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-13. **Authored by:** factory coordinator, check-in OODA-395 (change 4: the plan's W14 ready, none of its items open; change 3: SEL-242 finished and added W14 and W15 from its measurement). This is the plan's item 13, as SEL-242 wrote it.
**Plan:** cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md#W14
**After:** 98a44881
**Governing:** AD-041 (R1, R2, R7, R8); the plan's section "13. and 14." item 13 in full, with its hypothesis and refutation bound; seam 1's form (SEL-184: a port, a stand-in for whole-pass tests, one contract test); `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: SEL-242's RESULT and `docs/evidence/unmeasured_seams_release_checkin/` (`prediction.md`, `candidates.md`, the stub-launch split: `ensure_installed` 0.268 s of a 5.45 s call phase; 11.45 s alone in `test_dispatch_launch.py`; reach 78 files and 6,481 s); SEL-184's RESULT (the port-and-stand-in form and its contract test); SEL-239's RESULT (`ensure_installed` measured at 2.83 s, about 0.25 s a pass, and left to this item). The ports-and-adapters split (Cockburn, "Hexagonal Architecture", 2005) and the functional-core, imperative-shell split (Bernhardt, "Boundaries", 2012) are the forms AD-041 R1 names. Nothing new is designed.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: SEL-184 (seam 1, the same port form, est. 0.45M) plus Part A's one-call measurement; seams 9 to 12 (est. 0.5M each) are the tasks of this re-read-first shape.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/hooks.py, seldon/commands/dispatch.py, tests/dispatch_scaffold.py, tests/test_dispatch_launch.py, tests/test_seam13_ensure_installed_stand_in_matches_the_real_call.py, docs/evidence/seam13_ensure_installed/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch.

Why `Exclusive: no`: the dispatcher runs a promoted release (SEL-114), so a change to `dispatch.py` on a branch does
not change what any launch reads (factory DIAG-020 ADDENDUM 02, OODA-343).

## Part A: measure first, write the hypothesis, refute or predict

1. Write `SEL-243` (or the number this file was registered under) into the plan's W14 `Filed as` cell, and commit it
   alone.
2. The plan's first measurement: can `hooks.status` (`seldon/core/hooks.py`) read its `git config` values in one call
   (for example one `git config --get-regexp` or `git config --list` read) and return the same dict? Time
   `ensure_installed` on the scaffold, real, three times on the base, and the one-call version three times. If the
   one-call read alone brings the per-pass cost low enough that the stand-in's saving falls under the bound in step 3,
   say so: then Part B builds the one-call read (cheaper in production too) and no stand-in.
3. Write `docs/evidence/seam13_ensure_installed/prediction.md` before any change: the seconds, which whole-pass tests
   would take the stand-in and which keep the real call (`test_hooks.py`, `test_sel052_hook_path.py`,
   `test_desk004r_tool_commits_what_it_writes.py`, and every test asserting an install, a missing-hook refusal or a
   hook commit), and the saving with bounds. The plan's hypothesis is 163 to 336 gate test-seconds. **Refuted if** the
   predicted saving comes to under 100 gate test-seconds (the plan's bound for this item). If refuted, write so in
   `prediction.md`, do not build Part B (write `before_after.md` with the one line that it was not built and why, so
   Part B's check reads the record), write the plan's item 13 note and the W14 row's line in SEL-242's form, and say so
   in the RESULT's first line.
4. Commit, then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/seam13_ensure_installed/prediction.md` passes.

## Part B: the plan's item 13 as written (only if Part A did not refute it)

1. Write the contract test first in `tests/test_seam13_ensure_installed_stand_in_matches_the_real_call.py`: the
   scaffold run through the real `ensure_installed` and through the stand-in returns the same result. See it fail
   before the port exists; keep the red output in `docs/evidence/seam13_ensure_installed/`.
2. The pass receives `ensure_installed` through a port (port: hooks, in SEL-184's form). Whole-pass tests not about
   the hooks get the stand-in through the scaffold (`tests/dispatch_scaffold.py`). No event, criterion, refusal, exit
   code or merge outcome changes (AD-041-R8). If Part A chose the one-call read, build that instead and say so.
3. Re-run the SEL-169 seeds that failed the files this seam changes (`docs/evidence/sel163/seeds.md`).
4. Run the touched test files and the hook test files on the base and on the branch, each alone; seconds before and
   after in `docs/evidence/seam13_ensure_installed/before_after.md`, beside the prediction, with every test's outcome
   compared (any outcome that differs refutes the item). Write the plan's item 13 "Landed" note in the form the earlier
   seams used, and the W14 row's line.
5. Commit, then `seldon dispatch part-complete --part B`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/seam13_ensure_installed/before_after.md` passes.

## What NOT to do

- Do not run the whole suite, and do not re-record the reach table.
- Do not edit test files outside this task's Touches; list them in `before_after.md` for a later task.
- Do not take up item 14 (W15, the discarded status reads); it waits on this row and is the next check-in's.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: the seconds measured, predicted against found, refuted or built, seconds
before and after, and what W15 should re-read first because this seam changed it.
