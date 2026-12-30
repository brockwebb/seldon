# Review: seldon snapshot at `72162c63`, `/tmp/seldon_span_r14/change.diff` (SEL-364, AD-034-R81, and a model lock refresh)

## What was run, and what was not

- **Suite and lint:** not run, by instruction.
- **Imports:** `seldon.core.own_processes`, `seldon.core.interruption`, `seldon.core.controls`, `seldon.commands.dispatch` and `seldon.commands.dispatch_worktree` were each imported alone in a fresh process through `review_run.py`. All five imported (0.01 to 1.04 s).
- **Real process table:** the sandbox refuses `ps` (`Operation not permitted`), so nothing here was tested against real process trees.
  - `_run` on a real one-line Python child returned 0 and gave `left_running: None` with an error, not `[]`.
  - `_run` with an inspector asking for a reap stopped a real 60 s child with SIGTERM in 0.59 s, through the `_reap_alone` fallback.
- **Pretend process table:** I replaced `table`, `_mark`, `os.kill` and `os.killpg` in-process and called `Watch.look/runs/stop/left`, `note_end`, `finish_fields`, `stop-own`, `_terminate_orphaned_session` and `_reap_group`. No real process was signalled by these. Findings marked "simulated" come from here.
  - Worked as described: children are signalled before parents, `finish_fields` answers once, and a saved list finds a hidden child after its parent has gone.
- **Text:** `resume_clause` names the left runs and is unchanged without them. `signal_refusal("pkill -f pytest")` contains `stop-own`; `kill 123` and `seldon dispatch stop-own 123` pass.

## What each removed or changed guard protected

| Removed or changed line | What it guarded | What guards it now |
|---|---|---|
| `_end_unwaited`: `if own_group … else proc.terminate()` | Never signal a group the session shares with its holder | `seldon/core/own_processes.py:228-232` does not widen through the caller's groups and removes its ancestors; `seldon/commands/dispatch.py:4649` checks the group is the child's own |
| `_reap_group`: `except ProcessLookupError` returns "none" | An already ended session | `dispatch.py:4629` |
| `_reap_group`: SIGTERM, wait, SIGKILL on the group | A session that ignores SIGTERM | `own_processes.py:293-304`, fallback `dispatch.py:4636` |
| `_terminate_orphaned_session`: `killpg(session_pgid)` with no other condition | An orphaned session is always signalled | **Only when the table and the saved list are both readable. Nothing guards the failure path (L2-1)** |
| Same: `pgid == os.getpgrp()` skip | Never signal the caller's own group | Supervisor's group: `dispatch_worktree.py:1180`. Session: `own_processes.py:232` |
| Same: `except PermissionError: continue` | Another user's process | `dispatch_worktree.py:1184`; the `except` in `own_processes.py` `_signal` (307-320) |
| `_run`: `wait(timeout=inspect_every_s if inspector else None)` | Inspection cadence | `dispatch.py` `_run`, `inspect_at`. The cadence is kept, and no inspection runs without an inspector |
| `_lease_update(drop=(SESSION_PGID_FIELD,))` | A reused pid after the session's end | `dispatch_worktree.py:1519` drops both fields |

## Lens 1: scope and invariants

R81's clauses and what enforces each:

| Clause | Enforced at |
|---|---|
| Another session's process is never included | `own_processes.py:231` |
| Children and group members are included | `own_processes.py:168-186` |
| Seen before, same pid and start time | `own_processes.py:230` |
| No command line or environment is recorded | `own_processes.py:79-81` |
| A failed look is not written as empty | `own_processes.py:333-344` |
| A resumed session is told | `seldon/core/interruption.py:449-452`, `528-544` |
| Every process is stopped when the session asks | Broken by L2-2 |
| A pid without its recorded start time is never signalled | Broken for the supervisor's group (L1-1) |

**ID: L1-1**
- Severity: major (the line predates this change; R81 now promises otherwise)
- Location: `seldon/commands/dispatch_worktree.py:1179-1183`
- Evidence:
```python
pgid = body.get("pgid")
if isinstance(pgid, int) and pgid != os.getpgrp():
    try:
        os.killpg(pgid, signal.SIGTERM)
```
  Simulated with a lease holding only `pgid: 9500`: `signals [('group 9500', 'SIGTERM')]`, with no identity check. The lease records a start time for the session (`:1492`) and none for the supervisor.
- Why it matters: this path runs only when the supervisor is already dead, so its number may belong to someone else, most likely after a restart. R81 says a pid whose start time is not the recorded one is never signalled, and the addendum calls one such signal its refutation.
- Fix: in `dispatch_supervise`, write `pgid_started: _process_started(os.getpgrp())` beside `pgid`. Before the `killpg`, require the live group leader's start time to match. If the leader is gone or differs, say so and do not signal.

## Lens 2: correctness

**ID: L2-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:1189-1207`; compare `seldon/commands/dispatch.py:4633-4636`
- Evidence:
```python
except (OWN.TableUnread, OSError) as exc:
    click.echo(f"STALE: the processes of session {child} could not be read ({exc}); it may still run", err=True)
    OWN.note_error(child, exc)
    return delivered
```
  Simulated with session 9400 alive and correctly recorded:
```
control                 returned True  signals [(9400, 'SIGTERM')]
ps unread               returned False signals []
saved list damaged      returned False signals []
log_dir/own unreadable  returned False signals []
```
- Why it matters: the old code always signalled the recorded group. Now one `ps` timeout, one malformed `ps` line, a full disk or a damaged list leaves the orphan running and spending. The caller still ends the task, and for an in-place holder deletes the session's record (`:853`), so no later pass can retry.
- Fix:
  - Treat an unreadable or unwritable list as "no list" and go on from the process table.
  - When the table itself is unread, compare `_process_started(pid)` with the recorded start and, on a match, signal the recorded group, as `_reap_alone` does.
  - Call `drop_inplace_session` only when the session is shown to be gone.

**ID: L2-2**
- Severity: major
- Location: `seldon/core/own_processes.py:269-273`
- Evidence:
```python
if self._marks.get(os.getpid(), (None, None))[1]:
    spared += [r.pid for r in own if self._marks.get(r.pid, (None, None))[1] is False]
...
helpers = _closure(rows, spared, groups=lambda p: p.pgid not in shared)
```
  Simulated: run 9200 started by an earlier Bash call, child 9201 in its group, CLI helper 9300:
```
child env kept               look [9201, 9200, 9300]  runs [9201, 9200]
child env -i PATH=..         look [9201, 9200, 9300]  runs []
child env without CLAUDE_PID look [9201, 9200, 9300]  runs []
stop-own: exit 0, "stopped: nothing was running", signals []
```
- Why it matters: any process whose visible environment lacks `CLAUDE_PID` counts as a CLI helper, and its whole group is spared with it. One child started with a cleaned environment therefore hides the whole run. The project's own tests start such children (`tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py:81`). `stop-own` then reports success while the run goes on.
- Fix: identify a helper by descent. It is a process without the mark whose chain of parents to the CLI passes through no marked process, and whose group holds no marked process. Do not spread "spared" through a group that has a marked member. Print what was spared, so "nothing was running" is said only when it is true.

**ID: L2-3**
- Severity: minor
- Location: `seldon/core/own_processes.py:299`; `seldon/commands/dispatch.py:4525`
- Evidence: `[r for r in found if r not in sent]` compares whole `Proc` rows, including `ppid` and `name`. Simulated with a parent that ends at once and a child that needs 0.5 s:
```
signals: [(9101, 'SIGTERM'), (9100, 'SIGTERM'), (9101, 'SIGTERM')]
line: 9101 (pytest, …), 9100 (sh, …), 9101 (pytest, …)
```
- Why it matters: when the parent ends, the child's parent becomes 1, so the child looks new and gets a second SIGTERM in the middle of its cleanup. The report lists it twice. The `p not in out.left` filter has the same fault and can list one process as both stopped and still running.
- Fix: compare on `Proc.key` in `stop` and in `stop_own`.

**ID: L2-4**
- Severity: minor
- Location: `seldon/core/own_processes.py:234-236`
- Evidence: `_own` calls `self._save()` before `return found`, and a write error escapes. Simulated with a readable table and an unwritable list: `{'left_running': None, 'left_running_error': "FileExistsError: …"}`.
- Why it matters: a successful look is thrown away because its cache could not be written. On a full disk the finish loses the names, and a reap falls back to stopping the session alone.
- Fix: catch `OSError` around `_save` in `_own`, say it once, and return `found`.

**ID: L2-5**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:1198-1202`; `seldon/commands/dispatch.py` `_run`, where `own.add` runs before `on_spawn`
- Evidence: simulated with a live session and a lease that has no `session_pgid` yet: `returned False signals []`, and the finish says `left_running: [pytest 9100, claude 9000]`.
- Why it matters: if the supervisor dies between starting the session and recording it, the session itself is reported as a leftover run and left spending. This change puts a full `ps` read inside that window.
- Fix: call `on_spawn` before `own.add`. Have the saved list mark which entry is the session, so this branch can stop it.

**ID: L2-6**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:871` and `:1195`; `seldon/commands/dispatch.py:2817-2834`, released at `:2885`
- Evidence: `_end_dead_holder` runs while the pass holds the filing lock and now calls `own.stop(S.REAP_GRACE_S)`: up to 30 s, plus 5 s for SIGKILL, for each dead holder. The old code sent SIGTERM and returned. `filings.lock_wait_s` is 120 (`seldon.yaml:759`).
- Why it matters: the lock's own docstring says "a filer never waits on a session". Four stubborn orphans would exceed the filer's limit.
- Fix: send SIGTERM under the lock and finish the wait, SIGKILL and final look after `_release_filing`, as landings already do through `later`.

## Lens 3: security and egress

No new network call, dependency or secret on disk. Environments are read in memory, and only pid, start time and program name are kept. No Dockerfile is touched.

**ID: L3-1**
- Severity: minor
- Location: `seldon/commands/dispatch.py:4499-4500` against `:4517-4518`
- Evidence: the help says it "never signals … the CLI's own helpers". The PID path checks `own.look()`, which includes them. Simulated `stop-own 9300`, an MCP helper: `stopped: 9300 (mcp, …)`, exit 0.
- Why it matters: a session can cut off its own tools with a command whose help says it cannot.
- Fix: check and stop PID against `own.runs()`, and refuse a helper by name.

## Lens 4: tests

`tests/test_a_sessions_own_runs_are_named_and_stopped.py` uses real processes and includes neighbours that must survive. That is sound for the cases it plants. Its gaps match the faults above.

**ID: L4-1**
- Severity: major
- Location: `tests/test_a_sessions_own_runs_are_named_and_stopped.py`, section "a supervisor that died"
- Evidence: every call there is `W._terminate_orphaned_session(body)` with no `log_dir`. Production always passes one (`dispatch_worktree.py:871`). No test names `own_processes_path`, reads a saved list back, or makes the table unreadable on this path.
- Why it matters: the addendum's "a pass that finds that process dead reads the file" is unproved by the suite, and L2-1 passes unseen. In my simulation the read-back itself worked.
- Fix: add orphan tests with `log_dir` for a hidden child found only through the saved list, a damaged list, and an unread table. The last two must still end the session.

**ID: L4-2**
- Severity: minor
- Location: same file, `CLI` stand-in and `test_stop_own_inside_a_bash_call_leaves_the_clis_helpers_and_the_call_itself`
- Evidence: every planted run keeps `CLAUDE_PID`, and each planted run is a single process.
- Why it matters: the test proves helpers survive but not that a run with a cleaned child is stopped (L2-2).
- Fix: add an earlier run whose child has `env={"PATH": …}` and assert that both end.

## Lens 5: provenance and evidence

`left_running` goes from the look, to `dispatch_finished`, to the resume prompt, with failure kept distinct from empty. The lock's new evidence file exists (`docs/evidence/model001/refresh_2026-12-30.json`); I did not read it, by instruction.

**ID: L5-1**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:1194-1197`, `:882-893`
- Evidence: an orphan's finish records only `orphaned_session_terminated: true|false`. The pids signalled, and whether SIGKILL was needed, are dropped, though `Stopped` holds both.
- Why it matters: R81's refutation is "one signal to a process of another session". No event records which processes a stop signalled, so that cannot be checked afterwards.
- Fix: write the `row()` of each entry in `out.signalled` and `out.killed` to the finish or reap event.

## Lens 6: adopter readiness

The README's install and suite instructions are not affected. `stop-own` is described in `docs/conventions/dispatched_session_protocol.md:86-89` and in the guard's refusal. `dispatch adopt` ignores the whole log directory (`seldon/core/adopt.py:302`), so the new `own/` folder does not dirty a consumer's tree. No finding beyond the help text in L3-1.

## Lens 7: brittleness

**ID: L7-1**
- Severity: minor
- Location: `seldon/core/own_processes.py:54-56`, `:269-270`
- Evidence: `#: The Claude CLI sets this in the environment of its Bash calls and not of its own helpers (seen in 2.1.358).`
- Why it matters: the split between a helper and a run rests on an observed variable of one CLI version. If a later CLI stops setting it, line 269 is false, nothing is spared by mark, and `stop-own` would stop helpers that have a group of their own.
- Root cause and known pattern: ownership is inferred afterwards from the process table. The established pattern is to record ownership at the start: a supervisor's child registry, or a job object or cgroup where the system has one.
- Fix: have `START_LINE` write each run's pid and start time to a session registry that `stop-own` reads first, and keep inference as the fallback. Until then, refuse the no-PID form when the caller's own environment lacks the mark.

## Lens 8: configuration keys

The change declares no new key. I searched the code for the name of every key in `seldon.yaml`, `models/models.lock.yaml` and `models/registry.yaml`. The only names absent are data keys (test paths, folder names, role names and model ids). This is a name search, so it does not prove that each key is acted on.

**ID: L8-1**
- Severity: note
- Location: `seldon/core/own_processes.py` (`LOOK_EVERY_S`, `SETTLE_S`, `KILL_WAIT_S`, `STOP_POLL_S`, `PS_TIMEOUT_S`); `seldon/commands/dispatch.py` `STOP_OWN_GRACE_S`
- Evidence: six time limits are constants in source.
- Why it matters: `~/GitHub/CLAUDE.md` section 2 puts timeouts in configuration. A loaded machine that needs a longer `ps` limit needs a code change, and that timeout triggers L2-1.
- Fix: read at least `PS_TIMEOUT_S` and `LOOK_EVERY_S` from the `dispatch` block, with today's values as defaults.

## Synthesis

**Executive summary**

1. The change lets the dispatcher find, name and stop every process a session started, not only its process group.
2. The ordinary paths behaved as described in every case I could run or simulate.
3. The failure path for an orphaned session is worse than before: an unreadable table or list means no signal at all (L2-1).
4. For an in-place holder, the only record of that orphan is then deleted.
5. `stop-own` can report "nothing was running" with exit 0 while a run continues (L2-2).
6. The supervisor's group is still signalled on a bare number, against R81's own text (L1-1).
7. A slow child whose parent has ended is sent SIGTERM twice and reported twice (L2-3).
8. `stop-own PID` will stop a CLI helper its help says it never touches (L3-1).
9. The suite tests neither the saved list nor the orphan failure path (L4-1).
10. No blocker found. Real process trees were not exercised here because the sandbox refuses `ps`.

**Fix first**

1. L2-1: always end a recorded orphan whose start time matches, and keep its record until it is gone.
2. L2-2: stop treating a cleaned environment as proof of a CLI helper, and name what is spared.
3. L1-1: record and compare the supervisor's start time before signalling its group.

**What the suite should add**

- Orphan tests that pass `log_dir`: a hidden child found through the saved list, a damaged list, and an unread table.
- A `stop-own` test with a run whose child has a cleaned environment.
- A `stop-own PID` test on a helper, which must refuse.
- A stop where the parent ends before a slow child: exactly one SIGTERM each.
- A dead supervisor whose group number now belongs to a stranger: no signal.
- A look whose list cannot be saved: the runs are still named.

**Verdict**

For this change, the repository mostly does what its governing note, AD-034 ADDENDUM 68, claims. Runs left at a session's end are named without exposing command lines or environments, a failed look is kept apart from an empty one, and other sessions' processes are excluded by a clear rule. Two of R81's absolute statements do not hold: "every one of its processes is stopped" fails for `stop-own` when a run has a child with a cleaned environment, and "never signalled" without a matching start time fails for the supervisor's group. The README's resilience claim is also weaker on one path than before the change, because an orphaned session can now be left running when a helper read fails. All three have small, local fixes.
