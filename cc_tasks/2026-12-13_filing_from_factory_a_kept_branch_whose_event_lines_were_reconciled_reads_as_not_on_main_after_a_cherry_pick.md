# Filing from factory: a kept branch whose event lines kept_events_reconciled already put on main is read as not on main after a cherry-pick, so its launch's Parts are not counted

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-13. **Author:** factory OODA-413 (a dispatched check-in; F-044, DN-003), change 2.
Governing: seldon AD-034-R41 as amended by AD-034 ADDENDUM 42 (SEL-233); AD-038-R25 (SEL-034, `kept_events_reconciled`).

**Failure class:** kind:parts_not_in_merge | seen before: 5 (seldon:SEL-169, seldon:SEL-171, seldon:SEL-205, seldon:SEL-233, icsp_notebook:ICSP-013) | cause: `completion_gate.branch_on_main` (`seldon/core/completion_gate.py:108` to `112`) compares every commit of the kept branch by `git cherry`, and a commit that carried the tracked event store (`seldon_events.jsonl`) lines which `kept_events_reconciled` had already appended to main has a different patch once cherry-picked, so it prints `+` and the Part its launch recorded is not counted (record: icsp_notebook commit `6a1ac08`, the reconcile at 2026-12-13T20:53Z; `git cherry main worktree-cheerful-purring-alpaca` prints `+ 3b8bfbf`; block of task 8dc8a347 at 2026-12-13T21:11:51Z) | change: removes the cause | sfv: T5 State Discontinuity

This reports what factory saw. It does not design seldon's change.

## 1. What the factory saw

- icsp_notebook ICSP-013 (`8dc8a347`), first launch: recorded `part_complete` A to E, committed `96e14e9` and
  `3b8bfbf` on `worktree-cheerful-purring-alpaca`, and was kept (`session_failed`, no RESULT; filed by OODA-412).
  `3b8bfbf` includes 6 lines of `seldon_events.jsonl`, the session's own cc events.
- When the branch was kept, the dispatcher's `kept_events_reconciled` appended those lines to main (commit `6a1ac08`,
  2026-12-13 15:53 EST).
- ADDENDUM 01's launch cherry-picked both commits. The `seldon_events.jsonl` hunk was already on main and dropped out.
  So main's `388770c` differs from `3b8bfbf` by exactly that hunk (compared with `git show` with index lines removed).
- `git cherry -v main worktree-cheerful-purring-alpaca` prints `- 96e14e9` and `+ 3b8bfbf`. `branch_on_main` returns
  False. The merge at 21:11:51Z was blocked `parts_not_in_merge (merged)` for Parts A to E, though all the work is on
  main.
- This affects any project whose event store is tracked in the tree (icsp_notebook is one), and any kept branch
  whose session wrote events, which is almost every one. SEL-233's prediction table had no case where the patch
  differs only in the reconciled store lines. `drop_reconciled` covers a later *merge* of the same branch; it does
  not cover a replay by cherry-pick.
- factory replays ICSP-013 by ADDENDUM 02 (record Parts A to E again) and a redrive. That is a workaround for this
  one task, not a fix.

## 2. What would show it is gone

A kept branch whose only differences from main are lines `kept_events_reconciled` already put on main is read as
on main. Its launch's `part_complete` records count at the replay's merge. In the record, `kind:parts_not_in_merge`
gets no new instance where `git cherry` lists only commits whose differing hunks are reconciled event lines.
