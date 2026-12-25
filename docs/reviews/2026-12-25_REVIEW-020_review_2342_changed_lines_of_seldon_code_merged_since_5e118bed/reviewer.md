# Independent review: seldon, `change.diff` to snapshot `560a1eac`

**Method.**
- I read the whole diff, CLAUDE.md, README.md, `~/GitHub/CLAUDE.md`, AD-034 ADDENDA 52 to 54 and AD-037 ADDENDUM 19. I read only the opening of AD-020.
- `../seldon/docs/design` was outside my limits, so I used this directory's copies.
- I ran the eight lenses myself, in turn, with no subagents.
- Findings come from reading code. None was reproduced by running it.

**Suite:** not run, as instructed.

**Lint:**
- `python3 -m pyflakes seldon` gave 5 messages, all "imported but unused": `seldon/commands/cc.py:1085` and `seldon/commands/dispatch.py:4840, 4841, 4842, 4844`. All five lines carry `# noqa`, which the repository's own check excuses (`tests/test_sel081_store_lock_and_reconcile.py:320-343`).
- `ruff` is not installed, and the README does not call for it.

## What the removed or changed guards protected

| Guard removed or changed | What it protected | What guards it now |
|---|---|---|
| Main's run needed `claim is None and not lane_running` (serial) or `not running` (parallel) | No merge could race the closure a red run opens | **Nothing for a merge round already under way** (L1-1) |
| Main's run was held under the pass lease | One run at a time; no concurrent writes to the primary | `main_run.lock`, `machine_slot`, `_main_lock` (`dispatch_gate.py:433`). Primary writes moved to `take_in` (L2-1, L2-2) |
| Ledger had to equal main's at `main_sha` | No overwrite of a moved ledger | A prefix check plus a check against HEAD, in `commit_ledger_lines` |
| `coverage_map.max_age_s` in `gate_reach.load` | An old table was named in `owed` | **Nothing at planning time.** `dispatch status` shows the age (L7-1) |
| `table_age_due` | The table's age brought a run forward | Nothing, deliberately (Amendment 54.1). `full_overdue_s` and `owed_landings` still bring runs |
| `recorder_mismatch` in the planner, schedule and re-record | Rows from a changed recorder were not trusted | Only `row_format_mismatch` (`gate_reach.py:339`), which depends on a hand-kept constant (L5-2) |
| An exception from the inspector ended the session | No session ran without inspection | **Nothing bounds repeated failures** (L2-3) |
| Both launchers recorded `claim_failed` themselves | A failed claim left a record | `_unclaimed` in `dispatch.py` |
| `launched` was written before the claim | The pass outcome was recorded before a long session | Written after the claim and before the session, in `_launch_inplace` |
| `_block` and completion wrote unconditionally | Nothing; this was the defect | `compare=True` in `_block` and `_finish_merged` |
| `recurring_fix_first` absent meant off | An opt-in | On by default (`fix_first.DEFAULT`); `false` turns it off |
| Tool gate raised on an undecidable call | Nothing; this was the defect | `_deny_undecided`, for two of the gate's four decisions (L3-1) |

## Lens 1: Scope and invariants

**ID: L1-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:2678`
- **Evidence:**
```
# SEL-055 (AD-034-R39, R40): the closure a red scheduled run on main holds, read once for the round (only a pass
# writes scheduled runs, and no pass runs one while a session is in flight), and whether this is a lane branch.
...
red = GP.main_red(_read_events(project_dir)) if GP.declared(cfg.get(GP.CONFIG_KEY)) else None
```
  This is the only read of the closure in the round. The plan (2843, 2923) and `closure_admits(evidence, red)` (2905) reuse it. Under the lease, just before the fast-forward, only the task's own state is read again (2999).
- **Why it matters:** This change made the comment's premise false, because main's run now goes on beside sessions and merges. A round that reads "green", then gates for minutes while a red run is recorded, still merges. ADDENDUM 53 section 3 says "A red run closes merges from the moment it is recorded". Amendment 53.2 makes a rerun due afterwards but does not stop the merge.
- **Fix:** Read `GP.main_red` again inside the lease and store-lock block, before the fast-forward. If its event id differs from `red` and `closure_admits(evidence, new_red)` is false, release the locks and start the next attempt with the new closure. Correct the comment.

**ID: L1-2**
- **Severity:** minor
- **Location:** `README.md:61`
- **Evidence:**
```
| **Reproducibility** | Same input slice produces same output. Deterministic. Re-runnable. Verifiable. |
README.md:135  Not built: graph-generated task files (agents still receive hand-written task files, not graph slices)
```
- **Why it matters:** This is listed as a property Seldon "enforces". Agents are model sessions, and by line 135 they receive no graph slices. I found nothing in the code I read that enforces it.
- **Fix:** Limit the row to what the code does, such as rebuilding the graph from the log, pinned releases and receipts. Move the slice guarantee under "Not built".

## Lens 2: Correctness

**ID: L2-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch_main_run.py:159`
- **Evidence:**
```
def _died(project_dir, cfg, session_id, path, body):
    run = body.get("run") or {}
    stopped = _stop_leftovers(D.config_path(project_dir, cfg[GP.CONFIG_KEY]["scheduled_worktree"]))
```
  `_stop_leftovers` (172) sends SIGTERM to every process group of this user whose working directory is under the scratch checkout. It does not check the dead child's phase or who holds the checkout's lock.
- **Why it matters:** `seldon gate main` uses the same checkout. Suppose the child dies, the operator starts `seldon gate main`, and the next pass runs `_died`: it kills the operator's live gate. `GP.run` reads any non-zero exit as `fail`, so the kill is recorded as a red main, which closes merges and opens an Issue. A child that dies while only waiting for the slot has the same effect on a hand run. A shell left in that directory is killed too.
- **Fix:** In `_died`, take `_main_lock` without blocking before signalling. If it is held, a live run owns the checkout, so signal nothing. Better, record the gate's process group on `main_run.lock` when it starts and signal only that group.

**ID: L2-2**
- **Severity:** major
- **Location:** `seldon/commands/dispatch_main_run.py:129`
- **Evidence:**
```
    try:
        _commit_pending(project_dir, cfg, session_id, json.loads(pending.read_text(encoding="utf-8")))
    except Exception as exc:
        ...
        S._emit(project_dir, session_id, GATE.EVENT_SCHEDULED_ERROR, {"why": "take_in", "error": err})
    pending.unlink()
```
- **Why it matters:** One failed attempt discards the only copy of the ledger line or table. That covers a raised error, a refused commit hook, or an index lock held past its wait. Where `gate_record.at: scheduled` is declared, the line is the project's pass record for a whole suite run, and the run is not due again until the cadence.
  - In the other direction, a crash after the commit and before `unlink` appends the same line twice, because the prefix check still passes.
  - The docstring says "Never raises", but `_died` (119) and the `_emit` in the handler are outside the `try`.
- **Fix:** Unlink only on success or a permanent refusal (`ledger_moved`, `table_moved`, `table_gone`, unparseable file). Otherwise keep the file and count a standing streak. Skip lines already in the ledger. Bring `_died` inside the guarded block.

**ID: L2-3**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:4146`
- **Evidence:**
```
reap = (_in_the_wait("the inspection", inspector) or {}).get("reap")
...
    except Exception as exc:                      # said; the wait goes on
        click.echo(f"{what} failed (...); the session goes on", err=True)
        return None
```
- **Why it matters:** Surviving one failed record is right. But if the inspector fails on every tick, the holder never sees a reap, and the only sign is a line on stderr. `_end_unwaited`'s docstring names the danger: with no holder, "nothing inspects it, bounds it or records its end".
- **Fix:** Count consecutive inspection failures in `_run`. At a configured number, write one event and notify once. Reset the count on success.

## Lens 3: Security and egress

**ID: L3-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch_stations.py:868`
- **Evidence:**
```
events, state_lines = _tool_gate_read(project_dir)        # 868
if _terminal_gate(...): return                            # _emit at 764 comes before _deny at 769
own = CT.own_task_refusal(hook, ...)                      # 876
_emit(project_dir, S.EVENT_ANDON_HALTED, {...})           # 885
_deny(reason)                                             # 893
```
- **Why it matters:** SEL-291 established that the CLI admits a call when this hook exits with any code but 0 or 2. It wrapped only the call parser, the session guard and the network gate. A store that cannot be read, or an `_emit` that times out on its lock, still exits 1. That admits the call a hard stop, a withdrawn task or the own-spec rule was refusing. `_record_network_refused` in the same file already explains and avoids this for its own record.
- **Fix:** Print the denial whether or not the record is written: wrap both `_emit` calls as `_record_network_refused` does. Route exceptions from 868 to 893 through `_deny_undecided`.

**ID: L3-2**
- **Severity:** note
- **Location:** `seldon/core/asked_first.py:65`
- **Evidence:** `judge` matches the opening of the task file's own `Authored by` or `Author` line. Nothing in the module checks it against who filed the task.
- **Why it matters:** Any agent that writes "Desktop thread" there puts its task ahead of ordinary work. It affects order, not authority.
- **Fix:** Have registration record the filing actor, and require it to agree with the author line before the class applies.

Nothing in the diff adds an outside network call. The new subprocess calls (`launchctl`, `lsof`) use argument lists, not a shell.

## Lens 4: Tests

**ID: L4-1**
- **Severity:** major
- **Location:** `tests/conftest.py:127`
- **Evidence:**
```
def _mains_child_is_inline(monkeypatch):
    """... the child's work is done before the pass goes on."""
    monkeypatch.setattr(MAIN, "_spawn", inline)
```
- **Why it matters:** By default the suite runs main's child to completion inside the pass, the serial order this change removed. The two `real_child` tests cover a landing during a green run and a killed child. I found no test in the new file where a red is recorded during a merge round (L1-1).
- **Fix:** Add a test that appends a red scheduled `gate_run` from inside the round's gate command and asserts the round does not fast-forward on evidence the closure refuses.

**ID: L4-2**
- **Severity:** minor
- **Location:** `tests/test_mains_whole_run_does_not_hold_the_queue.py`
- **Evidence:** `test_a_killed_run_is_recorded_once_its_gate_is_stopped_and_it_runs_again` checks only that the dead child's own gate is stopped. The `take_in` tests cover a wrong branch, a moved table and a changed ledger, not a transient commit failure.
- **Why it matters:** The losses in L2-1 and L2-2 pass this file.
- **Fix:** Add three cases: a live `run_scheduled` during `_died`; a commit that fails once and then succeeds; `take_in` run twice on the same pending ledger line.

**ID: L4-3**
- **Severity:** minor
- **Location:** `seldon/core/gate_reach.py:1551`
- **Evidence:** `try_changed` records only the test files the branch adds or changes.
- **Why it matters:** The new pre-merge check cannot see an existing, unchanged test file that the changed recorder would now refuse.
- **Fix:** Also record a fixed, declared set of test files that exercise each recorder feature, such as child processes, isolated children and copied packages.

## Lens 5: Provenance and evidence

**ID: L5-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch_main_run.py:266`
- **Evidence:**
```
            finally:
                if pending:
                    _leave(pending_path(project_dir, cfg), pending)
```
  The ledger line enters `pending` at `dispatch_gate.py:382`. The `gate_run` is then recorded saying "pending: the project's next pass commits the line" (95, 384). The recording starts afterwards (590).
- **Why it matters:** The line exists only in memory while the table is recorded, which can be long: a comment in `run_scheduled` cites 2,702.6 s. If the child is killed then, the passing `gate_run` promises a line that never arrives and no `gate_ledger_recorded` says so. The code's claim that a recording cut short "loses no gate" does not hold for the ledger.
- **Fix:** Write the pending file as soon as the `gate_run` is recorded, before `record_reach`, and rewrite it when the table is built.

**ID: L5-2**
- **Severity:** minor
- **Location:** `seldon/core/gate_reach.py:842`
- **Evidence:**
```
ROW_FORMAT = "3"
_FORMAT_OF_RECORDER = {"82ac04201892": "3", "df64e9c52664": "3"}
```
  The committed `state/reach_table.json.gz` names recorder `df64e9c52664`, committed 2026-12-24. SEL-291 (`ab95935b`, 2026-12-25) then changed the hook to refuse rows whose tests start an unmeasured `-E`, `-I` or `-S` Python. The format stayed "3".
- **Why it matters:** Rows the new recorder would refuse stay trusted until their test file changes or the next whole drawing. A row that hides an unmeasured child under-selects tests. Nothing makes an author ask whether a hook change should void rows.
- **Fix:** Keep a second constant for the refusal rules, stored per row. Have `to_draw` re-record rows made under an older one, without voiding the table.

## Lens 6: Adopter readiness

**ID: L6-1**
- **Severity:** minor
- **Location:** `README.md:132`
- **Evidence:** Install goes from `pip install` to credentials, the test suite and a table of sibling checkouts. The only mention of creating a project is in the "Consumers" bullet. `seldon init` does not appear.
- **Why it matters:** A new user has no first command and no expected output. The first thing the README asks them to run is a suite that fails without squiddy installed.
- **Fix:** Add a short "First project" section after Install: create a project, register one artifact or task, run `seldon go`, and show the expected output. Move the suite and its table to a contributor section.

## Lens 7: Brittleness

**ID: L7-1**
- **Severity:** minor
- **Location:** `seldon/core/gate_defaults.yaml:28`
- **Evidence:**
```
# seven days, and 3.3% past seven (...). Two days are left for a red or
# failed run.
```
  Only a passing run draws the table. The log for `state/reach_table.json.gz` shows a gap from 2026-12-18 00:59 to 2026-12-24 20:49, almost seven days.
- **Why it matters:** The five-day value assumes a passing run within two days. When main stays red, the table passes the measured seven days and no plan says so, although red is when selection matters most. ADDENDUM 54 rejected naming age in `owed` because that would start runs, so this is a known trade with no alarm.
- **Fix:** Raise a standing notice, not an `owed` cause, when the table passes seven days. That starts no run.

**ID: L7-2**
- **Severity:** note
- **Location:** `seldon/commands/dispatch_worktree.py:2678`
- **Evidence:** REVIEW-017 F-01, REVIEW-018 F-01, REVIEW-019 F-01, SEL-271, SEL-295 and L1-1 are the same fault: a value is read, a long step runs, and the value is acted on. Each was fixed by re-reading one more field at one more place.
- **Why it matters:** The root cause is that a decision's inputs are not declared, so each new concurrent writer exposes another stale read. The known pattern is optimistic concurrency control with a validated read set (Kung and Robinson 1981, which this code already cites).
- **Fix:** Give the merge round and the claim one `validate(read_set)` step under the lock, listing every input: task state, predecessors, closure, stop files, base commit. New inputs are then added to the list.

## Lens 8: Configuration keys

I searched the code for the last segment of every key in `seldon.yaml`, `seldon/core/gate_defaults.yaml`, the domain files and `models/`. This finds a missing name, not a key that is read and ignored. All the new gate keys are read: `owed_every_s`, `reach_redraw_s`, `main_nice`, `main_limit_factor`. The names it did not find in the domain and registry files are schema types, properties and role names, which I did not trace.

**ID: L8-1**
- **Severity:** minor
- **Location:** `seldon.yaml:493`
- **Evidence:**
```
      # Read by no code since SEL-297 (AD-034 ADDENDUM 54): the table's age makes no plan and no run. It stays while a
      # release before that one, which refuses a map without it, can still be rolled back to.
      max_age_s: 172800
```
- **Why it matters:** `gate_reach.py:137` checks the value and nothing uses it. A project that sets it gets no limit and no message. The exception is documented here but has no removal date, which `~/GitHub/CLAUDE.md` section 1 requires of a time-boxed shortcut.
- **Fix:** File the removal, tied to the oldest release that can be rolled back to. Until then, have `seldon verify` say the key has no effect.

## Synthesis

1. The change does what it set out to do: main's run, its recording and the release trial no longer hold the queue.
2. That removed the condition the merge round relied on, so a merge can land through a closure opened during its gate (L1-1).
3. The code comment stating the old condition is still there and is now false.
4. Cleanup after a dead child can kill a healthy run and record a false red main (L2-1).
5. The handover from child to pass can lose a pass record in two ways (L2-2, L5-1).
6. The tool gate now fails closed for two decisions and still fails open for hard stops, withdrawn tasks and the own-spec rule (L3-1).
7. The suite's default fixture runs the child inline, which hides the new concurrency (L4-1).
8. The reach table lost its age limit and its check on a changed recorder; the replacements are a hand-kept constant and a status line.
9. The compare-and-set on `blocked` and `completed`, the order check at the claim and the returned usage-limit trial read as sound.
10. I found no blocker. There are six majors: five in code and one in tests.

**Fix first**
1. **L1-1:** read the closure again before the fast-forward.
2. **L3-1:** make every tool-gate refusal stand when its record or the store fails.
3. **L2-1:** signal only the dead child's own gate.

L5-1 and L2-2 should follow together, since both concern the same pending file.

**What the suite should add**
- A red scheduled run recorded during a merge round.
- `_died` while a hand-run `seldon gate main` holds the checkout.
- A child killed during the recording in a project whose full gate is its record.
- A `take_in` whose commit fails once, and one repeated after a crash.
- `tool-gate` with a pending hard stop and a store whose append or read raises.
- An inspector that fails on every tick.

**Verdict.** The repository largely does what its operational notes claim: work is dispatched in worktrees, gated, merged and recorded, and most rules I traced have a named enforcing line. Three claims do not hold in this snapshot. A red main does not close merges "from the moment it is recorded". A recording cut short can lose the gate's ledger line. The tool gate does not refuse every call it should when it fails. The README's broader guarantees, reproducibility and bounded graph slices above all, describe an intended design that the README itself lists as not built.
