# RESULT: SEL-079, a second parallel-dispatch test fails the merge gate under load

**The finding, in plain words.** `tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge`
timed out because the work took longer than the test's 90 s ceiling. No supervisor was dead or hung. At the
ceiling, task `a`'s supervisor was alive and inside the record commit after its merge, and it let go of its lease
13 s later. It is **one cause, and it is not SEL-078's**. Every commit the dispatcher makes after a merge (the
round's journal commit, the finish's record commit) runs seldon's three git hooks. Each hook is a
`python -m seldon hooks …` process, and `seldon/cli.py` imported all 33 command modules and the Neo4j driver at
start, although a hook needs only `seldon.commands.hooks`. One hooked commit of one event-store line took 8 to 13 s
at load 77, against 0.1 s for the same commit without hooks. Two parallel merges make four such commits one after
another under the pass lease. Under the gate's load that added up to more than 90 s.
**A real dispatcher pays the same cost**, because it makes the same commits under the same two leases on every
merge. In production that costs time, not a block: `merge_lock_timeout_s` is 600 s there, against 60 s in the test.
It turns into a block only if something unbounded under the lease runs past that, and `git push` has no timeout
(Open, item 1).
**The fix:** the CLI loads a subcommand only when it is named (Click's own pattern), so a hook loads `hooks` and
nothing else. A hooked store commit at load ~175 now takes 1.4 s, against 12.8 s on main.

**The tracked-against-untracked experiment (ADDENDUM 01, section 3).** Each row is 16 runs, 4 at a time beside 6
burners, from instrumented copies (A2 says how they were made). "Settle" is the test's wait from its start to both
tasks settled. "Tail" is task `a`'s time from first asking for the pass lease to releasing its worktree lease.

| Test | Base | Store | load1 | Failed | Settle, median / max | `a`'s tail, median | Record commit, median | Evidence (`docs/evidence/sel079/`) |
|---|---|---|---|---|---|---|---|---|
| union merge | `518e4aa` (before R43) | tracked | 44 to 148 | **6** (all `ff_refused`, `ff_refused`, `main_kept_moving`) | 72.5 / 80.0 s | 65.9 s | 9.2 s | `A5_union_merge_518e4aa_tracked_under_load.txt` |
| union merge | `518e4aa` (before R43) | untracked | 34 to 38 | **0** | 22.6 / 27.1 s | 3.4 s | 0.3 s | `A5_union_merge_518e4aa_untracked_under_load.txt` |
| this task's test | main `a80031e` | tracked | 76 to 180 | **0** | 73.7 / 82.6 s | 36.3 s | 13.7 s | `A2_main_a80031e_under_load.txt` |
| this task's test | main `a80031e` | untracked | 38 to 64 | **0** | 38.2 / 43.5 s | 5.0 s | 0.4 s | `A5_main_a80031e_untracked_store_under_load.txt` |

What it shows, in plain words. The tracked store cost these merges in two ways, and each is a separate cause that
can be fixed separately:
- a race on the file. Appends landed between the store's commit and the fast-forward, which is the union test's
  6 of 16 and SEL-078's cause, closed by R43.
- time. Each commit of the store runs the hooks under the lease, which is this task's cause and is fixed here. On
  this branch the record commit takes 1.7 s against 0.3 to 0.4 s untracked (B2).

The untracked rows ran at lower load than the tracked ones, so their settle times overstate the gap. Their failure
counts do not: a race is not a matter of time. Nothing here decides where the store should live; that decision
comes after this table, as the addendum says.

**Task:** `cc_tasks/2026-11-30_SEL-079_a_second_parallel_dispatch_test_fails_the_merge_gate_under_load_and_the_files_other_timed_waits_are_read.md`.
**Branch:** `worktree-silly-booping-graham`, base `a80031e` (main). Not merged or completed here: the dispatcher
merges on green and completes.
**Addenda read:** two files, both named `ADDENDUM_01`.
- `..._ADDENDUM_01_sel078_landed_after_sel076s_gate_so_reproduce_on_both_bases.md` (OODA knowledge source): reproduce
  on both bases, and read each merge attempt's outcome.
- `..._ADDENDUM_01_a_read_only_diagnosis_its_decisive_observation_and_the_tracked_against_untracked_experiment.md`
  (coordinator, FCT-11): the decisive observation, the section 2 list, the experiment, and the section 4 list.
Both are followed below.

**Commits:**
- `6f77e7f`: the fix (`seldon/cli.py` lazy subcommands), `tests/test_sel079_lazy_cli.py` (red on main), and the
  callers that read `main.commands`. Also `_wait_settled`'s fast fail on a dead holder, whose first version was wrong
  (see B1).
- `0c7b0a9`: the corrected dead-holder reading, with its test.
- Last commit: this RESULT and `docs/evidence/sel079/`.

Recall used: none. SEL-047's and SEL-049's RESULTs gave this file's load history, and SEL-060's and SEL-068's
gave none that bears on it. SEL-076's and SEL-074's kept-worktree records are the failures this task explains.
AD-034-R42 and AD-037-R6 were read for B3 and for the stations. None of these changed the approach. The
approach came from SEL-078's RESULT and its runner, and both addenda name that RESULT.

## Part A: the cause

### A1. SEL-078 did not find or fix this

SEL-078's RESULT names `test_union_merge_of_two_event_appends_is_valid` and a race in the merge round, where an
append landed between the journal commit and the fast-forward (`ff_refused`). This test's stubs never append to
the store. In 96 instrumented merge rounds over both bases (A2), no round was `ff_refused`. So step 1's shortened
path does not apply, and all of Part A was done.

The failing gate's scratch project (`pytest-2340/.../proj/.seldon/leases/a.lock`) no longer exists: pytest keeps
only its last three basetemps (`pytest-2626` to `pytest-2628` on 2026-11-30 21:10). It could not be read.

### A2. Reproduced on both bases, with counts

How the runs were made:
- **Runner:** `docs/evidence/sel079/runner.py`, SEL-078's shape. It runs one test node 16 times, 4 at a time,
  beside 6 `/usr/bin/yes` burners, with `-p no:randomly` and a `--basetemp` per run.
- **Instrumented copy:** each base was run from a `git archive` copy made by `docs/evidence/sel079/mkcopy.py`. The
  supervisor prints a timestamped line at each merge attempt's outcome (ADDENDUM 01, amendment 3), at each step after
  the fast-forward, and when it releases its worktree lease.
- **The test's wait in that copy:** past the 90 s ceiling, it keeps watching for up to 300 s more. It prints each
  lease body, whether its holder is alive, and when the wait settled. This is the coordinator's decisive
  observation. A run still fails exactly when the condition was false at the 90 s ceiling, as on main.

| Base | Load (load1) | Runs | Failed | Settle, passing runs (median / max) | Failed runs settled late at | Evidence |
|---|---|---|---|---|---|---|
| main before SEL-078's lock, `e398b1c^` (`2a09e88`) | 34 to 104 | 16 | **4** | 62.5 / 67.1 s | 103.8, 104.2, 103.7, 103.9 s | `A2_pre_lock_e398b1c_parent_under_load.txt` |
| current main `a80031e` (holds the lock) | 76 to 180 | 16 | **0** | 73.7 / 82.6 s | none | `A2_main_a80031e_under_load.txt` |
| current main `a80031e`, 12 burners | 40 to 66 | 8 | **0** | 73.4 / 74.8 s | none | `A2_main_a80031e_heavier_load.txt` |

**Which condition was still false at line 101.** In all four failures, both tasks were `completed`. `a`'s worktree
lease was held, and its holder was alive (`"held": true, "alive": true`). It released the lease 13 s after the
ceiling. That is "slow", not "dead or hung".

The supervisor log matches SEL-076's gate log line for line. At the ceiling, `a` had printed `sweep: removed` and
was inside `_record_and_push`'s commit (`docs/evidence/sel079/A2_pre_lock_failing_run_12_at_the_ceiling.txt`).
From that run's timestamps:
- b's journal commit: 31 s.
- b's record commit: 17 s.
- a's wait for the pass lease: 44 s, which is all of b's finish.
- a's record commit: 13 s.
- a's push: 0.8 s.

**Every merge attempt, read from the logs (amendment 3).** Each run on each base went the same way:
- b merged on attempt 1.
- a's attempt 1 found b's merge on main (`main_kept_moving`, with b's RESULT and `out/b/x.txt` arriving), which is
  correct.
- a merged on attempt 2.

That is 32 `main_kept_moving` and **0 `ff_refused`** across 96 rounds. SEL-078's race does not occur in this
test. The lock adds no measurable wait here either: no other process appends while a round holds it. The
`journal commit .. ff` step reads the same on both bases (median 15.6 s before the lock, 18.6 s after, at a higher
load).

**So it fails on the first base and not on the second, and the cause is not SEL-078's.** Amendment 2's rule would
read "fails on the first and not the second" as SEL-078's cause. The measurements say otherwise:
- On main, the same test settled at 74 s median and 83 s max over 24 runs, within 8 s of the ceiling. It was no
  faster than on the base before the lock (62.5 s median for the passing runs there).
- No attempt on either base was `ff_refused`.
- All four red runs on the first base came in one batch, when the host's own load pushed load1 to 104. I did not
  get main to fail. The 12-burner recipe reached only load 66, because the host's other work had dropped by then.
  So main's 0 of 24 is a margin of 7 to 16 s, not a fix. SEL-076's gate ran with five dispatchers on the machine,
  and at that load the margin is gone.

**Which of the three it is.** It is not a defect in the test's wait. The wait reads the right condition ("every
supervisor has finished"), and it reads it correctly. It is not a state a real dispatcher can be left in: every
supervisor finished, merged and released. It is **what the dispatcher does after a merge, under both leases, taking
longer than the test allows**. Almost all of that time is in hooked commits:

| Commit of one line to the store (`docs/evidence/sel079/commit_cost.py`) | load1 | median of 3 |
|---|---|---|
| main `a80031e`, through seldon's three hooks | 77 | 9.5 s |
| main `a80031e`, through the hooks | 170 | 12.8 s |
| the same commit with `core.hooksPath=/dev/null` | 77 to 184 | 0.1 s |
| this branch (`6f77e7f`), through the hooks | 185 | **1.4 s** |

`import seldon.cli` took 6.5 s at load 35, against 0.4 to 1.0 s for `seldon.commands.hooks`.

**Why a finished, merged task holds its lease through hooked commits and a push (ADDENDUM 01, section 1).** By design,
`_finish_merged` ("Under the pass lease, after the fast-forward: complete, record, push, remove") records its own
finish and pushes before it lets go. The worktree lease is released when the supervisor exits, so main is clean and
pushed when both leases come free, and the test asserts exactly that. **What bounds that tail:** nothing. The hooked
commits and `git push` (`core/dispatch.py:1816`) run with no timeout. **What should bound it:**
- The commits should cost only their own work. The hooks paid for imports they never used, so a commit cost what
  ~3 CLI starts cost, and that grows with load. That is fixed here (B1).
- The push should have a timeout, and a timed-out push should be a `push_failed` that the next pass retries
  (decision 2 already retries a failed push). That is not fixed here: it is not this failure's cause (push 0.5 to
  1.7 s in every run), and it is listed in Open.

### A3. Every timed wait in `tests/test_dispatch_parallel.py`, against these causes

The file's timed waits:
- `_wait` polls every 0.25 s up to `timeout`, 90 s by default.
- `_wait_settled` is `_wait` on `_settled` with 90 s.
- `RENDEZVOUS_CEILING_S` (60 s) is waited inside the stub session.
- `SESSION_GONE_CEILING_S` (20 s) is waited after a SIGKILL.

The cause found here is the hooked commits a finish makes under the pass lease. SEL-078's cause is an append inside
the round's window, now closed. So a wait is exposed when one or more finishes run inside it, and the risk grows with
the number of hooked commits made one after another inside one wait.

**Can fail the same way (every `_wait_settled` caller):**

| Test | What runs inside the wait | Hooked commits in series | Per-test call time, main / this branch (median, max) |
|---|---|---|---|
| `test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge` | two merges; a waits for b's whole finish | 4 | 138.1, 147.0 / 72.3, 84.1 s |
| `test_union_merge_of_two_event_appends_is_valid` | the same, plus SEL-078's race (closed by R43) | 4 or more | 136.2, 144.0 / 66.8, 69.0 s |
| `test_a_conflicting_rebase_ends_merge_blocked_with_an_issue` | a merges; b's rebase conflicts, and its blocked finish records an Issue | 4 | 146.8, 147.2 / 57.3, 67.3 s |
| `test_main_moving_under_the_write_set_reruns_the_gate[green]`, `[red]` | a merges; b rebases, re-gates, then merges or is blocked | 4, plus a gate | 165.4, 180.3 / 52.4, 81.6 s and 148.4, 158.3 / 36.6, 78.8 s |
| `test_overlapping_tasks_serialize[overlapping_paths]`, `[two_neo4j_tasks]` | two waits, each over one task's session (a sleeps 2 s) and merge | 2 per wait | 158.7, 166.7 / 92.1, 97.7 s and 162.6, 174.4 / 79.3, 105.5 s |
| `test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones` | two waits (r, then b), each over one merge; x runs in the pass itself | 2 per wait | 250.5, 252.6 / 159.0, 194.9 s |
| `test_a_busy_shared_ledger_does_not_cost_a_merge_attempt` | one merge, which also commits the shared ledger (`_commit_shared`) | 3 | 93.8, 104.7 / 25.3, 55.2 s |
| `test_status_shows_a_running_worktree_and_why_the_next_task_waits` | a's 12 s session and its merge | 2 | 113.7, 114.3 / 40.9, 67.2 s |
| `test_a_duplicate_event_id_in_a_union_file_is_merge_blocked` | one blocked finish | 2 | 72.5, 82.4 / 33.4, 34.5 s |

A call time is the whole test, setup and passes included, so it is longer than its waits. The tests with two waits
spread their time over both.

Where these come from:
- **main:** `A3_main_a80031e_whole_file_8_runs_under_load.txt`, 8 runs at load1 54 to 91, **0 red**.
- **this branch:** `B2_fixed_0c7b0a9_whole_file_20_runs_under_load.txt`, 20 runs at load1 38 to 131, **0 red**.

Every test with a merge inside its wait ran in about half the time on this branch, at the same load or higher. The
two killed-supervisor tests and the declaration test have no commit inside a timed wait. They are also faster, by
the passes' own commits, which are synchronous and not timed.

**Partly exposed:** the stub's 60 s rendezvous (in `test_two_disjoint…` and `test_an_exclusive…`). Between a's start
and b's start comes b's launch: one hooked commit (`_record_and_push` before the launch) and the supervisor's start.
No rendezvous was missed in any run on either tree.

**Not exposed (no commit inside the wait):**
- In `test_a_killed_supervisor_is_marked…`, the 20 s waits for "session start" and for the pidfile come after
  `_once`. `_once` returns only once the supervisor has recorded the CLI's `init` (`INIT_WAIT_S`, 120 s), so these
  waits cover only the stub's next lines.
- In the same test, `SESSION_GONE_CEILING_S` is kernel teardown after a SIGKILL.
- In `test_a_supervisor_killed_alone…`, the 90 s wait for the session start and the 20 s wait for the orphan to exit
  after the pass's terminate have no commit inside them either.

### A4. The finding

See the first lines: one cause, the post-merge hooked commits under both leases. A real dispatcher pays it on
every merge, and it becomes a block only with an unbounded push.

### A5. Tracked against untracked (ADDENDUM 01, section 3)

The table and its sentence are in the first lines. The untracked runs set the scaffold's `track_store=False` through
an environment switch in the instrumented copy (`mkcopy.py`). Each session then appends its note to the primary's
store, as a FRICTION-001 session writes to the primary, and the union test reads that file instead of main's commit.
So the untracked union test checks that both notes landed and both tasks merged. It cannot check a union merge,
because nothing is merged by union.

### ADDENDUM 01 section 2: SEL-078's lock, item by item

Read in the code at `a80031e`. Nothing was changed for any of these here.

1. **"All 24 `append_event(s)` call sites and `kept_events.append_raw` take it": confirmed, though the count is
   not.**
   - Every append to the store goes through one function: `append_event` → `append_events` → `append_text`
     (`events.py:56-83`), and `kept_events.append_raw` calls `append_text` (`kept_events.py:131-132`).
   - No other code opens the store for append. A grep of every append-mode `open` in `seldon/` finds the query log,
     the recall audit, the discarded-events evidence, and logs, but not the store.
   - My grep counts 22 one-line call sites outside `events.py`, not 24. Because there is one way in, the count does
     not change the claim.
2. **"The prior-art query log and the verdict ledger do not": confirmed for the query log.** It is a plain `open("a")`
   with no lock (`prior_art.py:1534`). The verdict ledger is written by squiddy and was **not checked**.
3. **"A blocking `flock` with no timeout, held across up to two hooked commits, a rebase, a dedupe commit and the
   register check": confirmed.**
   - `_open_locked` takes `LOCK_EX` without `LOCK_NB`.
   - The `with lease_cm(), EV.store_lock(...)` block (`dispatch_worktree.py:1624-1668`) spans `_record_journals`,
     `_commit_shared`, the rebase, `dedupe` and `_register_findings`, up to the fast-forward.
   - The deadlock is **confirmed as a hazard, and seldon's own hooks cannot reach it.** The lock is re-entrant only
     in its own process (`_HELD` is per-process). So a child that appends while its parent holds the lock waits on
     the parent, and the parent waits on the child. Seldon's three hooks never append to the store: there is no
     append in `core/hooks.py` or `commands/hooks.py`. A project's own hook that appends would deadlock. SEL-078's
     planted `post-commit` hook is that shape, which is why its test gives up after 10 s.
   - **This task's fix shortens the hold.** The two hooked commits inside the window are most of it: the journal
     commit to fast-forward step was 15.6 to 18.6 s median on main. Every append from any other process waits that
     long, so cheaper hooks shorten every such wait.
4. **"Windows it leaves open": partly confirmed.**
   - The other journals: confirmed for the query log (item 2).
   - `cc.py:747`, `governing_commit.py:394` and `desktop_commit.py:652` all commit through `D.commit_paths`, and none
     takes `store_lock`. Whether each takes the pass lease was **not checked**.
   - The pass's reconcile-then-read for c7 (`dispatch.py:1671-1676`) was **not checked**.
5. **"`append_events` hard-codes the file name while the round locks the configured path": confirmed.**
   `_events_path` is `project / EVENTS_FILENAME` (`events.py:52-53`), while the round locks
   `project_dir / S._store_rel(config)` (`dispatch_worktree.py:1624`). In a project whose `event_store.path` is not
   `seldon_events.jsonl`, the round would lock a file nothing appends to. Whether any project sets another path was
   **not checked**.
6. **"AD-034 ADDENDUM 19 section 2 cites its external prior art from memory": confirmed.** Line 38 of that addendum
   says so: "The external items are cited from memory and were not fetched." It is not fixed here. This task has the
   same limit (Network: none), and B1 says which of its citations is held and which is not.

### ADDENDUM 01 section 4: other ways a finished merge is blocked under load

Which of these this task saw happen:
- **Any single red in the full suite blocks:** not seen in any measured run. The suite on this branch is reported
  under Suite.
- **`merge_lock_timeout_s` expiry → `released_unfinished`:** not seen. The longest wait for the pass lease was
  45.6 s, against the test's 60 s.
- **`git push` and the notifier run under both leases:** seen in every run. Push took 0.5 to 1.7 s against the
  local bare remote. In production it has no timeout (Open, item 1).
- **Three attempts with no wait between them, and only the last reason kept:** seen.
  - Task a's attempt 2 started 3 to 6 s after attempt 1 ended `main_kept_moving`.
  - a's merged finish keeps `attempts: 2` but not why attempt 1 failed. Only the instrumented echo said why.
  - This is SEL-078's Open item 2. Here it was harmless, because attempt 1's failure was the correct reaction to
    b's merge.

## Part B: the fix and its proof

### B1. The fix

**The cause is in the dispatcher's path, so the fix is in product code, with a test that fails first.**
- `seldon/cli.py` (commit `6f77e7f`). The `seldon` group is a `LazyGroup`: `SUBCOMMANDS` maps each of the 34 names
  to the `module:attribute` that defines it. `get_command` imports a module the first time its name is used, and
  `list_commands` lists every name.
  - Prior art: Click's own group API. Held copy: the installed Click 8.1.7, `click/core.py`, where
    `MultiCommand.get_command` and `list_commands` are the methods a group resolves subcommands through. Click's
    documentation names the pattern "Lazily Loading Subcommands". This task's Network line is `none`, so that page
    is cited from memory and was not fetched.
  - Its known trade-off: an import error in one command module now shows when that command is used, not at every
    start. `tests/test_sel079_lazy_cli.py` resolves every name, and the full suite runs every command.
- Nothing that used the commands changes, except three readers of `main.commands`. That dict now holds only the
  commands loaded so far, so these now use Click's `list_commands` and `get_command`:
  - `seldon/commands/go.py` (`registered_commands`, which builds `seldon go`'s list);
  - `tests/test_main_module.py`;
  - `tests/test_prune002_go_generated.py`.
  `seldon --help`, `seldon go`'s list and every command's name are unchanged, and those tests pass.
- **The test that fails first:** `tests/test_sel079_lazy_cli.py`.
  - It runs `seldon` as `python -m seldon` does, in a fresh interpreter, and reads `sys.modules` at exit.
  - `seldon hooks --help` and `seldon hooks pre-commit` (one staged store line in a scratch repository) must
    import no other command module and no `neo4j`.
  - On main `a80031e` both fail (`docs/evidence/sel079/red_lazy_cli_on_main_a80031e.txt`), and on this branch they
    pass. Its third test, that every name still resolves, passes on both.
- **The cost, measured** (`commit_cost.py`, one store line, through the hooks): 1.4 s on this branch at load 185,
  against 12.8 s on main at load 170, and 0.1 s with no hooks.
- **No decision record.** The change alters when a command module is imported, and no ruling governs that.

**The tests' wait (commits `6f77e7f`, `0c7b0a9`).** The ceiling is unchanged at 90 s. What changed is what a failure
says.
- `_wait_settled` now fails at once on a holder that died holding its lease, and says so. At the ceiling, it prints
  each lease's holder, whether it is alive, and when it was taken and released. Before this, slow and dead read
  alike, because the body keeps its holder after a SIGKILL.
- **The first version of that check was wrong.** It read the lease body and then probed the flock, so a supervisor
  that released between the two read as dead.
  - The proof runs caught it: the first batch went red with `holder dead for ['b']` while b's lease was already
    released.
  - That batch and the suite's two red tests in this file ran on the wrong version, and none of them are counted.
  - `_dead_holders` (`0c7b0a9`) now re-reads the body after the probe. A release writes `holder: null` before it
    drops the flock, so only a holder that died holding the lease still names itself on the second read.
  - `test_the_wait_reads_a_holder_that_died_holding_its_lease_as_dead_and_a_release_as_not` plants both cases.
- No skip, xfail, rerun plugin or widened timeout was added. No test's assertions changed.

### B2. The proof

**The whole file, 20 times under load:**

| Tree | Condition | Runs | Red runs | Evidence (`docs/evidence/sel079/`) |
|---|---|---|---|---|
| this branch at `0c7b0a9` (a plain copy) | 4 at a time beside 6 burners, `-p no:randomly`; the first 8 runs also beside this branch's full suite at `-n 6`; load1 37.9 to 130.6 | 20 | **0** | `B2_fixed_0c7b0a9_whole_file_20_runs_under_load.txt` |

**The failing test, on the fixed tree against main, in the same window:**

| Tree | Recipe | load1 | Runs | Failed | `a`'s tail, median | b's journal commit to fast-forward | Record commit |
|---|---|---|---|---|---|---|---|
| main `a80031e` | 6 burners | 76 to 180 | 16 | 0 | 36.3 s | 18.6 s | 13.7 s (a), 10.5 s (b) |
| this branch | 6 burners | 27 to 37 | 16 | 0 | 9.8 s | 3.5 s | 1.7 s (a), 1.7 s (b) |
| main `a80031e` | 12 burners | 40 to 66 | 8 | 0 | 35.6 s | 18.6 s | 14.0 s (a), 11.3 s (b) |
| this branch | 12 burners, run straight after | 56 to 60 | 8 | 0 | 10.0 s | 4.3 s | 1.7 s (a), 1.7 s (b) |

At comparable load (the 12-burner pair), the merged task's tail is 3.6 times shorter, and each hooked commit is
about 8 times shorter. The tail no longer grows with the cost of starting the CLI, only with the commit's own work.

**Part B's check**, `python -m dotenv run -- python -m pytest tests/test_dispatch_parallel.py -q -p no:cacheprovider`,
was run as written in this worktree, with the worktree first on `PYTHONPATH` as the stations run it, beside main's
whole-file runs at load ~85: **15 passed in 665 s, `EXIT=0`**.

### B3. Redrives, and AD-034-R42

- **SEL-076 (`68107b7d`) can be redriven once this lands.**
  - Its block was this test's timeout.
  - SEL-078's lock does not touch that, because no round of this test is `ff_refused`. So **this task's fix is the
    one its redrive needs.**
  - Its next gate also runs `test_union_merge…`, whose race SEL-078's lock closed and which is already on main. With
    this merged, both are on main.
  - SEL-076's ADDENDUM 01 waits on this task, and that wait ends here.
- **SEL-076's own state now.** The coordinator redrove it to `accepted` at 2026-11-30T19:35Z (`dispatch_redrive`
  in the primary's store). It has not been launched since.
- **SEL-074 (`247c3b91`) no longer needs a redrive. It is done.**
  - Both its reds were `test_union_merge…` (its gate log: 08:34Z and 13:48Z on 2026-11-30, `1 failed, 4184 passed`
    each). That is SEL-078's race.
  - It was redriven at 19:47Z, after SEL-078 merged. Its third gate (23:14Z) passed with `4212 passed`, and it
    merged and completed at 2026-12-01T00:13Z.
  - So SEL-078's fix was the one it needed. This one removes the same test's remaining exposure, four hooked
    commits in series (72.5 s median at `518e4aa`), for later merges.
- **AD-034-R42 is still needed.**
  - It answers a re-gate red that is main's own, whatever its cause. This task shortens one cause, and the gate
    still has others.
  - This branch's own full suite found one: `test_dispatch_first_article.py::test_plant_a_first_article_fail_stops_the_loop`,
    a three-poll station wait, went red at load ~110 and green alone (Suite).
  - A task blocked by a red like that one is R42's case. It stays ruled and not built.

## Acceptance checks

- Part A: `sh -c "grep -q 'test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge' cc_tasks/*second_parallel_dispatch_test_fails_the_merge_gate_under_load*_RESULT.md"`
  passes (this file). `seldon dispatch part-complete --part A` recorded it.
- Part B: see B2.

## Suite

The project's gate command (`pytest tests/ -q -p no:cacheprovider -n 6`, under dotenv) ran on this branch with this
worktree first on `PYTHONPATH`. It started at `6f77e7f`.

Result: **4,218 passed, 8 skipped, 4 failed in 3,932 s** (`EXIT=1`). It ran beside the B2 proof runs and their
burners, at load1 70 to 130. Each failure was read:
1. `test_dispatch_parallel.py::test_main_moving_under_the_write_set_reruns_the_gate[red]` and
2. `test_dispatch_parallel.py::test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones`.
   - Both are the first, wrong dead-holder check (`holder dead for ['b']` with b's lease already released). The xdist
     workers had collected the file before `0c7b0a9` fixed it.
3. `test_dispatch_stuck_and_journal.py::test_a_project_with_no_dispatch_block_is_left_alone`.
   - The output carried `code: 6f77e7f + uncommitted changes under seldon/`, and the test asserts no "committed" in
     it.
   - I caused it: I edited `seldon/cli.py`'s docstring while the suite ran.
4. `test_dispatch_first_article.py::test_plant_a_first_article_fail_stops_the_loop`.
   - It got `first_article_unanswered` instead of `first_article_fail`. The inspector did not answer within three
     polls of 0.5 s at load ~110.
   - It is a timed wait of this task's class, in another file, and this branch does not touch it (Open, item 2).

All four were then run again on the committed tree (`0c7b0a9`), with B2's runs going beside them: **5 passed**,
counting both `test_main_moving…` cases. The suite was not run a second time from start to end. Since `6f77e7f`, the
only changes are `test_dispatch_parallel.py`, which B2 ran 20 times, and docstrings. The dispatcher's gate runs the
full suite before it merges.

## Spend

- Part A's boundary: 262,503 tokens and 4,428 s of wall time, against a planned 400k (0.5 of the 0.8M estimate).
- Part B's boundary: 323,794 tokens cumulative and 13,518 s of wall time, against the 0.8M estimate. The final
  figure is the dispatcher's.
- No model calls were made outside this session. Most of the wall time went to the loaded runs:
  - 16 × 3 runs of the failing test on three bases;
  - 32 runs of the union-merge test;
  - 20 runs of the whole file on the branch and 8 on main;
  - 16 + 16 runs of the failing test on the branch;
  - the 65-minute suite.

## Open, for the operator or a later task

1. **`git push` has no timeout, and it runs under both leases** (`core/dispatch.py:1816`, `push_if_ahead`).
   - A push that hangs (a stalled connection to a real remote) holds the pass lease indefinitely.
   - Every supervisor waiting for it then reaches `merge_lock_timeout_s` (600 s) and is blocked `released_unfinished`.
   - This is the one unbounded step left in a merged task's tail. The fix would be a configured timeout, with a
     timed-out push treated as `push_failed`, which the next pass retries as decision 2 already does.
   - It is not done here: it was not this failure's cause (every push measured 0.5 to 1.7 s), and the task bounds
     its fix to the cause found.
2. **`tests/test_dispatch_first_article.py::test_plant_a_first_article_fail_stops_the_loop` fails under load.**
   - The inspector has three polls of 0.5 s to answer. It went red once in this branch's suite at load ~110 and
     passed alone.
   - It is the same class of defect as this task's, in a file this task was not asked to read. Whether it is red on
     main under load was not measured.
3. **SEL-078's two open items stand.**
   - The other journals commit without the lock (ADDENDUM 01 section 2, item 2).
   - A block record keeps only the last attempt's reason (section 4).
4. **Not measured:** the lazy CLI also shortens every other `python -m seldon <command>` start, such as a
   supervisor's, a station's or `part-complete`. Only the hook was measured.
5. **The first commit's message says "35 command modules".** The count is 33 modules for 34 subcommands. The
   docstrings in `seldon/cli.py` and `tests/test_sel079_lazy_cli.py` were corrected in the last commit.
