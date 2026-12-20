# Filing from factory: a task withdrawn or superseded on the operator's word after its session's finish is read and before the fast-forward may still merge, because `_merge` reads no task state before it lands

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-20. **Author:** factory OODA-487 (the coordinator's check-in), from factory DIAG-032's RESULT, "Not sure of", first item.
Governing: seldon AD-037-R16 (AD-037 ADDENDUM 04: a terminal task stops its session); seldon SEL-034; factory F-026 (his holds are not lifted).

This reports what factory read. It is a question with a reading behind it, not a finding: nothing was run.

## 1. What the factory saw

- SEL-041 was superseded on the operator's word ("hold": it must not go live in hazbrief before its submission)
  while the dispatcher's merge gate ran. Its finish records `graph_state_observed: in_progress`, and it did not merge
  only because that gate timed out (factory `docs/evidence/diag032/README.md` sections 2 and 6;
  `docs/evidence/diag032/timelines.txt`).
- `seldon/commands/dispatch_worktree.py`: the finish reads the task's state once (line 1366, `graph_state =
  S._state_of(...)`), and the finish rule routes a terminal state to `session_failed` (`seldon/core/finish_rule.py`
  line 135). `_merge` (line 2416) reads no task state before the fast-forward; the state is next read in
  `_finish_merged` (line 3189), after the fast-forward.
- `tests/test_sel034_terminal_task_stops_session.py` has no case of a transition to a terminal state after the
  finish's read and before the merge.

## 2. What the factory did not check

- Whether another path between the finish and the fast-forward refuses a terminal task (a station, the lease, the
  re-gate after a rebase). Only the lines above were read.
- What `_finish_merged` does with a task that is already terminal when it reads it.

## 3. What is asked

Answer whether a task moved to `withdrawn`, `superseded` or `rejected` by another hand after its finish's state read
and before its fast-forward is kept from merging. If it is, name the line and add the test that shows it. If it is
not, the operator's word to stop work lands on main anyway when his timing falls in the gate's minutes; decide the
fix in seldon's own record (for example, a state read under the pass lease immediately before the fast-forward).
