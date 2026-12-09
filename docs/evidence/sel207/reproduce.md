# SEL-207: the ledger-lock test asserts contention, not a fairness flock does not give

Machine: the shared macOS host (10 CPUs), 2026-12-09 from about 09:17 to 09:33 local time, with other sessions' work
running. Load: SEL-159's, 24 spinners and 10 workers (plus two `/usr/bin/true` forkers), for both rounds below. Each
run's `load1` is in its record. The bound, stated before each round: 600 runs.

Files: `runs_diag.jsonl` (step 1, SEL-159's `docs/evidence/sel159/reproduce.py diag`, run as is),
`summarize_diag.py` and its output `summarize_diag.out`, `reproduce.py` (step 3, the changed test's own procedure and
checks), `runs_fixed.jsonl`. The harness logs (`*.log`) are gitignored; their summary lines are quoted below.

SEL-159's harness mode `new` reads `_reserve_in_both_worktrees` as returning grant counts. It now returns one record
per reserver, so that mode no longer runs against this test; `reproduce.py` here supersedes it. Its modes `old` and
`diag` carry their own reservers and still run (step 1 ran `diag`).

## Step 1: red first, and the red is barging

`python docs/evidence/sel159/reproduce.py diag 600 10 docs/evidence/sel207/runs_diag.jsonl --load 24`

| runs | reds (old `all(g > 0)`) | load1 min / median / max | totals exactly 30 |
|---|---|---|---|
| 600 | **29** | 30.7 / 90.1 / 106.0 | 600 of 600 |

The load was heavier than SEL-159's round (median 90 against 52), and the old assertion's red rate went from about 1 in
1,200 to 29 in 600.

`summarize_diag.py` classifies every run where a reserver got 0 or 1 grants: **barging** if the starved reserver first
asked for the lock before the other's last grant (it was waiting while the other released and re-took the lock), a
**start race** if it first asked only after.

| kind | runs with min(granted) <= 1 | of which granted 0 (the old red) |
|---|---|---|
| barging | 48 | 29 |
| start race | 0 | 0 |

Every red is barging. Typical: `[30, 0]` at load1 30.7, the starved reserver asked at 0.048 s after `go`, the other
granted from 0.029 s to 0.277 s, and the starved one's last ask was at 0.282 s: it asked 40 times across the other's
whole grant run and was never woken ahead of the other's re-take. In several reds the starved one asked *before* the
other's first grant (for example asked at 0.009 s, other granted from 0.019 s) and still got none. `flock(2)` (macOS
man page) promises exclusion and that a blocked caller waits "until the lock may be acquired", and no order among
waiters. Exclusion held in all 600 runs.

The asking windows (first ask to last ask) overlapped in all 600 runs, by at least 0.165 s (median 0.275 s). That is
the property the test needs, and it held in every red.

## Step 2: the change

`tests/test_worktree_shared_state.py`, `seldon/core/worktree.py` unchanged:

- Each reserver records the wall time of its first and last ask for the lock and prints them with its grant count.
- The test asserts `max(first_ask) < min(last_ask)`: the two asking windows overlap, so both were contending at once.
  This holds whatever order `flock` wakes waiters in; it is a statement about when each process asked, not about who
  won. `all(g > 0)` is dropped. Exactly 30 in total, all in the primary's ledger and none in either worktree's copy
  stay.
- Overlap is made a property of the procedure, not of timing: whichever reserver first holds the lock keeps it, on its
  first acquisition only, until the other has written `asking-<name>` (which it does just before its first ask). The
  other's first ask therefore precedes the holder's release and so its last ask, and the holder's first ask precedes
  the other's first grant and so its last ask. Without this the overlap rested on timing: step 1's minimum margin was
  0.165 s, SEL-159's 0.187 s, the same kind of tail that made the old assertion flaky. It is a condition wait bounded
  by `ASK_TIMEOUT_S` (30 s, fails by name), not a sleep.
- The checks are one function, `_assert_one_cap_under_contention`, so the harness applies exactly the test's checks.
  A new test, `test_the_ledger_lock_checks_refuse_reservers_that_never_contended_and_admit_any_split`, shows the check
  passes a `[30, 0]` split with overlapping windows and fails one whose windows do not overlap (a start race).

## Step 3: it held

`python docs/evidence/sel207/reproduce.py 600 10 docs/evidence/sel207/runs_fixed.jsonl --load 24`

| runs | reds | load1 min / median / max | totals exactly 30 | passes with min(granted) <= 1 | of which granted 0 | overlap min / median |
|---|---|---|---|---|---|---|
| 600 | **0** | 49.6 / 94.4 / 108.5 | 600 of 600 | 50 | 25 | 0.213 / 0.351 s |

`EXIT 0`. The 25 zero-grant runs are ones the old assertion would have failed; they pass because the lock behaved as
it promises. Barging is no rarer with the change (50 lopsided runs, against step 1's 48), as expected: the lock is
unchanged, and only what the test asks of it changed.
