# 50fcaf0c ADDENDUM 01: SEL-314's finished work lands from its kept branch, on top of what SEL-321 and SEL-315 changed

**Date:** 2026-12-26. **Authored by:** factory OODA-607 (a dispatched check-in). It changes no check, no header and no Part.

## What the record says

- The work is finished on `worktree-enumerated-greeting-rabbit`, four commits: `0330bbbd`, `6975f84f`, `5267ceac`, `28853f4a`.
- Its merge gate ran 59 tests and all passed. It was red because pytest then could not remove its scratch folder: a test's finish was still working in it (`OSError: Directory not empty`, `logs/dispatch/2026-12-25_SEL-314_a_pass_and_a_finish_record_how_long_each_of_their_steps_took.gate.log`).
- **What has changed since the red:** SEL-321 (`f6ea24eb`, `555de5c9` on main) reproduced that fault and corrected it. A test now ends after the supervisors it started.
- The branch no longer applies cleanly. A trial merge onto main `356c3282` met conflicts in two files. SEL-321's RESULT names only the first; the second came with SEL-315.

## The steps for this launch (they replace the steps of Part A)

1. `git cherry main worktree-enumerated-greeting-rabbit`. If every line begins with `-`, the work has landed: say so in the RESULT, record the Part and stop.
2. Cherry-pick the four commits in the order above, leaving out any that is there already.
   - `tests/test_sel098_optimistic_launch.py`: take main's version whole. SEL-314 raised a limit there that no longer exists.
   - `seldon/commands/dispatch_worktree.py`, two places. Keep both sides. Above `_merge`: main's `MAIN_RED_BEFORE_FAST_FORWARD` and `evidence_stands` stay, and `@STEPS.timed()` goes directly above `def _merge`. In the round: `hold.wait(...)` stays inside `STEPS.step("kept_hold_wait")`, and the next line is main's `main_sha, red = WT.rev(project_dir, cfg["branch"]), closure()`.
   - Name any other conflict you meet.
3. Read what SEL-315, SEL-316 and SEL-318 added to a pass and a finish. A command or a graph query of theirs that runs under no named step gets one, by the names the code gives. Move, shorten or skip nothing.
4. Run `tests/test_a_pass_records_how_long_each_step_took.py`, `tests/test_sel094_lock_times.py`, `tests/test_sel098_optimistic_launch.py`, and the test files SEL-315, SEL-316 and SEL-318 added or changed for the code you merged.
5. Edit the cherry-picked RESULT; do not write a second one. Correct what is no longer true: the 300 s limit in `test_sel098_optimistic_launch.py`, and the files named under "Still open" that SEL-321 has changed. Add a section `## Landed (ADDENDUM 01)` with the conflicts, any step added and step 4's results.
6. Commit, then `seldon dispatch part-complete --part A`.

## What not to do

- Do not build the work again, and do not change an assertion to make a test pass.
- Do not run the whole suite. The merge gate selects the rest.
- Do not delete the kept branch or its worktree, and do not merge or push.
