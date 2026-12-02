# ADDENDUM 01 to 2026-12-02_SEL-098_a_project_may_opt_in_to_optimistic_dispatch_decided_at_the_merge_and_a_kept_branch_holds_what_it_wrote: reuse SEL-097's write-set measurement, and a `writes` edge still holds a pair apart under `optimistic`

**Author:** OODA knowledge source on 11da0b83 (AD-038-R16)
**Date:** 2026-12-02. **From:** SEL-097's RESULT
(`cc_tasks/2026-12-02_SEL-097_a_precedes_edge_says_its_kind_and_a_writes_pair_is_held_apart_but_not_ordered_RESULT.md`).

Both premises still hold. SEL-097 changes no premise, Part split or acceptance check. It does change what Part A item 2
and Part B item 1 build on, as follows.

## 1. Part A item 2: the one launch hold that stays for undeclared tasks

SEL-097 built AD-034-R48's planner rule in `plan_launches` (`seldon/core/dispatch.py`). A candidate whose
`writes_with` names a running partner, or a partner already chosen this pass, is deferred as `writes_edge`
(`D.DEFERRED_WRITES_EDGE`). The base task says "keep its planner rule intact". Read Part A item 2's "two undeclared
tasks are never held apart at launch" with that exception: **two undeclared tasks joined by a `writes` edge are still
held apart under `optimistic`.** The hold comes from the edge, which an author wrote, not from a declared write set.
It stays even when neither task declares `Exclusive` or `Touches`.

Add this control to `tests/test_sel098_optimistic_launch.py`. Under `optimistic`, two undeclared tasks with no edge
launch together. The same two tasks with an `a -writes-> b` edge do not: one of them is deferred `writes_edge`. c2
still does not wait on a `writes` predecessor (`D.c2_criterion`, `writes_not_waited`). Neither concurrency mode
changes that.

## 2. Part B item 1: measure the kept branch with `seldon/core/edge_writes.py`, not a second measurer

SEL-097 added `seldon/core/edge_writes.py`. Its `measured_writes` already reads a kept branch's write set the way
SEL-093 did, as `kept_branch_diff`: `git merge-base <launch base> refs/heads/<kept>`, then `WT.changed_files` from that
fork. It reads the branch and base from the task's latest `dispatch_finished`. Its `met` removes `merge=union` paths
from both sides through `seldon.core.worktree.union_files`.

R46's held set ("non-union paths changed since its fork") is that same measurement. Build the hold on these functions,
or factor a shared helper out of them. Do not write a second fork-diff or a second union filter. Two measurers would
let the hold and the `edge_writes_met` audit disagree about one branch.

Add `seldon/core/edge_writes.py` and the `edge_writes_met` block in `_merge` (`seldon/commands/dispatch_worktree.py`,
where it imports `edge_writes as EW`) to the base task's read-first list. The hold's wait goes in that same merge
round, so read how that block is ordered against the fast-forward first.

## 3. Traps the RESULT recorded

- If Part A or B adds a column to the dispatcher's `_tasks` query, add it to the fake rows in `tests/test_moving.py`
  as well. SEL-097's first full-suite run failed there (`KeyError: 'writes_with'`, fixed in `83606aa9`).
- SEL-097 left c18 (`D.ooda_waits`) reading `writes` predecessors. That is not this task's scope. Do not change it here.
- `tests/fixtures/dispatch_serial_transcript.txt` was unchanged after SEL-097. Part A item 4's "unchanged" is measured
  against that file.
