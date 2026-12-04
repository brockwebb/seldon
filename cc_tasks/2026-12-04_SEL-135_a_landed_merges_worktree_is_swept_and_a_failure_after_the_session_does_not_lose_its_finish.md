# SEL-135: a landed merge's worktree is swept, and a failure after the session does not lose its finish

**Status:** proposed
**Author:** REVIEW-012 (a dispatched session that did not write the reviewed code), 2026-12-04, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-04_REVIEW-012_review_1389_changed_lines_of_seldon_code_merged_since_6eb24625
**Found in:** seldon:docs/reviews/2026-12-04_REVIEW-012_review_1389_changed_lines_of_seldon_code_merged_since_6eb24625/review.md#F-01
**Failure class:** paths:seldon:seldon/commands/dispatch_worktree.py | seen before: 9 (seldon:SEL-047, SEL-074, SEL-075, SEL-078, SEL-115, SEL-117, SEL-124, SEL-125, ...) | cause: "landed on main" is defined in four places and a new outcome reached one (record: seldon/core/stations.py:1382) | change: removes the cause
**Governing:** AD-034-R54 (SEL-112: a finished task's tree is removed whatever its branch's ancestry), AD-034-R41 as amended by ADDENDUM 25 (SEL-111: `parts_not_in_merge`), AD-036-R17 as amended by AD-036 ADDENDUM 24 (SEL-111 Part B: filings close at the merge), REVIEW-003 F-05 (the session_pgid drop).
**Prior art:** single source of truth (one definition that every reader imports, rather than copies kept in step); CLAUDE.md §4 and §15.7 (failures are rows, not crashes); git-worktree(1) (`remove` loses no commit while a ref holds the tree's HEAD).
**Spend:** est. 300k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/dispatch.py, seldon/core/stations.py, seldon/core/optimistic.py, seldon/core/completion_gate.py, tests/test_sel135_landed_sweep_and_finish_path.py, docs/reviews/2026-12-04_REVIEW-012_review_1389_changed_lines_of_seldon_code_merged_since_6eb24625/
**Parts:** A 1.

REVIEW-012 found three faults. In each, a merge or a finish loses its own record or its tree. All three were confirmed on reading the snapshot at `d14d5c7f`. This task also covers F-02 and F-03 (`review.md#F-02`, `#F-03` in the same record).

- **F-01 (major).** `sweep()` reads only `outcome == "merged"` (`seldon/commands/dispatch_worktree.py:3350`).
  - A merge whose completion waits writes no `worktree_kept`. These are `parts_not_in_merge`, new in SEL-111 (`_finish_merged_parts_missing`, `:2715`), and `return_unfiled`.
  - `sweep_stale_kept` reads only `worktree_kept` (`:3428`). So no sweep ever reaches such a tree, and a redrive cuts a new one.
  - The root cause is that "this finish landed" is defined four times:
    - `stations.LANDED_OUTCOMES`, three outcomes (`stations.py:1382`);
    - `optimistic.LANDED_OUTCOMES`, two (`optimistic.py:86`);
    - `completion_gate.MERGED_FINISH_OUTCOMES`, two (`:49`);
    - sweep's literal `"merged"`.
- **F-02 (major).** `_run` calls `_read_egress` after the session's `EXIT=` line (`seldon/commands/dispatch.py:3009`).
  - `_read_egress` guards only the log open. `read_events`, `controls.egress_outside` and `_emit` (store lock and append) can raise out of `_run`.
  - In the worktree supervisor that skips the `session_pgid` drop (`dispatch_worktree.py:1068`) and `finish_session`. The finish is not recorded, and a pass reaps the task as a dead supervisor.
- **F-03 (major).** `_file_return_at_merge` catches only `RT.ReturnError` around `close_at_merge` (`dispatch_worktree.py:2806`).
  - A driver or transition error from `_recorded_answers` or `_close_each` goes to the outer catch-all (`:2785`). That catch-all blocks the merged task `return_unfiled` although its return is filed, which contradicts the comment at `:2803`.

## Part A: one landed predicate for the sweep, and a total after-session audit and merge-time closing

1. Write the red tests first in `tests/test_sel135_landed_sweep_and_finish_path.py` and run them red on this code:
   - a tree whose finish is `parts_not_in_merge` (and one `return_unfiled`), clean, with its HEAD on its branch, is removed by `sweep()` and its branch is kept;
   - `_run` with `_emit` (or `read_events`) raising `StoreLockTimeout` inside `_read_egress` still returns the session's exit code and records `network_read_failed` naming the error;
   - `_file_return_at_merge` with `close_filing` (or `_recorded_answers`) raising a non-`ReturnError` exception returns `status: filed_by_session` with `close_error` set, not a refusal.
2. Fix:
   - **The landed predicate.** Define "landed on main" once, in `seldon.core.stations` (`LANDED_OUTCOMES`, or a `finish_landed(payload)` over it). Have `sweep()` and `sweep_stale_kept`'s merged set read it. Have `optimistic.LANDED_OUTCOMES` import it, and check every reader that treated `parts_not_in_merge` as kept.
     - Keep `completion_gate.MERGED_FINISH_OUTCOMES` as a named narrower subset, because what lands is not what completes (ADDENDUM 25). Derive it from the shared tuple and say why in its comment.
   - **The audit.** Make `_read_egress` total: any exception records `network_read_failed` with the error, best effort (and said on stderr when that emit fails too), and returns `[]`.
   - **The closing.** In `_file_return_at_merge`, catch every exception from `close_at_merge` into `close_error`, named and said as the `ReturnError` branch is. Keep the outer refusal for a failure to read or write the return itself.
3. Run the tests green. Then run the SEL-111, SEL-112, SEL-115 and SEL-098 tests and the full suite.

**This task may not:** change which outcomes complete a task, delete any branch in the merged sweep, widen the network gate, or touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel135 or sel111 or sel112 or sel115"` passes.
