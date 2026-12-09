# RESULT: SEL-207, the two-worktree ledger-lock test asserts the contention it needs, not a fairness flock does not give

**Done.** The test no longer asserts `all(g > 0 for g in granted)`. It asserts that the two reservers' asking windows
(first ask for the lock to last) overlap, which shows they contended, whatever order `flock` wakes waiters in. To
make that overlap certain rather than likely, whichever reserver first holds the lock keeps it, the first time only,
until the other has written `asking-<name>`. The exactly-30, all-in-the-primary and none-in-a-worktree checks are
unchanged. Red first: SEL-159's harness, run as is in `diag` mode at its load (load1 median 90), went red 29 times in
600. All 48 runs with a reserver at 0 or 1 grants were barging (the starved reserver asked while the other was still
granting), and none was a start race. The changed test, 600 runs at the same load (load1 median 94): **0 reds**, with
25 `[30, 0]`-type splits passing. Every one of the 1,200 runs granted exactly 30. `seldon/core/worktree.py` is
unchanged.

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-09_SEL-207_the_two_worktree_ledger_lock_test_asserts_the_contention_it_needs_not_a_fairness_flock_does_not_give.md`. It has no addenda.
**Recall used:** none. The hits (SEL-203, SEL-004, SEL-066, SEL-148, SQ-012, SEL-143) were read by title and reason. The method came from the task file and SEL-159's evidence (`docs/evidence/sel159/`), which the task names as its basis.
**Spend:** 89,756 tokens at `part_complete` Part A (est. 0.3M), wall 952.4 s, most of it the two 600-run load rounds.

**Failure class:** test:seldon:tests/test_worktree_shared_state.py | seen before: 3 (seldon:SEL-066, seldon:SEL-148, seldon:SEL-159) | cause: the test asserted every reserver gets a grant, but flock gives no order among waiters, so under load one reserver re-took the lock across the other's whole wait and the test read [30, 0] with exclusion intact (record: seldon docs/evidence/sel207/reproduce.md, Step 1: 29 reds in 600, all barging, 0 start races) | change: removes the cause | sfv: none (an assertion about scheduling order in a test of two child processes: no pipeline state was lost, invented or superseded)

## Part A

1. **Red first.** `python docs/evidence/sel159/reproduce.py diag 600 10 docs/evidence/sel207/runs_diag.jsonl --load 24`:
   29 reds of 600, load1 30.7 / 90.1 / 106.0. `docs/evidence/sel207/summarize_diag.py` classifies each run with
   `min(granted) <= 1`. 48 such runs were barging (29 of them at 0 grants) and 0 were start races. In some reds the
   starved reserver asked before the other's first grant and still got none in 40 asks. The asking windows overlapped
   in all 600, by 0.165 s at least.
2. **The change** (`tests/test_worktree_shared_state.py`). Each reserver prints `{granted, first_ask, last_ask}`. The
   checks move into `_assert_one_cap_under_contention`, which asserts `max(first_ask) < min(last_ask)` in place of
   `all(g > 0)`. I went one step past the recommendation, and this is why: with timing alone, the overlap's smallest
   margin was 0.165 s here and 0.187 s in SEL-159. That is the same kind of tail that made the old assertion flaky.
   So the first holder waits inside its first lock for the other's `asking-<name>` file, a condition wait bounded
   by `ASK_TIMEOUT_S = 30` that fails by name, not a sleep. That makes the overlap follow from the procedure:
   - The other's first ask comes before the holder releases, and so before the holder's last ask.
   - The holder's first ask comes before the other's first grant, and so before the other's last ask.

   It holds whatever order `flock` wakes waiters in. A reserver that exits non-zero now fails the test with its
   stderr. A new test, `test_the_ledger_lock_checks_refuse_reservers_that_never_contended_and_admit_any_split`, shows
   the check passes a `[30, 0]` split whose windows overlap and fails one whose windows do not (a start race).
3. **It held.** `python docs/evidence/sel207/reproduce.py 600 10 docs/evidence/sel207/runs_fixed.jsonl --load 24` runs
   the test's own `_ledger_repo`, `_reserve_in_both_worktrees` and `_assert_one_cap_under_contention`. Result:
   `runs 600 reds 0 passes with min(granted) <= 1: 50`, `EXIT 0`, load1 49.6 / 94.4 / 108.5. The overlap was at
   least 0.213 s.

SEL-159's harness mode `new` read the old return shape (grant counts) and no longer runs against this test.
`docs/evidence/sel207/reproduce.py` supersedes it. Modes `old` and `diag` still run. This is recorded in
`reproduce.md`. That task's directory is outside this task's Touches, so it was not edited.

## Checks

- `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_worktree_shared_state.py -q -p no:cacheprovider -k ledger_lock_holds`: 1 passed, 6 deselected.
- `test -f docs/evidence/sel207/reproduce.md`: exits 0.
- The whole file, `tests/test_worktree_shared_state.py -v`, run detached: 7 passed in 23.14 s, EXIT 0.

## Filed

Nothing filed.
