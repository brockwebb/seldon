# RESULT: SEL-078, the parallel union-merge test stops failing under load

**The finding, in plain words.** `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`
failed because of a real race in the merge round. The test's setup was not at fault, and neither was the retry.
Under the pass lease, the round commits main's event store and then runs `git merge --ff-only`. Other processes
append to that same file without the lease. In the test, that was task b's supervisor and its merge gate
(`dispatch_worktree_named`, `gate_run`). When one of their lines landed between the commit and the fast-forward, the
store in the primary checkout was modified. Task a's branch had appended to the store too, so git refused to
fast-forward (`ff_refused`, "Your local changes ... would be overwritten by merge: seldon_events.jsonl"). Under load
this cost a its first two attempts. Its third attempt then found b merged (`main_kept_moving`), and that is the only
reason the record kept. So `main_kept_moving` named the wrong cause. Nothing outside the dispatcher moved main.
**A real dispatcher can hit this.** Parallel worktree tasks, the stations, and sessions that write to the primary's
store (FRICTION-001) all append without the lease, and the gate's own `-n 6` load widens the window. The fix:
every append to the store and the round's commit-to-fast-forward window now share one lock (AD-034-R43,
`events.store_lock`).

**Task:** `cc_tasks/2026-11-30_SEL-078_the_parallel_union_merge_test_stops_failing_under_load_so_finished_work_is_not_kept_off_main_by_it.md`
(`dec54b2d`). **Branch:** `worktree-parsed-frolicking-jellyfish`, base `518e4aa` (main). Not merged or completed
here: the dispatcher merges on green and completes.
**Addenda:** none exist (`*parallel_union_merge_test_stops_failing_under_load*ADDENDUM*.md` matched nothing).

**Commits:**
- `0af1ead`: the fix (`events.store_lock`, the round holding it), `tests/test_sel078_store_lock.py`, AD-034 ADDENDUM 19
  with its register record, the red proof and the baseline evidence.
- `f579bae`: this RESULT's first version and the evidence files.
- `2104901`: SEL-007's one-write spy now watches `os.write` (see Suite).
- `68a197f`: the SEL-052 test no longer leaks `SELDON_MCP_CHILD`. This was the one red in the full suite (see Suite).
- Last commit: this RESULT, completed.

Recall used: none. The SEL-047, SEL-049, SEL-060, SEL-065 and SEL-068 RESULTs only repeat the failure counts the
task quotes. SEL-049's note that "record commits moved main during b's merge" turned out to be wrong: the
instrumented runs below show the moves were not commits but uncommitted appends. AD-034-R42 and AD-037-R6 were read
for B3 and for the stations. None of the hits changed the approach. What did change it was this repository's own
ADDENDUM 09 (AD-034-R19) and ADDENDUM 11 (evidence 3, HB-189): the same window, closed then for other writers.

## Part A: the cause

### A1. Reproduced on main, with counts

The runner is `/tmp/sel078/runner.py`. It runs the one test node N times, k at a time, beside b CPU burners
(`/usr/bin/yes`), with `-p no:randomly`, and gives each run its own `--basetemp`, so a failing run's scratch
repository can be read afterwards.

| Tree | Condition | Runs | Failed | Evidence |
|---|---|---|---|---|
| main `518e4aa` | under load: 4 at a time beside 6 burners, load1 32 to 49 | 16 | **11** | `docs/evidence/sel078/main_under_load.txt` |
| main `518e4aa` + three `click.echo` lines (each attempt's outcome) | the same load, load1 45 to 62 | 8 | **6** | `docs/evidence/sel078/instrumented_attempts.txt` |
| main `518e4aa` | alone: 1 at a time, no burners, load1 10 to 26 (the host's own) | 8 | **0** | `docs/evidence/sel078/main_alone.txt` |

Runs 16 to 19 of the first batch were stopped and are not counted, because I edited the tree under them.

Alone, the test did not fail in 8 runs, but the race was still there. In one run task a lost two rounds and merged
on its third and last attempt, and b lost one. A failure alone needs only one more lost round. So SEL-065's "fails
alone" fits a host with this much load of its own.

How each task's merge ended, from `dispatch_finished` in each run's scratch store:

| Tree, condition | a merged, attempt 1 | a merged, attempt 2 or 3 | a blocked (attempt 3) | b merged, attempt 1 | b merged, attempt 2 |
|---|---|---|---|---|---|
| main, under load (16) | 0 | 5 | 11 | 12 | 4 |
| main + echo, under load (8) | 0 | 2 | 6 | 6 | 2 |
| main, alone (8) | 7 | 1 | 0 | 7 | 1 |
| **this branch, under load (20)** | **20** | 0 | 0 | **20** | 0 |

### A2. Why task `a` ends `blocked`

- **What each attempt met.** In every failing instrumented run, a's supervisor printed the same three lines:
  `attempt 1: ff_refused` and `attempt 2: ff_refused`, both with git's "Your local changes to the following files
  would be overwritten by merge: seldon_events.jsonl", then `attempt 3: main_kept_moving
  arrived=['cc_tasks/b_RESULT.md', 'seldon_events.jsonl']`. b's own first attempt was sometimes refused the same way
  (it merged on its second).
- **What moved main.** Main's reflog in a failing run (`/tmp/sel078/main_load/bt_0/...`, 12:33 to 12:35) holds only
  `record:` commits of the event store, b's fast-forward (`564c78e`), and the finishes. Between a's journal commit and
  its `git merge --ff-only`, b's supervisor appended `dispatch_worktree_named` and its merge gate's `gate_run` to the
  primary's store. Those lines were committed on a's next round (`a888e83`, `52c991f`). The worktree branch's reflog
  shows a rebased three times (onto `7c5753b`, `3a85b3f`, `a888e83`) and never reached b's merge.
- **Which of the three it is.** It is not the test's setup: the test's two tasks do what any two parallel tasks do.
  It is not the merge's retry: each retry met a fresh append, and a retry-until-accepted loop would only narrow the
  window. It is **a true race in the merge round**. The pass lease serialises merges and passes, not the processes
  that append to the store. AD-034-R19 committed what was dirty at the commit, and nothing covered what landed after
  it.

## Part B: the fix and its proof

### B1. The fix (commit `0af1ead`)

- `seldon/core/events.py`: `store_lock(path)` holds an exclusive `flock` on the store file. `append_text(path, text)`
  is the one locked append, and `append_events` uses it. The lock is re-entrant in the holding process, so the
  round's own appends do not wait on themselves. A waiter compares the inode it locked with the one at the path and
  retries on the new file, because git's fast-forward writes the store as a new file. Prior art: Dijkstra's mutual
  exclusion, POSIX advisory locking, and AD-034-R8's flock discipline (`worktree.locked`, DD-022).
- `seldon/core/kept_events.py`: `append_raw` (the kept-events reconcile's append to main's store) goes through
  `append_text`.
- `seldon/commands/dispatch_worktree.py` (`_merge`): the round holds `store_lock` from `_record_journals` through
  `git merge --ff-only`. It releases the lock right after the fast-forward, and before any `unmerged` block it
  records, because the finish commits, notifies and pushes, and a process those steps start must be able to append.
- The decision: AD-034 ADDENDUM 19, ruling **AD-034-R43**. The register record is
  `docs/decisions/register/pending/00001_54adeff2399a89f9_seldon-ad-034-r43_accept.yaml` (`decided_by: cc:dec54b2d`),
  which the merge numbers.

**A test that fails first.** The cause is in the merge, so `tests/test_sel078_store_lock.py` reproduces the race
deterministically instead of waiting for it. A `post-commit` hook in the scratch project fires on the round's journal
commit, starts another process that appends to the primary's store, and waits for it, with `merge_attempts: 1`.
- On main `518e4aa` it fails: `{'attempts': 1, 'files': ['seldon_events.jsonl'], 'reason': 'ff_refused', ...}`
  (`docs/evidence/sel078/red_merge_window_on_main_518e4aa.txt`).
- On this branch it merges on attempt 1, and the appended line lands once, after the fast-forward.

Three more tests cover the lock itself:
- another process's append waits while the store is held, and lands after the holder's own;
- an append that waited on a file which was then replaced writes to the new file (a lost line without the inode check);
- `release()` ends the hold early and is idempotent.

All four failed on main (the three lock tests with `AttributeError: ... no attribute 'store_lock'`).

No skip, xfail, rerun plugin or widened timeout was added. The union-merge test itself is unchanged.

### B2. The proof: 20 runs under the load that made it fail

| Tree | Condition | Runs | Failed | Evidence |
|---|---|---|---|---|
| this branch at `0af1ead` | 4 at a time beside 6 burners (as A1), load1 50 to 91 | 20 | **0** | `docs/evidence/sel078/fixed_under_load.txt` |

All 40 merges, a's and b's across 20 runs, landed on their first attempt. On main under load, a never did (see the
table in A1). This load was heavier than the baseline's, because the host was also running other work: load1
reached 91.

### B3. Is AD-034-R42 still needed?

**Yes. This does not replace it.** R42 redrives a task blocked `regate_red` when main's own scheduled run was red at
its base. That is the class SEL-074 fell into: its re-gate was red because of this test, which was main's red, not
SEL-074's. Once this lands, this test stops being a source of main's red, so R42 would have had one less case to
answer. But R42 answers any red of main's own: another flaky test, a red a merge brought in, or a gate killed at its
limit. None of those is touched here. It stays ruled and not built, as ADDENDUM 16 left it.

## Acceptance checks

- Part A: `sh -c "grep -q 'test_union_merge_of_two_event_appends_is_valid' cc_tasks/*parallel_union_merge_test_stops_failing_under_load*_RESULT.md"`
  passes (this file).
- Part B: `python -m dotenv run -- python -m pytest tests/test_dispatch_parallel.py -q -p no:cacheprovider`
  passes on this branch: **14 passed in 555 s** (`EXIT=0`, run at `2104901`).

## Suite

The project's gate command ran on this branch at `2104901`, which holds every code change: `pytest tests/ -q -p
no:cacheprovider -n 6`, under dotenv, with `PYTHONPATH` set to this worktree.

Result: **4,174 passed, 8 skipped, 1 failed in 3,505 s** (58 min, `EXIT=1`).

The one failure was `tests/test_friction001_mcp_head.py::test_the_mutating_tool_runs_the_checkouts_current_code`.
The tool answered without the marker, so it ran in process, not in a fresh child. The cause is another test, not
this branch. `tests/test_sel052_mcp_stale_schema.py` runs `mcp-call` in the test process through CliRunner, and
`mcp-call` sets `os.environ["SELDON_MCP_CHILD"] = "1"`. That leaves every later tool on the same xdist worker
running in process. Run in that order with `-p no:randomly`, the pair fails on main `518e4aa` and failed on this
branch the same way. Alone, the file passed (4 passed).

It is the same kind of defect this task exists for: a gate red the branch did not cause, which can block any
merge. The fix is test-only, so it is made here, in commit `68a197f`. The SEL-052 test registers the variable with
monkeypatch, so it is undone. The ordered pair then passes (6 passed). No product code changed for it.

Before the full run, these ran on the branch:
- `tests/test_events.py`, `test_sel007_atomic_multi_event.py`, `test_legacy_events.py` and
  `test_verify_event_log.py`: 100 tests.
- `tests/test_sel078_store_lock.py`: 4 passed.

One SEL-007 test spied on `open` to prove a batch goes down in one write. The batch is now one `os.write` on the
locked descriptor, so the spy now watches `os.write` (commit `2104901`). The behaviour it asserts is unchanged.

## Spend

- Part A's boundary: 208,066 tokens and 2,377 s of wall time, against a planned 400k (0.5 of the 0.8M estimate).
- Part B's boundary: 236,368 tokens cumulative and 6,771 s, against the 0.8M estimate.
- The final figure is the dispatcher's. Most of the wall time went to the loaded runs: 52 runs of the test, plus the
  58-minute suite. No model calls were made outside this session.

## Open, for the operator or a later task

1. **The other journals keep the window.** The prior-art query log and the verdict ledger are still committed by
   AD-034-R19 without this lock. The verdict ledger is written through squiddy's single write path, which seldon does
   not own, so a lock taken only on seldon's side would be one-sided. ADDENDUM 19 §2 says so. HB-155 was this class
   for the query log.
2. **The block record keeps only the last attempt's reason.** That is why five tasks read this failure as
   `main_kept_moving`. Recording every attempt's reason on `dispatch_finished.merge` would have named `ff_refused`
   at the first failure. This is a small change, and it is not made here (scope).
