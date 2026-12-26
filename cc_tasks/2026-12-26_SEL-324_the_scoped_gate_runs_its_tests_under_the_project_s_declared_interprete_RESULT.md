# RESULT: SEL-324, the gate runs its tests under the project's declared interpreter wherever it is started

**The fault is fixed, and the replay shows it.** REVIEW-019's merge-gate files, run again on its own commit with the dispatcher's
PATH: 95 passed under squiddy's declared python. Without it, the same five files fail as they did at 12:17Z.

**squiddy is still blocked until this is released.** For the next check-in: once the release holding this is `current`, redrive
squiddy's REVIEW-019, SQ-282, SQ-283 and SQ-284. I did not touch squiddy.

**Done: Part A.**

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-26_SEL-324_the_scoped_gate_runs_its_tests_under_the_project_s_declared_interprete.md`. No addendum.
**Failure class:** test:squiddy:tests/test_a_served_work_carries_its_notices.py | seen before: 4 (squiddy:REVIEW-019, squiddy:SQ-282, squiddy:SQ-283, squiddy:SQ-284) | cause: `gate_plan.run` started the scoped gate's test command with the calling process's environment and never applied `dispatch.stations.interpreter`, so in the merge round squiddy's `python -m pytest` was the dispatcher's python, which has no `linkml_runtime` and no `gen-pydantic` (record: docs/evidence/scoped_gate_interpreter/replay.md; factory docs/evidence/diag044/README.md) | change: removes the cause | sfv: none (a deterministic gap in code; no state of the pipeline was lost, invented or superseded)
Recall used: seldon:AD-037-R15, seldon:2026-10-22_STATION-001_a_check_runs_the_projects_declared_interpreter_RESULT, seldon:2026-12-18_SEL-266_filings_e4bb351d_and_12f7057b_are_answered_a_gate_record_project_can_be_scoped_and_a_new_top_level_entry_plans_full_RESULT, seldon:LESSON-004

## Each caller, and the interpreter it passes now

Every one passes the project's `dispatch.stations.interpreter`. A project that declares none is unchanged.

| Where a gate is started | Before | Now |
|---|---|---|
| Stop gate (`dispatch_stations.py`, `_stop_gate_plan`) | none; right only through the session's PATH | the declared one |
| Merge gate, scoped or full (`dispatch_worktree.py`, `_gate`) | none | the declared one |
| The two alone runs of a red (`_merge`'s `red_alone`, through `alone_pair`) | none | the declared one |
| Scheduled run on main (`dispatch_gate.py`, `run_scheduled`) | none | the declared one |
| Release trial (`dispatch_gate.py`, `trial_gate`) | none | the declared one |
| `seldon gate run` and `gate alone` (`gate.py`) | none | the declared one |
| Full tier by record, and the scheduled record | the declared one | unchanged |

- **One place applies it:** `gate_plan.run`, with the stations' own `check_argv` and `interpreter_env`. There is no second copy.
- **Only the first word of the command is replaced.** The rest is a shell line and is kept as written.
- **The `gate_run` record names the interpreter** when one is declared.

## The replay: predicted and actual

| Run | Predicted | Actual |
|---|---|---|
| With squiddy's declared interpreter | the five files pass | 95 passed, 0 failed |
| Control, with none | the same five files fail, 46 tests | 46 failed, 49 passed; the same five files |

The merge gate's temp folder has no part in it: the replay used the launchd job's. SQ-282 to SQ-284 each failed a sixth file, which
I did not replay; DIAG-044 read the same errors there. The squiddy clone is removed. Record: `docs/evidence/scoped_gate_interpreter/`.

**The number to watch:** squiddy's scoped merge gates that fail on a missing module or generator. 4 of 4 on 2026-12-26; 0 expected
after the release.

## The ruling

AD-037-R15 named checks and sessions, not the gate's own command. It is amended:
`docs/design/AD-037_ADDENDUM_20_the_gates_own_test_command_runs_under_the_declared_interpreter.md` (its prior-art check passed).

## Tests

- The new file: 16 passed. Before the change, 15 failed; the one that passed is the control with nothing declared.
- The gate, dispatcher, release and station files around it: all passed. The whole suite was not run.

**Files outside Touches:** AD-037 ADDENDUM 20, its pending register record, and the prior-art ledgers under `state/`.

**Refused once:** the session guard failed on one read-only call, an inline Python script (`ValueError: min() iterable argument is
empty`). I ran the same thing from a script file. The guard's own error is not fixed here.

## Still open

- squiddy's main stays red until its own test that leans on the working directory is fixed (DIAG-044, fault 2).
