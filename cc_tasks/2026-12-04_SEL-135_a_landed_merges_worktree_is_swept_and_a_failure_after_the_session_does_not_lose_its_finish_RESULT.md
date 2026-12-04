# RESULT: SEL-135, a landed merge's worktree is swept, and a failure after the session does not lose its finish

**Task:** SEL-135 (`0a2aea49`). **Branch:** `worktree-modular-percolating-hartmanis`.
**Commits:** `dd27af87` (Part A: the change, its tests, the review record), then this RESULT.
**Addenda:** none (no `*SEL-135*ADDENDUM*.md` exists).

Recall used: none

Spend: 132,760 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 2,837 s), against the
300k estimate.

## Red first

`tests/test_sel135_landed_sweep_and_finish_path.py`, 13 tests, run on `522f680b` before any change: **11 failed,
2 passed** (the two that passed pin behaviour that must not change: a `ReturnError` while closing is recorded, and a
failure to read the return itself is still a refusal). Each failure was the finding's, not the test's:

- the merged sweep returned `[]` for a clean `parts_not_in_merge` tree and for a `return_unfiled` tree;
- `sweep_stale_kept` removed a tree, and deleted its branch with `-d`, though the tree's newest finish landed;
- `optimistic.kept_candidates` listed a `parts_not_in_merge` branch as a kept branch;
- `edge_writes.measured_writes` read a `parts_not_in_merge` merge as "no merge commit and no kept branch";
- `StoreLockTimeout` raised out of `_run`, from `_emit` and from `read_events` (three tests);
- a non-`ReturnError` from `_recorded_answers` and from `_close_each` came back as a `return_unfiled` refusal.

## Part A, item by item

**F-01: one landed predicate.** `seldon/core/stations.py` keeps `LANDED_OUTCOMES` (`merged`, `return_unfiled`,
`parts_not_in_merge`) as the one definition and adds `finish_landed(payload)`. Its readers:

| Reader | Before | Now |
|---|---|---|
| `dispatch_worktree.sweep` | literal `"merged"` | `QS.finish_landed` |
| `dispatch_worktree.sweep_stale_kept`'s merged set | literal `"merged"` | `QS.finish_landed`: a landed tree is the merged sweep's, which never deletes a branch |
| `optimistic.LANDED_OUTCOMES` | own two-outcome copy | the same tuple, imported (`is` the stations one; tested) |
| `edge_writes.measured_writes` | own `("merged", "return_unfiled")` | `finish_landed`: a `parts_not_in_merge` merge's write set is read from its fast-forward |
| `completion_gate.MERGED_FINISH_OUTCOMES` | own copy | derived from the shared tuple as a named subset, `merged` and `return_unfiled`; the comment says why (what lands is not what completes, AD-034 ADDENDUM 25) |

`edge_writes.py` is not in the Touches header. It is the fifth copy of the definition, a reader that treated
`parts_not_in_merge` as kept, which step 2 asks to check, so it was changed with a test.

Readers checked and left as they are:

- `gate_plan.merged_after` and `gate_plan._merged_on_full_pass` read `outcome == "merged"` for AD-034-R39's schedule
  and red-clearing. A `return_unfiled` or `parts_not_in_merge` merge also moves main, so R39 arguably should count
  it. But that changes when the scheduled gate is due, which is not this task's question. It is stated under
  *Limits*, not changed.
- `qc.py:351` and `optimistic.reading` count `merged` against `merge_blocked` for AD-037-R9's measured baseline.
  That population is a fixed definition, and widening it would move a recorded baseline.
- `returns.py:913` reads an `in_progress` task whose newest finish is `merged`. A `return_unfiled` or
  `parts_not_in_merge` finish leaves its task `blocked`, so the clause never sees one.

**F-02: a total after-session audit.** `_read_egress` (`seldon/commands/dispatch.py`) is now a guard around
`_read_egress_of`. Any exception (the store read, the log read, `egress_outside`, any `_emit`) records
`network_read_failed` with `error: "<Type>: <message>"` and returns `[]`. The record carries whatever the reading had
learnt (task id, allowlist, kind) by then. If that record cannot be written either, both errors go to stderr. `_run`
therefore always returns the session's exit code, so the worktree supervisor's `session_pgid` drop and
`finish_session` run.

**F-03: the closing at the merge.** `_file_return_at_merge` catches every exception from `close_at_merge` into
`close_error`. A `ReturnError` is recorded as its message, as before. Any other error is recorded as
`<Type>: <message>`. Both are said with the same `seldon cc return` fix line. The outer `file_return_at_merge` refusal
still covers a failure to read or write the return itself (tested with `resolve_answers` raising).

**The findings' Issues.** F-01 `236c7158`, F-02 `11e938b4` and F-03 `aa8e7b52` already had `REMEDIATED_BY` SEL-135
from registration. `seldon issue update ... --disposition fixed --verified-by <node>` added each one's test. The
review record's table rows now say `fixed by SEL-135; test ...`. `findings.yaml` is left as the reviewer wrote it.

**This task did not** change which outcomes complete a task (`MERGED_FINISH_OUTCOMES` keeps its two members), delete
a branch in the merged sweep (tested: `branch_kept` true and the tip unchanged), widen the network gate, or touch
another repository.

## Acceptance

- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel135 or sel111 or sel112 or sel115"`:
  **62 passed**, 5,205 deselected, 210 s.
- SEL-111, SEL-112, SEL-115, SEL-098, SEL-125, edge-writes, optimistic, completion-gate and sweep tests (`-k`
  union, `-n 6`): **125 passed**.

## Full suite

`python -m dotenv -f .env run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -p no:cacheprovider -n 6` on
`dd27af87`'s tree: **5,259 passed, 8 skipped in 2,016 s (33.6 min), EXIT=0**, green on the first run.

## Limits stated, not fixed

- **R39 reads only `merged`** (`gate_plan.merged_after`, `_merged_on_full_pass`). After a `return_unfiled` or
  `parts_not_in_merge` merge, main has moved, but the scheduled full gate is not made due at once. Whether R39
  should count every landing is an AD-034-R39 question, not this task's. A follow-up should decide it and, if it
  should, import `finish_landed`.
- No live tree was swept. The fix acts on the next pass's sweep. This session did not count how many
  `parts_not_in_merge` or `return_unfiled` trees are on disk now: a dispatched session cannot remove other
  worktrees.
