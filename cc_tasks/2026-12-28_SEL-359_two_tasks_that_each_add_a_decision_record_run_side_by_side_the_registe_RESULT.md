# RESULT: SEL-359, two tasks that each add a decision record can run side by side

**Date:** 2026-12-29. **Outcome:** done, Part A and ADDENDUM 01.

Two tasks that share only the register's pending directory are no longer held apart. Before that wait went, a new record's id was made
safe: it is refused at the write when any other open checkout already holds it. On squiddy's queue of 2026-12-28T01:30Z the planner now
fills both lanes, as predicted.

Recall used: seldon:AD-038-R13, seldon:2026-12-25_SEL-310_the_planner_itself_keeps_two_tasks_that_change_seldons_code_from_running_at_once_RESULT, seldon:2026-10-20_LOOP-001_stop_hook_no_progress_rule_RESULT

**Failure class:** overlap | seen before: first | cause: seldon's planner holds two tasks apart when both declare the register's pending directory, though each writes only new files there whose names cannot meet (`seldon/core/decisions.py`, `pending_name`), so in a repository whose tasks each record a decision the second lane stays empty; and each session chose a new record's id from its own branch's copy of the register, so the directory wait was the only thing keeping two sessions from deciding one id (record: docs/evidence/pending_register_holds_no_task_apart/how_ids_are_taken.md; docs/evidence/pending_register_holds_no_task_apart/replay.md; factory docs/evidence/diag049/second_lane_use.md) | change: removes the cause | sfv: none (a deterministic rule in the planner; no state of the pipeline was lost, invented or superseded)

## What changed

- **The id (AD-033-R17).** `propose`, `accept` and `supersede` look in the primary checkout and every open worktree, under one lock, before
  they write. An id found there is refused, with where it is and the next free one. The merge's own refusal is unchanged.
- **`seldon decision next <prefix>`** prints the next unused id (`R-`, `AD-034-R`). It reserves nothing.
- **The wait (AD-034-R80).** The planner ignores the pending directory when it is all two tasks share. It reads the directory from the
  project's `decisions.register_dir`. A wider declaration, a real shared file, a resource or a `one_at_a_time` path still holds.
- **ADDENDUM 01.** The numbering's commit now waits for git's lock, up to `filings.index_lock_wait_s` (30 s). If it still fails, the next pass
  commits the deletion of a pending record whose numbered twin holds the same content. Any other deletion is still left for c7.

**Step 2 also found this.** The same wait kept two branches from each superseding, accepting or closing one record. Across two branches the
second would have silently won. That is now refused at the write too. Two amendments of one record are both kept.

## Predicted and actual

| predicted | actual |
|---|---|
| SQ-298 launches beside SQ-297 | yes |
| REVIEW-021-F1 and SQ-299 wait as `max_parallel` | yes, both |
| REVIEW-021-F2 waits behind SQ-298 on `squiddy/text_routes.py` | yes |
| two branches that each record a decision end with two ids, neither merge refused | yes, in a test on real worktrees |
| a one-lane repository plans as before | yes, the two plans are identical |

## The number to watch

Squiddy passes with one build running and a waiting task held by the pending directory alone: 25 of 36 from 2026-12-26T14:52Z to
2026-12-28T01:36Z. Expected 0 from the first pass on the release that holds this. Read it with factory's
`docs/evidence/diag049/tools/second_lane_use.py` over squiddy's dispatch logs. A merge refused with "two branches decided the same id"
would refute the id half; none is on record.

## What a session that records a decision does differently

From the first seldon release that holds this merge, in all three repositories: nothing, unless its write is refused. Then it renames the
heading in its note to the id the refusal names, and writes again. It may ask `seldon decision next` first.

- **squiddy:** `seldon decision next R-`. This is where the second lane gains most.
- **factory:** `seldon decision next F-`. Its decision tasks also name `decisions.md`, one real file, so they still take turns.
- **critical-thinking-ai:** `seldon decision next DN-001-R`, or the note's own prefix. It records few decisions.

## `seldon cc file` and a merge in the same checkout

They take turns on git's own lock: the filing has waited for it since SEL-149, and the numbering waits now. The other shared step, the
fast-forward, has no `ff_refused` over `index.lock` in the event stores of the five two-lane repositories. A common lock would be a larger
change for a case not seen, so nothing was filed.

## Filed

- **factory FAC-740** (task `f2336f12`). The planner has a new parameter, `register_pending`. A factory test lists every parameter the
  planner has, so factory's gate would go red on the seldon release that holds this. **FAC-740 should merge before factory moves to that
  release.** Until then factory's watch also reads such a task as waiting when the dispatcher will launch it.

## What is given up, and what is not covered

- Two rulings written side by side may not know of each other. Before, the second session read the first one's ruling on main.
- A branch whose worktree is gone, unmerged, is not seen. The merge's refusal covers it.
- A design addendum's file number (`ADDENDUM 67`) is still chosen by hand, and two branches can choose the same one.
- Gray 1976 and Blasgen 1979: factory's Library again answers with a seldon record that cites each, not a copy. Neither was read.

## Tests

- The new file: 32 tests. 28 failed before the change. The other 4 hold behaviour that was already right: two amendments kept, and a
  deletion without its numbered twin left for c7 (3 cases).
- Acceptance: the new file passes, `tests/test_two_code_tasks_never_run_at_once.py` passes (21), and `replay.md` is there.
- 46 test files that touch the planner, the register, the reconciler or the merge were run one by one. All pass but one test in
  `test_dispatch_stuck_and_journal.py`, which failed on the word "uncommitted" in seldon's own output while the code was not committed. It
  passes since the commit. The whole suite was not run.
- `seldon prior-art verify` on ADDENDUM 67 was stopped after about 20 minutes, unfinished. The commit gate accepted both notes.

## Files outside Touches

- `seldon/commands/dispatch_worktree.py` and `seldon/core/reconcile.py` (ADDENDUM 01, and the planner's call).
- `seldon/core/recall.py`: an operator catch takes its number the same way.
- `tests/test_loop001_register_seq.py`: its test of the merge's refusal now switches the new refusal off, so it still tests the merge.
- `docs/design/AD-033_ADDENDUM_05_...md` and `docs/design/AD-034_ADDENDUM_67_...md`; `state/prior_art_queries.jsonl` (searches).
- AD-038-R1 is amended in the register.
