# AD-037 ADDENDUM 20: the gate's own test command runs under the declared interpreter

**Date:** 2026-12-26. **Status:** Accepted. Written by SEL-324
(`cc_tasks/2026-12-26_SEL-324_the_scoped_gate_runs_its_tests_under_the_project_s_declared_interprete.md`), from factory
DIAG-044.
**Amends:** AD-037-R15 (Amendment 20.1). No new ruling.
**Reads, does not amend:** AD-034-R37 as amended by SEL-293 (a merge gate runs a bounded set), AD-034-R39 (a red main).
**Code:** `seldon/core/gate_plan.py` (`run`, `under_interpreter`, `run_alone`, `alone_pair`, `record_payload`) and its
callers in `seldon/commands/dispatch_worktree.py`, `dispatch_stations.py`, `dispatch_gate.py` and `gate.py`.
**Tests:** `tests/test_the_scoped_gate_runs_under_the_declared_interpreter.py`.

## 1. What was wrong

AD-037-R15 names two things that run under a project's declared interpreter: its checks and its dispatched sessions. The gate's
own test command is a third, and nothing said so. SEL-266 gave the rule to the record command and SEL-267 to the reach
recorder. `gate_plan.run`, which starts every other gate, still used the calling process's environment.

In a session that was right by accident, because the session's PATH leads with the project's `bin`. In the merge round it was the
dispatcher's python. It did not show while every squiddy merge gate was the full tier, which is the record command. On 2026-12-26
squiddy's main went red, its merges ran the scoped gate for the first time, and four of four failed on modules that the
dispatcher's python does not have.

## 2. Prior art

### Internal

- STATION-001, SEL-266 and SEL-267: the same fault at three other places, each fixed with `stations.interpreter_env` and
  `check_argv`. *Followed:* the runner uses those two functions and no copy of them.
- saved receipt: df5c4bbc5af7690b

### External

The task's Network line is `none`; nothing was fetched. The external ground is ADDENDUM 03's (PEP 405; runners that execute a
project's commands under the project's environment).

- saved receipt: ca5434b4a2ccd7fe

  The rows printed share words with the query (environment, stage, execution). None is about which interpreter runs a test.

## 3. The ruling, as amended

<a id="AD-037-R15-SEL-324"></a>Amendment 20.1, of AD-037-R15: The project's declared interpreter is also the one its gate runs under, at every place a gate is started: the Stop gate, the merge gate, the scheduled run on main, a release trial, the alone runs of a red, and `seldon gate`. Each caller of the runner passes the declaration, and none relies on its own PATH. A step whose first word is `python`, `python3`, `pytest` or `seldon` starts as that interpreter. Every step has the interpreter's `bin` first on `PATH` and `VIRTUAL_ENV` set. The `gate_run` record names the interpreter. A project that declares none is unchanged, and its record carries no such field.

## 4. What follows from it

- **A step is a shell line.** Only its first word is replaced; the rest is kept as written, because quoting it as an argument
  list would change what `$NAME` and `&&` mean. A line that starts with an assignment or a launcher finds the interpreter on PATH.
- **An absolute python in a project's `test_command`** (slosh-pipe's and arnold's today) still runs as written.
- **What the gate selects, its budget, and what a red main does to a merge** are untouched.

## 5. What to watch

`docs/evidence/scoped_gate_interpreter/replay.md` holds the prediction and the replay. The number that shows it works is
squiddy's scoped `merge_gate` runs that fail on a missing module or generator: 4 of 4 on 2026-12-26, expected 0 once the release
that holds this is `current`.
