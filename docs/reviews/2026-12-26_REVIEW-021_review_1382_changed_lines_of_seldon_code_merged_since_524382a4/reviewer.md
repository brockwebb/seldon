# Independent review: `refactored-kindling-koala` against `change.diff`

**Orientation**
- I read `CLAUDE.md`, `README.md`, `~/GitHub/CLAUDE.md`, all of the diff, and AD-034 ADDENDA 53 and 55. I also read AD-038 ADDENDA 33 and 34, and the opening of AD-020.
- By instruction I ran no tests or lint and started no subagents, so there is no suite outcome to record.
- "Probed" means I called the snapshot's functions from a script outside the repository, using temporary git repositories that I have since deleted.
- The worktree is newer than the diff in places. For example, the diff's `seldon.yaml` comment on code tasks "until SEL-310" is already replaced. Lines are cited as they stand now.

## What the removed or changed guards protected

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| Unconditional `_emit` before each deny in the tool gate | A halt is recorded | `_record_halt`, `_session_gate` and the caller's deny (`dispatch_stations.py:883`). Stronger: a failure now refuses the call. |
| `take_in`'s catch-all, which deleted the pending file | One bad file cannot block main's run forever | Unreadable JSON is still removed. Other failures are kept and counted (`_not_taken_in`). Incomplete: L2-1. |
| Inline ledger cleanup | A clean primary checkout | `put_back()` at `dispatch_gate.py:421`, also on an exception. Its own failure is ignored: L2-1. |
| `_program`'s wrapper loop | The real program is found behind `env`, `sudo` and similar | `_unwrapped`, wider than before. Gaps: L3-2. |
| Duplicate `try/except` in the guard and network controls | A harness error reads as "untried" | `_delivered` (`controls.py:1840`). Equivalent. |
| `reasons.append` for `--full` and the `Gate` header | A request for the whole suite is honoured | `_requests`, now also used by `unplanned`. Stronger. |
| Inline closure code for a red main | Main's failed files run before a merge | `_close`, also used by `unplanned`. Stronger. |
| Refused reach rows ranked as "new" in the budget | Files with no reach data run early | Deliberately demoted (`gate_budget.py:419`). Files left out are still named in `owed`. |
| `_parse_ts` raising on a missing time | Bad closing times are noticed | Missing times are counted and printed (`moving.py:132`). Malformed ones still raise. |
| `except ValueError` in `retire_absent_children` | A refused retirement does not stop the sync | `governed.py:1002`, wider and labelled. |
| Regex text for a `[...]` class | `/` never matches a class; unclosed brackets are refused | `_BYTES` and `at()` in `wildmatch.py`. Still held. |
| `max_parallel: 1` | One task at a time | `max_parallel: 2` under a named opt-in record, plus `one_at_a_time: [seldon/]` in the snapshot. |

## Lens 1: Scope and invariants

| Invariant | Enforced by |
|---|---|
| A stop is delivered even if it cannot be recorded | `dispatch_stations.py:883` and `_record_halt` |
| Only a pass writes main's run results to the primary | `run_scheduled`'s `pending` argument and `take_in` |
| Main's pass record survives a failed commit | Partly enforced: L2-1 |
| A task whose file main holds is left alone when its parent is withdrawn | Partly enforced: L2-2 |
| A session signals only its own processes | Partly enforced: L3-1, L3-2 |

**ID: L1-1**
- Severity: note
- Location: `README.md`, "What Seldon Guarantees" and "Current State"
- Evidence:
  ```
  | **Reproducibility** | Same input slice produces same output. Deterministic. Re-runnable. Verifiable. |
  Not built: ... (agents still receive hand-written task files, not graph slices)
  ```
- Why it matters: The guarantee is stated for "any project it manages" and rests on slices the same page says are not built. Agents are also language models, whose output is not deterministic. I found nothing that enforces it.
- Fix: Limit the guarantee to what holds, which is rebuilding the graph from the event log. Mark the slice-based claim as a goal.

## Lens 2: Correctness

**ID: L2-1**
- Severity: major
- Location: `seldon/commands/dispatch_gate.py:414`, `seldon/commands/dispatch_gate.py:421`, `seldon/commands/dispatch_main_run.py:169`
- Evidence: probed with `index_lock_wait_s: 0` and a held `.git/index.lock`, then with the lock removed:
  ```
  try 1: {'reason': "commit: git_add_failed: ... index.lock: File exists ..."}
  after: 'M ledger.jsonl'  contents 'old\nNEW\n'
  try 2: {'reason': "ledger_moved: ... the line was not committed"}
  ```
  A ledger holding someone's uncommitted line returns `ledger_moved` on the first try.
- Why it matters:
  - `put_back()` runs `git checkout`, which needs the same lock, and ignores its failure. The next pass sees a dirty ledger, and `ledger_moved` does not start with `commit:`. `_commit_pending` therefore treats it as final and drops the pending line.
  - That is the loss REVIEW-020 F-02 set out to end. `take_in` also runs before the pass's reconcile (`dispatch.py:2685`).
  - In the held-lock case the line survives only as uncommitted dirt. In the already-dirty case it is gone.
- Fix:
  - Split the refusal in two. Working file differs from HEAD becomes `ledger_dirty`, which is retryable and raises `NotCommitted`. HEAD no longer extends `main_sha` stays `ledger_moved`, which is final.
  - Run the restore through `git_index_waiting`, check its exit code, and restore the original bytes directly if git still refuses.
  - `commit_table` ignores the same failure when it restores the table. Fix it the same way.

**ID: L2-2**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:4199`, `seldon/core/kept_events.py:421`
- Evidence: probed with main holding the task file byte for byte and only its addendum missing:
  ```
  [{'task_id': 'T1', 'source_file': 'cc_tasks/c.md', 'own': True,
    'paths': ['cc_tasks/c_ADDENDUM_01.md'], 'differ': [], 'why': None}]
  ```
  The withdrawal test reads only:
  ```python
  if parent_state in KE.DISCARD_STATES and row["own"] and row["why"] != KE.OTHER_BYTES:
  ```
- Why it matters: The row reaches that branch, so an open task that main already owns would be withdrawn. The recorded reason would say its file "is not on main", which is false. ADDENDUM 34 section 4 says such a task "is left alone: somebody took it up". A differing addendum has the same effect. I probed the row and read the branch; I did not run the withdrawal itself.
- Fix: Add an explicit `on_main` field to each row and withdraw only when it is false. When the parent is unwanted and main holds the file, skip the row.

**ID: L2-3**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:4248`, `seldon/commands/dispatch_worktree.py:4273`
- Evidence:
  ```python
  path.write_bytes(WT.show(project_dir, branch, rel))
  created.append(path)
  done = commit_paths_on_main(project_dir, paths, message)
  if not done["committed"]:
      for path in created: path.unlink()
  ```
- Why it matters: Cleanup runs only on a returned refusal. An exception after the write leaves an untracked task file, which the docstring calls "dirt that stops the whole queue". An exception on a later row also replaces the whole record with an error, so files already landed or tasks already withdrawn go unrecorded. This diff fixed the same pattern in `commit_ledger_lines`.
- Fix: Clean up on exceptions in `_bring_to_main`. Catch failures per row, add them to `not_landed`, and always emit the one record.

**ID: L2-4**
- Severity: minor
- Location: `seldon/core/gate_plan.py:138`, `seldon/core/gate_plan.py:1756`
- Evidence:
  ```
  python -m pytest tests -q -m 'not live' => ("python -m pytest {tests} -q -m 'not live'", 'tests', None)
  ```
  ```python
  if kind == "markers" and code == 5:
      code = 0
  ```
- Why it matters: `--deselect` is excluded because a file whose every test is deselected "collects nothing, which is exit 5". `-m` and `-k` do the same but are still derived. If the planner picks only such files, pytest exits 5 and the gate is red with nothing failing.
- Fix: Treat `-m` and `-k` as whole-suite options, matched as parsed pytest words so that `python -m pytest` is not caught.

**ID: L2-5**
- Severity: note
- Location: `seldon/core/gate_plan.py:1214`, `seldon/core/gate_plan.py:1518`
- Evidence: `unplanned` starts with `"owed": [cause]`, then returns `_whole(out)`, which sets `"owed": []` and the reason to the request alone.
- Why it matters: When the whole suite was requested and planning also failed, the record no longer says that planning failed.
- Fix: Keep the cause in its own field, such as `plan_failed`, for a full plan.

## Lens 3: Security and egress

**ID: L3-1**
- Severity: major
- Location: `seldon/core/controls.py:1263`, `seldon/core/controls.py:1130`
- Evidence: probed; all are admitted:
  ```
  unset TMPDIR; pkill -f "$TMPDIR/"
  unset TMPDIR && pkill -f "${TMPDIR}/bin/python"
  read TMPDIR < f; pkill -f "$TMPDIR"
  printf -v TMPDIR ''; pkill -f "$TMPDIR"
  ```
- Why it matters: The guard substitutes the launch's folder for `$TMPDIR` unless `reset` names it. `reset` is filled only by assignments and `export`-style builtins. After `unset`, the first pattern is `/`, which matches nearly every process this user runs, Neo4j included. ADDENDUM 33 does not list this as a limit. The spelling is unusual, but the damage is what the guard exists to stop.
- Fix: Add the operands of `unset` and of the builtins already named in `_ASSIGNING_BUILTINS` (`controls.py:379`) to `reset`. Plant one `unset` case in `_SIGNAL_PLANTS`.

**ID: L3-2**
- Severity: minor
- Location: `seldon/core/controls.py:212`, `seldon/core/controls.py:945`, `seldon/core/controls.py:960`, `seldon/core/controls.py:1284`
- Evidence: probed; all are admitted:
  ```
  kill ${(f)"$(pgrep neo4j)"}          noglob pkill neo4j
  bash <<< "pkill neo4j"               echo "pkill neo4j" | bash
  function f { pkill neo4j; }          repeat 2 pkill neo4j
  find . -exec pkill neo4j \;          env -S "pkill neo4j"
  sudo --user root pkill neo4j         timeout --signal KILL 5 pkill neo4j
  ```
- Why it matters: The command text is visible on the line in each case, so these are not the "script file or interpreter's string" limits that ADDENDUM 33 states. The first is ordinary zsh, which is this machine's shell.
- Fix:
  - Resolve substitutions inside zsh parameter flags.
  - Read a shell's here-string as its script.
  - Add `noglob`, `repeat`, `function` and the long wrapper options.
  - State whatever is left as known gaps, or plant it as one.

The diff adds no network call and no dependency. I did not review existing egress, dependencies or deployment beyond that.

## Lens 4: Tests

**ID: L4-1**
- Severity: major
- Location: `tests/test_review020_a_stop_stands_and_mains_record_is_not_lost.py` (`test_a_ledger_line_a_pass_could_not_commit_is_committed_by_the_next`)
- Evidence:
  ```python
  ("commit_paths", lambda: {"committed": False, "reason": "git_commit_failed", "stderr": "index.lock"})
  ```
- Why it matters: The test names `index.lock` but replaces `commit_paths` with a stub, so no lock exists and the restoring checkout always succeeds. It appears to prove the held-index case, which fails in practice (L2-1).
- Fix: Create a real `.git/index.lock`, run `take_in`, remove the lock, run it again, and assert the line is committed. Add a case for a ledger with an uncommitted line.

**ID: L4-2**
- Severity: minor
- Location: `tests/test_a_kept_sessions_registered_task_reaches_main_with_its_file.py` (`test_an_unwanted_parents_task_whose_file_main_already_holds_is_left_open`)
- Evidence: The fixture is built without `addendum=True`, so the function returns no row and the withdrawal test is never reached.
- Why it matters: It passes without exercising the rule it is named for (L2-2).
- Fix: Repeat it with a missing addendum and with a differing one.

**ID: L4-3**
- Severity: minor
- Location: `tests/test_a_session_stops_only_what_it_started.py` (`REFUSED`)
- Evidence: `"scratch_reassigned": 'TMPDIR=/; pkill -f "$TMPDIR"'` is the only case that changes the variable.
- Why it matters: The other ways to change it are untested and admitted (L3-1).
- Fix: Add `unset`, `read` and `printf -v` cases, and the spellings in L3-2.

## Lens 5: Provenance and evidence

**ID: L5-1**
- Severity: minor
- Location: `seldon/commands/dispatch_main_run.py:169`
- Evidence: On a final refusal the `gate_ledger_recorded` event holds `gate_run`, `commit`, `ledger`, `committed` and `reason`, but not the refused lines. The pending copy is then dropped.
- Why it matters: The event says a pass record was not committed, yet the record cannot be recovered from it. A consumer that reads the ledger finds no pass for that commit.
- Fix: Include the refused lines in the event, or keep them in a named file the event points to.

L2-2 (a false withdrawal reason) and L2-3 (landed files missing from the record) also break this chain.

## Lens 6: Adopter readiness

**ID: L6-1**
- Severity: minor
- Location: `README.md`, "Install"
- Evidence: The section goes from `pip install` to credentials to the full test suite, then says "`seldon go` lists every command". It shows no command that creates a project or an artifact. `seldon project new` appears only later, under "Consumers".
- Why it matters: A new user's first action is a large suite that needs Neo4j and, for some tests, sibling checkouts. They see no working result of the tool itself.
- Fix: Add a short first-use block before the suite: create a project, register one artifact, and show it with `seldon go`.

**ID: L6-2**
- Severity: note
- Location: `README.md`, "Install" and "Current State"
- Evidence: Install asks for "Python 3.10 or later and a running Neo4j 5". The dispatcher "runs under launchd", and the notifier uses `osascript`.
- Why it matters: The standing dispatcher is set up for macOS, and the install section does not say so.
- Fix: State that the dispatcher needs macOS.

## Lens 7: Brittleness

**ID: L7-1**
- Severity: major
- Location: `seldon/core/controls.py:1206`
- Evidence: About 400 lines of hand-written shell reading (`_plain_text`, `_closing`, `_signal_reach`) decide what a command will signal. L3-1 and L3-2 list 14 admitted spellings.
- Why it matters: The root cause is stated in ADDENDUM 33: every session, gate and service runs as one user. A text denylist over a full shell language cannot be completed, so each incident will add another spelling.
- Fix: Keep the guard as a helpful early refusal. Put the boundary in the operating system: run sessions as a separate user, or under a sandbox profile that denies signals outside the session's own processes. The known pattern is privilege separation. File it as its own task.

**ID: L7-2**
- Severity: minor
- Location: `seldon/commands/dispatch_gate.py:414`, `seldon/commands/dispatch_main_run.py:169`
- Evidence: Whether to retry is decided by `str(done["reason"]).startswith("commit:")`.
- Why it matters: Retryable and final failures are told apart by message text, so a new kind of failure is final by default. That default is what loses the record in L2-1.
- Fix: Return a typed result with an explicit `retryable` field, and retry when it is unknown.

## Lens 8: Configuration keys

I listed every key in `seldon.yaml` and the packaged YAML files, then searched for each name in `seldon/` and `scripts/`. This finds names that never appear in code. It does not prove that each key found is used at its own path.

**ID: L8-1**
- Severity: note
- Location: `seldon.yaml:493`
- Evidence: `max_age_s: 172800`. The loader validates and stores it, and the comment at `gate_reach.py:51` says nothing reads it any more.
- Why it matters: It looks like a limit and limits nothing. The file says so openly and gives a rollback reason, so it is declared debt with no end date.
- Fix: Name the release after which it can be deleted, and file the removal.

Every other `seldon.yaml` key name appears in code. In `seldon/domain/research.yaml`, 26 declared names do not, `BuildRun.goal_hash` and the relationship `disputes` among them. They are schema vocabulary, not settings, so I do not count them as removed checks.

## Synthesis

**Executive summary**
1. There are no blockers. There are five major findings, one of them a test gap behind another.
2. The tool gate is stronger: a stop now holds when it cannot be recorded.
3. Main's pass record can still be lost when git's index is held or the ledger is dirty (L2-1).
4. The test for that case stubs out the lock, so it does not show the failure (L4-1).
5. A task main already owns can be withdrawn with a false reason (L2-2).
6. The new signal guard admits `unset TMPDIR; pkill -f "$TMPDIR/"`, which can match almost everything (L3-1).
7. It also misses ordinary shell spellings, including one common in zsh (L3-2).
8. The planner's fallback now honours whole-suite requests and a red main, which it did not before.
9. The derived test command still accepts `-m` and `-k`, which can turn a gate red with no failing test (L2-4).
10. I found no regression in the path matcher, the `Moving` line or the governed sync by reading them; I did not probe those three.

**Fix first**
1. L2-1, with the real-lock test from L4-1.
2. L2-2, with both addendum cases from L4-2.
3. L3-1, with an `unset` plant in the `signals` control.

**What the suite should add**
- A real held `index.lock`, and an uncommitted ledger line, across two passes.
- A withdrawn parent whose child file is on main while its addendum is missing or different.
- An exception raised between writing a kept task's file and committing it, and one on a later row.
- `TMPDIR` changed by `unset`, `read` and `printf -v`, plus the spellings in L3-2.
- A gate command with `-m` where every chosen file is deselected.

**Verdict**

The repository largely does what its notes claim for this change. Most guards the diff removed were moved intact or strengthened, and the design notes state many of their limits. Three claims do not hold as written: main's pass record is not always kept, a task main already holds is not always left alone, and a session is not always limited to its own processes. The first two have small, local fixes. The third can be narrowed in the guard, but it will hold fully only with separation at the operating-system level. The README's broader guarantees, determinism above all, describe the goal more than the current system.
