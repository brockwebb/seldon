# SEL-159: the two-worktree ledger-lock test under load, before and after the ready-file wait

Machine: the shared macOS host (10 CPUs), 2026-12-09 from about 03:15 to 04:05 local time, with other sessions' work
running (load1 about 16 to 19 before any of this task's load). The harness is `reproduce.py`. It adds its own load the
way factory FAC-255 did (`../factory/docs/evidence/fac255/busy_load.py`): SPINNERS busy-loop processes plus two
processes forking `/usr/bin/true`, and WORKERS harness processes running the test's procedure side by side. Each run's
`load1` is in its record.

Files: `reproduce.py` (modes `old`, `new`, `diag`), `summarize_diag.py` (prints the diag tables below), and the run
records `runs_old_round1.jsonl`, `runs_old_round2.jsonl`, `runs_new_round1.jsonl`, `runs_diag.jsonl` with their `.log`s.

The bound: 300 runs per round, stated before each round was started. A red is a run where either reserver got 0
grants or the total was not 30.

## Step 1: the old procedure (mode `old`)

The pre-SEL-159 test body, step for step (start both reservers, fixed `time.sleep(0.5)`, write `go`). The reserver
also prints the wall time at which it finished its imports and `primary_checkout`, relative to the moment `go` was
written (`ready_after_go_s`; positive means the reserver was still starting when `go` appeared).

| round | load | runs | reds | load1 min / median / max | runs with a reserver ready after `go` |
|---|---|---|---|---|---|
| 1 | 12 spinners, 6 workers | 300 | 0 | 18.5 / 31.5 / 34.8 | 1 (by 0.014 s) |
| 2 | 24 spinners, 10 workers | 300 | 0 | 11.1 / 45.3 / 58.6 | 13 (by 0.012 s up to 0.271 s) |

**The old procedure's red did not reproduce within the bound (0 of 600).** The precondition it relies on did break:
in 14 of the 600 runs, a reserver was still importing when `go` was written, by as much as 271 ms. The grant splits
of round two's 13 late runs were `[19, 11] [17, 13] [7, 23] [7, 23] [16, 14] [20, 10] [4, 26] [20, 10] [10, 20]
[16, 14] [12, 18] [13, 17] [13, 17]`. A late start skews the split but did not reach `[0, 30]` here. A full run of 30
grants took at least 0.203 s (diag, below), so a start later than that would give 0 grants. That is the Async Wait
race the task hypothesised. It was observed as a mechanism, but the red it can cause was not.

## Step 2: the fix

`tests/test_worktree_shared_state.py`: each reserver writes `ready-<name>` after its imports and `primary_checkout`
and before it polls for `go`. `_reserve_in_both_worktrees` waits for both files, up to `READY_TIMEOUT_S` (60 s), and
then writes `go`. It fails by name if a reserver exits or is not ready by then. The fixed sleep is gone.
`seldon/core/worktree.py` is unchanged.

## Step 3: the fixed test (mode `new`, the test's own `_reserve_in_both_worktrees`)

| round | load | runs | reds | load1 min / median / max |
|---|---|---|---|---|
| 1 | 24 spinners, 10 workers | 300 | **1** | 25.9 / 48.4 / 51.7 |

The red: worker 6, run 2, load1 34.7, `granted == [30, 0]`. **Both reservers were ready before `go`.** The task
anticipated this case: "if ... a red with both reservers ready before go, the lock is the suspect, and that is
recorded and filed as a defect of its own, not fixed here." The `new` mode recorded no timings, so a `diag` round
was run to see what the lock does once both are ready.

## Step 3b: what happens after `go` (mode `diag`)

`diag` uses the fixed test's order (both ready, then `go`). Its reserver reports, relative to `go`, when it saw
`go`, when it first asked for the lock, and its first and last grant. It ran 600 runs with 24 spinners and 10
workers, at load1 28.3 / 51.8 / 58.3, and had **0 reds**.

| measure | median | p99 | max |
|---|---|---|---|
| later reserver's `saw_go` (s after `go`) | 0.058 | 0.144 | 0.198 |
| one run's grant span, first grant to last (s) | 0.467 | (min 0.203) | 0.807 |
| a reserver's wait for its first grant while the other held and re-took the lock (s) | 0.070 | 0.354 | 0.495 |

219 of those 600 first waits were longer than 0.1 s, and 76 were longer than 0.2 s. The most lopsided run was
`[1, 29]`. Its loser asked at 0.071 s and got its only grant at 0.326 s, while the winner was granting from
0.035 s to 0.553 s. The loser was blocked in `flock` for 255 ms while the winner released and took the lock again
over and over.

`flock(2)` (macOS man page, DESCRIPTION) promises exclusion and that a blocked caller waits "until the lock may be
acquired". It promises no order among waiters. A process that releases and asks again at once can take the lock
back before the woken waiter runs. This is lock barging, as opposed to FIFO hand-off.

The `[30, 0]` red happens when a reserver's first wait (barging, plus a late wake after `go`) lasts longer than the
other reserver's whole 30-grant run. The tails above (wait max 0.495 s, span min 0.203 s) overlap, which is
consistent with a rate of about 1 red in 1,200 fixed-procedure runs (1 of 300 `new` plus 0 of 600 `diag`, with
`old`'s 600 not counted).

**Mutual exclusion held in every one of the 1,500 runs.** Every run's total was exactly 30. The ledger's property
(decision 5, one cap across worktrees) never failed. What fails is the test's `assert all(g > 0 for g in granted)`,
which asks for a fairness `flock` does not give.

## What this establishes

- The fixed sleep was an Async Wait race (Luo et al. 2014). It is removed: no run of the fixed procedure started
  with a reserver unready.
- It was not shown to be the cause of the SEL-066 and SEL-148 reds. Those reds need a start later than the other
  reserver's whole grant run, and no such start was seen in 600 old-procedure runs. The fixed procedure's own red, and
  the waits measured in diag, show a second cause that remains after the fix: `flock` lets one reserver barge.
  Either cause can produce `[0, 30]`. Which one produced the two recorded reds is not known (they recorded no
  timings).
- The fixed test still goes red under heavy load, at about 1 in 1,200 runs. The task forbids changing the lock or
  retrying, so this is filed as its own task (SEL-207), not fixed here.
