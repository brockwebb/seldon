# SEL-079 ADDENDUM 01: a read-only diagnosis of the failure, the observation that decides it, and the tracked-against-untracked experiment

**From:** factory coordinator, Desktop thread FCT-11, 2026-11-30 14:50 EST.
**His words (14:08 and 14:26 EST):** "I don't want Band-Aid slapped on or brittle kludges applied or yet another vibed coded workaround that doesn't actually address the underlying cause." "This is a serious undiagnosed issue. And if it's going to eat hours every time this thing pops up, you're losing so much productivity over it."

A read-only diagnosis ran in the Desktop thread (code and logs at main `0d76566`; no test was run, nothing was written). What follows is its report, condensed. Every line is a hypothesis with a reference for this task to check, not a finding of this task. Where this task's own evidence disagrees, the evidence wins and the RESULT says so.

## 1. The failure: most likely the wait's ceiling, with one alternative the log cannot exclude

- Order after a merge: fast-forward (`dispatch_worktree.py:1650`), `walk_to_completed` (:2053), finish event (:2086-2092), `sweep` (:2095), `_record_and_push` (:2096), pass lease released, worktree lease released in `dispatch_supervise`'s `finally` (:729). So every merged task is `completed` before its lease is released, and the tail between them is unbounded: a hooked store commit (three `python -m seldon hooks` interpreter starts, `hooks.py:112-166`) and a `git push` with no timeout (`core/dispatch.py:1788`).
- Gate log lines 142-151: task a's supervisor log ends at `sweep: removed .claude/worktrees/a` with no `record:` or `push:` line; b's has both. At the read, a was inside its final store commit.
- Not the event-store race SEL-078 fixed: these stubs never append to the store (`tests/test_dispatch_parallel.py:138-139`), and both tasks merged.
- Not SEL-076's branch: its diff to `dispatch_worktree.py` touches nothing between the fast-forward and the lease release, and the test file is unchanged.
- The test's ceiling is 90 s (`:70`, `:96`) while the same file grants 60 s each to the rendezvous, the gate and the lease wait (`:35-36`, `:44`); a sibling test of the same shape took 130 to 155 s under load with every merge on its first attempt (`docs/evidence/sel078/fixed_under_load.txt`).
- **Not excluded:** a hung or killed supervisor leaves the same snapshot. Supervisor log lines carry no time, and `_settled` reads the lease body's holder, which stays set after SIGKILL.

**The observation that decides it (do this first, in Part A):** rerun under SEL-078's load recipe with basetemp kept, and print in the timeout message each lease body, whether its holder is alive, and elapsed seconds. `holder: null` with a release just past the deadline means slow; a named holder means dead or hung. If the failing gate's scratch project still exists (`pytest-2340/popen-gw5/test_two_disjoint_non_exclusiv0/proj/.seldon/leases/a.lock`), read it before anything else.

If it is "slow", the cause to report is not "90 is too small". It is why a finished, merged task holds its lease through hooked commits and a push. A larger number is the fix this task forbids. Say what bounds that tail and what should.

## 2. SEL-078's lock (merged 19:38Z): what to verify while reading this file's waits

- All 24 `append_event(s)` call sites and `kept_events.append_raw` take it. The prior-art query log and the verdict ledger (AD-034-R19's other journal class) do not (`prior_art.py:1534`).
- It is a blocking `flock` with no timeout. The round holds it across up to two hooked commits, a rebase, a dedupe commit and the register check (`:1607-1651`), and every append in every process blocks meanwhile. A child started inside that window that appends synchronously (any project hook) would deadlock the round with both locks held; `tests/test_sel078_store_lock.py:42-44` gives up after 10 s to avoid exactly that.
- Windows it leaves open: the two other journals; commits to main made without the lease between `:1620` and the fast-forward (`cc.py:747`, `governing_commit.py:394`, `desktop_commit.py:652`); the pass's reconcile-then-read for c7 (`dispatch.py:1671-1676`). `append_events` hard-codes the file name (`events.py:17`) while the round locks the configured path.
- AD-034 ADDENDUM 19 §2 says its external prior art was "cited from memory and were not fetched". The operator's standing rule is that nothing is cited without a held copy. Report this in the RESULT; do not fix the addendum here.

List in the RESULT which of these this task confirmed, which it found wrong, and which it did not check.

## 3. The design question, and the one experiment asked of this task

The diagnosis counted fourteen fixes of this class in eleven weeks (2026-09-16 to AD-034-R43 today). AD-034-R19, R27 and R43 close the same commit-to-fast-forward window three times in 18 days, each for a different writer. Since 2026-11-23, 298 of 661 commits on main are `record:` commits. No record weighing why the event store is a tracked file in the working tree was found; it entered git in `cecc3e1` (2026-03-15).

Counter-evidence: seldon's own store holds 12 merge blocks, none `ff_refused` or `main_kept_moving`. Seldon runs `max_parallel: 1`, so here the placement has cost merges only through tests of the parallel path run under gate load. That changes for any repository that opts in to parallel work.

**Add to Part A, as its last step:** the scaffold already takes `track_store=False` (`dispatch_scaffold.py:57-68`). Run the union-merge test on `518e4aa` (before R43) and this task's test on main, each tracked against untracked, 16 to 20 runs under SEL-078's load recipe, and record failures and settle time in one table. Put that table and one plain sentence on what it shows in the RESULT's first lines.

**Do not** redesign the store, move it, or propose a replacement here. Whether its placement is the cause is a decision for after this table exists; the table is what this task owes.

## 4. Other ways a finished task's merge is blocked under load (listed, not for this task to fix)

Any single red in the full suite blocks (`:1601`; AD-034-R42 is ruled, not built). `merge_lock_timeout_s` expiry releases the lease with no finish and the next pass blocks the task `released_unfinished` (`:964`, `:500`). `git push` and the notifier run under both leases. Three attempts with no wait between them, and only the last reason kept (`:1625`, `:1655`). Name in the RESULT any of these this task saw happen.
