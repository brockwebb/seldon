# RESULT: SEL-355, three readings agree with the one beside them

**All three findings are fixed: a git read that fails no longer uses up a task's one re-gate, a person can name the route after a launch that did no work, and the stuck alarm's threshold can be set under every name the alarm prints.**

It holds from the first seldon release built from a commit that contains this merge.

**Date:** 2026-12-28. **Outcome:** done, Part A.

**Failure class:** base_not_on_main

Recall used: none

## What changed

**F-03, the re-gate of a red that was main's** (`dispatch_worktree._ancestry`)
- Exit 1 from git means no. After any other failure, main's history is listed and the answer is read from the list.
- **If the list cannot be read either:** no record is written, a line on stderr says so, the other tasks are still judged, and the next pass asks again.
- **If the base commit is truly gone:** the complete list shows main does not hold it. The task gets one `refused: base_not_on_main` record, which is then true, and waits for a person. That is what ends it.
- **A gated commit that git has since dropped** is read as "not on main" and stops nothing. For this, `gate_plan` now asks about main first; when a re-gate is due has not changed.

**F-05, the redrive after a launch that did no work** (`interruption.redriven_finish`)
- The relaunch, `kept_route` and `route_of` now take the finish from this one function.
- After a `launch_failed` or `usage_limit` that followed a redriven merge block, `--fresh` and `--regate` work.
- **The automatic redrive of a `usage_limit` stop** makes the refused launch again: in the kept tree, or in a new one if a person had asked for `--fresh`. It never becomes a merge. Reading the shared finish alone would have allowed one.
- **One effect to know:** a plain redrive after an unmade `--fresh` still starts fresh. `--regate` overrides it.

**F-07, the stuck alarm's threshold** (`dispatch.static_check_codes`)
- The codes are listed once, beside `static_checks`, and `stuck_after_passes_by_criterion` accepts them all. A misspelt name is still refused.
- A test reads the codes out of the source of the checks, and fails if one is missing from the setting.

## Checked

- **Before the change,** 14 of the 17 new tests failed. The 3 that passed cover behaviour that must not change.
- **After it,** the new tests and the 48 other test files that reach the changed code: 905 passed, none failed.
- **On the record:** the old and new readings agree on all 12 bases of `regate_red` blocks and on the newest 300 commits with a passing gate. Git gave no error on any of them today, so the error path is shown by the tests only (`docs/evidence/sel355_readings/`).
- The whole suite was not run; the merge gate selects its own tests.

**To watch:** `dispatch_main_red_regated` records with `refused: base_not_on_main` whose base main does hold. Expected: 0.

## Review record

F-03, F-05 and F-07 are `fixed` in `findings.yaml`, and their Issues are updated. `red_tests_queued.py` keeps F-04 and F-06 for SEL-356.

## Left alone

`event_ref.is_ancestor` also reads a git error as no. Only `seldon verify` uses it, to word a finding: a failed read would say the event ref and its
copy "have diverged". It is a finding either way and nothing acts on it.

## Files outside Touches

- `seldon/core/gate_plan.py`: the order of the two ancestry questions.
- `seldon.yaml`: declares the new test as a reader of `dispatch.py`'s source.
- `docs/evidence/sel355_readings/`: the comparison and its output.
