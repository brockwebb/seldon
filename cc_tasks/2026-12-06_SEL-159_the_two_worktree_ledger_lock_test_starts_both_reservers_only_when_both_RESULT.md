# RESULT: SEL-159, the two-worktree ledger-lock test starts both reservers only when both are ready

**Done, with a residual red filed.** The fixed `time.sleep(0.5)` before `go` is gone. Each reserver now writes
`ready-<name>` after its imports and `primary_checkout`, and the test writes `go` only when both files exist, with a
60 s bound that fails by name. Under load the old procedure did not go red in 600 runs. Its precondition did break:
14 runs had a reserver still importing when `go` was written, by up to 271 ms. The fixed procedure then went red
once in 300 runs (`[30, 0]`, both reservers ready before `go`). A timed round of 600 more runs showed a second cause
that the fix does not touch: `flock` lets one reserver re-take the lock while the other waits, for up to 0.495 s. A
whole 30-grant run can be as short as 0.203 s. Per the task, that is recorded and filed as **SEL-207** (task
`a49cef90`), not fixed here. Mutual exclusion held in all 1,500 runs (exactly 30 granted every time).
`seldon/core/worktree.py` is unchanged.

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-06_SEL-159_the_two_worktree_ledger_lock_test_starts_both_reservers_only_when_both.md`. It has no addenda.
**Recall used:** none. The hits (SEL-157R, SEL-148, SEL-066, DIAG-001, SEL-004, SEL-143, arnold ADR-014, AD-029) were read through their titles and reasons. The method came from the task's own prior art, factory FAC-255's `docs/evidence/fac255/`, whose load and harness pattern `reproduce.py` follows.
**Spend:** 106,651 tokens at `part_complete` Part A (est. 0.3M), wall 3,148.8 s, most of it the four bounded load rounds.

**Failure class:** test:seldon:tests/test_worktree_shared_state.py | seen before: 1 (seldon:SEL-066) | cause: two races in the test, both under load: the fixed sleep let go precede a reserver's imports by up to 0.271 s, and after both were ready flock gave no order among waiters, so one reserver waited up to 0.495 s while the other re-took the lock, longer than a whole 30-grant run of 0.203 s or more; the first is removed, the second gave 1 red in 300 fixed runs and is filed as SEL-207 (record: seldon docs/evidence/sel159/reproduce.md) | change: removes the cause | sfv: none (a timing race in a test's start of two child processes: no pipeline state was lost, invented or superseded)

## Part A

1. **Reproduce.** `docs/evidence/sel159/reproduce.py` runs the procedure in WORKERS processes beside busy-loop and
   fork-storm load (FAC-255's method). Mode `old` is the pre-SEL-159 body copied, with each reserver's ready time
   added. The bound was 300 runs per round. Round 1 (12 spinners, load1 median 31.5) and round 2 (24 spinners, load1
   median 45.3, max 58.6) both had **0 reds of 300**. In 1 and 13 runs respectively a reserver became ready after
   `go`, by up to 0.271 s, and the splits skewed to as far as `[4, 26]`. So the Async Wait mechanism was observed,
   but the red it can cause was not reproduced within the bound.
2. **Fix the test.** `tests/test_worktree_shared_state.py`: `RESERVER` writes `ready-<name>`; the new helper
   `_reserve_in_both_worktrees` waits for both files (bounded by `READY_TIMEOUT_S = 60`, failing by name if one is
   not ready or has exited), writes `go`, collects the grants, and kills any reserver still running on the way out.
   The fixed sleep is removed. The test's assertions are unchanged.
3. **Show it held.** Mode `new` calls the test's own helper. With the same 300-run bound at 24 spinners there was
   **1 red**: `[30, 0]`, load1 34.7, both reservers ready before `go`. The task names this case: "the lock is the
   suspect, and that is recorded and filed as a defect of its own, not fixed here". To find out what it was, mode
   `diag` (the fixed order plus a reserver that times its first and last ask and grant) ran 600 runs at 24 spinners:
   0 reds. A reserver's first wait while the other held and re-took the lock had median 0.070 s, p99 0.354 s and
   max 0.495 s. One run went `[1, 29]` with the loser blocked 255 ms. `flock(2)` promises exclusion, not an order
   among waiters. So the residual red is lock barging meeting the test's `all(g > 0)`, which asks for a fairness the
   lock never promised. The lock did not fail: every run granted exactly 30. All of this is in
   `docs/evidence/sel159/reproduce.md`, with the run records (`runs_*.jsonl`, `.log`) and `summarize_diag.py`.
4. The failure-class line is above. Which cause produced the two recorded reds (SEL-066, SEL-148) is not known.
   Neither recorded timings, and both causes can give `[0, 30]`.

## Checks

- `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_worktree_shared_state.py -q -p no:cacheprovider -k ledger_lock_holds`: 1 passed, 5 deselected (10.07 s).
- `test -f docs/evidence/sel159/reproduce.md`: exits 0.
- The whole file, `tests/test_worktree_shared_state.py -v`: 6 passed in 61.86 s. A first foreground attempt of the
  file plus the check ran past this session's 400 s command limit and was killed. A detached re-run finished in 62 s.
  The stall was not diagnosed; it was not in the changed test, which was the first to finish in the re-run.

## Filed

- seldon: cc_tasks/2026-12-09_SEL-207_the_two_worktree_ledger_lock_test_asserts_the_contention_it_needs_not_a_fairness_flock_does_not_give.md

## About the one filed

SEL-207 (`a49cef90`, After this task) changes `all(g > 0)` to an assertion the lock does promise. The recommendation
is that the two reservers' asking windows overlap, which shows they contended. The exactly-30 and ledger-placement
checks stay. It forbids changing `worktree.py`, which is `flock` so that it excludes ai-readiness-kg's `kg/spend.py`.
Until SEL-207 lands, this test can still go red under heavy load, at about 1 in 1,200 runs measured here.
