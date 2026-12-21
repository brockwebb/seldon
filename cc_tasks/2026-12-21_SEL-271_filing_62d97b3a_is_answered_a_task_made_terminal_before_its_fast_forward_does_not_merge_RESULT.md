# RESULT: SEL-271, filing 62d97b3a is answered: a task made terminal by another hand before its fast-forward does not merge

**Task:** `cc_tasks/2026-12-21_SEL-271_filing_62d97b3a_is_answered_a_task_made_terminal_before_its_fast_forward_does_not_merge.md`
**Date:** 2026-12-21. **By:** Claude Code (dispatched).
**Answers:** seldon:62d97b3a
**Addenda:** none (globbed; no sibling ADDENDUM file).

Recall used: seldon:AD-037-R16, seldon:AD-034-R43, seldon:LESSON-004

Failure class: none (no class holds terminal_task_merged) | seen before: first | cause: `_merge` (`seldon/commands/dispatch_worktree.py` line 2416 at base `4aac846f`) read no state of its own task before `git merge --ff-only` (base line 2763); the only read was the finish's at line 1366, before the merge gate, and the next was `_finish_merged` line 3189, after the fast-forward, which records `merged` for any state and only skips the completion (record: `docs/evidence/terminal_before_fast_forward/reading.md` sections 1 and 2; red run `docs/evidence/terminal_before_fast_forward/red.txt`; factory `docs/evidence/diag032/README.md` sections 2 and 6) | change: removes the cause | sfv: unclassed

## What was done

1. **Reading (Part A step 1).** `docs/evidence/terminal_before_fast_forward/reading.md` goes through every step
   between the finish's read and the fast-forward: the hard and andon stops, the session's gates, `_kept_hold`, the
   rebase and re-gate, the spec checks, the evidence gate, everything under the lease, and the lease itself. None of
   them refuses a task that became terminal after the finish. `_finish_merged` records an already-terminal task as
   `merged` and `ok`, sweeps it and pushes it. It skips only `walk_to_completed`. The filing's reading holds, so step
   2 did not apply.
2. **Test first (step 3).** `tests/test_a_task_made_terminal_before_its_fast_forward_does_not_merge.py`. A kept branch
   is put back to `in_progress` and handed to `_merge`. Inside the round's own `merge_gate`, the task is moved by
   `desktop` to `withdrawn` or `superseded`; this is the window SEL-041 fell in. The test asserts the following:
   - the finish is `session_failed` with `task_terminal: <state>`;
   - `graph_state_observed` is that state;
   - `merge.reason` is `task_terminal_before_fast_forward` with `task_state`;
   - the branch is not an ancestor of main and its file is not on main;
   - the worktree and branch are kept, with `worktree_kept` recorded;
   - the task stays in his state.

   A control case (still `in_progress`) merges and completes. A third case fails closed: the graph cannot be read at
   the fast-forward, so the result is `database_unavailable` and nothing lands. The red run against the pre-change
   code is kept in `red.txt`: 3 failed, 1 passed. Both terminal tasks and the unreadable case recorded `merged`.
3. **The change.** `_terminal_before_fast_forward` in `seldon/commands/dispatch_worktree.py` is called under the pass
   lease and the store's lock, immediately before `git merge --ff-only`, on every attempt and in every caller of
   `_merge`. A state in `TERMINAL_TASK_STATES` goes through `_finish_unmerged` with `session_failed`, the finish rule's
   own route. A graph that cannot be read goes through `_finish_unreadable`. Every other state merges as before.
4. **Green run.** `green.txt`: 24 passed. That covers this file, `tests/test_sel034_terminal_task_stops_session.py`
   and `tests/test_sel042_stopped_session_never_merges.py`. pyflakes is clean on both changed Python files.
   `seldon gate plan` plans **full** for this change because the coverage map is stale (`coverage_map_stale`,
   recorded 456,433 s before the fork against a `max_age_s` of 172,800). Per CLAUDE.md §5 the full suite is left to
   the merge gate.
5. **Return** filed to factory with `seldon cc return --to factory` (see below).

## Acceptance

- `test -f docs/evidence/terminal_before_fast_forward/reading.md`: passes (file committed in `cbd9b0bd`).

## Hypothesis and monitoring (fixing-a-fault)

Predicted: 2 of 2 terminal cases are refused and 1 of 1 control merges. It would be refuted if either terminal case
landed or the control was refused. Actual: as predicted (`green.txt`). The sensor is `dispatch_finished` records with
`merge.reason == task_terminal_before_fast_forward`. Expected rate is well under one a month (DIAG-032 section 7: 2.28
cancels of running work per 30 days, of which 1 in 4 fell in the merge window). Rows with `task_state: null` are the
fail-closed database case.

## Departures

- `tests/test_sel034_terminal_task_stops_session.py` is named in Touches and was not edited. Its cases are station
  cases with no merge round. The new cases need the dispatcher scaffold and Neo4j, so they live in their own file,
  which is also named in Touches.
- `rejected` is not exercised. The ResearchTask machine has no `in_progress -> rejected` edge (`research.yaml`), so
  it cannot happen in this window. The same tuple refuses it.
- The unreadable-graph case (fail closed, `database_unavailable`) goes beyond the task's text. It applies the
  finish's own route for an unreadable read, so that the new read never merges on a state it could not see.
- The CWE-367 quote is cited from the task's Prior art line, with no held copy, and is marked "requires
  verification" in the reading.

## For factory

Filing 62d97b3a (DIAG-032 via OODA-487) is answered. Your reading was right: before this, a task withdrawn or superseded on his word while its merge gate ran could still land on main. No step between the finish's state read and the fast-forward refused it, and `_finish_merged` recorded it `merged` and pushed it; SEL-041 was kept off main only because its gate timed out. Seldon SEL-271 now re-reads the task's own state under the pass lease immediately before `git merge --ff-only`. A terminal task is not merged: its finish is `session_failed` with `task_terminal: <state>` and `merge.reason: task_terminal_before_fast_forward`, and its branch and worktree are kept. A graph that cannot be read at that moment does not merge either (`database_unavailable`). Evidence: seldon `docs/evidence/terminal_before_fast_forward/` (reading, red run, green run). Nothing for factory to change; a row with that `merge.reason` in a project's store is the event to count.
