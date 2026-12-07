# SEL-183 Part B step 1: where a scaffold test's seconds go (`tests/test_dispatch_launch.py`, profiled)

**Date:** 2026-12-07. **Tree:** this worktree, `worktree-mellow-weaving-book` at `cc735777` (main), Python
3.12 (anaconda), pytest 9.0.2, one process (`-p no:randomly`, no xdist). Machine load average 4.7 to 5.9 during the
runs (other sessions were running); the three plain runs differ by 15 %, which is that load.
**Tools:** `tools/` beside this file; every number below is reproducible from them and from `data/`.

## 1. Method

1. **Three plain runs** of the file alone, serially, with `--durations=0` and JUnit (`tools/profile_runs.py`):
   `data/three_runs_per_test.md`.
2. **One instrumented run** (`tools/instrumented.py`) with three instruments, none of them in seldon:
   - a `sitecustomize.py` on `PYTHONPATH` that logs every Python process's start and end (`tools/prof/`);
   - a `git` shim first on `PATH` that logs every git invocation's wall time (`tools/prof/shim/git_shim.pl`);
   - a pytest plugin that records each test's window, its setup/call/teardown and the in-process time spent in Neo4j
     calls (`Session.run`, the managed transactions, driver creation) (`tools/prof/sel183_prof.py`).
   `tools/analyse.py` then attributes each instant of a test's window to the innermost child running then (the
   one started last), and the rest to the pytest process itself ("in-process"): `data/attribution_per_test.md`.
3. **cProfile** of five tests, each alone (`tools/instrumented.py` second half; summaries in
   `data/cprofile_summaries.txt`): the two slowest (`..._commits_the_registration_record_with_the_file_it_records`,
   `test_a_clean_task_is_claimed_launched_and_finished`), two typical (`test_a_pass_with_nothing_eligible_writes_no_event`,
   `test_status_writes_no_event_and_reports_the_vector`, near the file's median) and the task's example
   (`test_an_allowlist_task_is_launched_with_its_hosts`).
4. **One function timed alone:** `qc.parallel_records` (`tools/time_register.py`).

**Instrument limit, stated.** A Python child whose environment drops `PYTHONPATH` does not load the logger, so it is
not counted as a Python process; its time is attributed to whatever logged process (or the test itself) was running
around it. The dispatched session's environment is built without `PYTHONPATH` (SEL-114, AD-037-R26), so the stub
session's own children are under-counted: only 4 of its `python -c` graph walks were logged. Every git call is
counted (the shim is found by name on `PATH`). The shim adds a Perl start, about 10 ms, to each git call.

## 2. The file, alone

| run | seconds | tests | per test |
|---|---:|---:|---:|
| 1 | 362.1 | 35 | 10.3 |
| 2 | 417.0 | 35 | 11.9 |
| 3 | 378.6 | 35 | 10.8 |
| instrumented | 377.3 | 35 | 10.8 |

The same file in the gate: 536 s (15.3 s a test) in SEL-175's whole-suite gate and 788 s (22.5 s a test) in SEL-172's,
under six workers. Run alone it costs half to two thirds of that.

## 3. Where the seconds go (the instrumented run, 377.3 s)

| where | seconds | share | processes |
|---|---:|---:|---:|
| Python child processes: `seldon dispatch tool-gate` (the controls' planted probe, AD-038-R45) | 131.0 | 35 % | 169 (13 per launching test) |
| in the test process itself (fixture code, the pass's own Python, Neo4j calls, assertions) | 119.7 | 32 % | |
| of which Neo4j calls | 8.6 | 2.3 % | |
| git child processes | 103.3 | 27 % | 4,059 (median 106 a test, most 623) |
| Python child processes: the commit hooks (`seldon hooks pre-commit`, `prepare-commit-msg`, `commit-msg`) | 19.6 | 5 % | 212 |
| Python child processes: the stub session's graph walk (`python -c`) | 3.7 | 1 % | 4 counted (see the limit above) |

By phase: setup 61.0 s (the `project` fixture: `git init`, the hooks installed, the first hooked commit, a models
home, a clean test database), call 315.1 s, teardown 1.1 s. git's verbs, most frequent first: `rev-parse` 2,013,
`config` 822, `status` 374, `check-ignore` 173, `ls-files` 105, `worktree` 94.

**The rule under test is not in this table at a size that shows.** Under cProfile (`data/cprofile_summaries.txt`),
inclusive of everything they call:

| test (profiled total s) | `parse_network` | `static_checks` | `evaluate` | `dispatch once` | `_controls_gate` | `_launch_inplace` | `finish_session` | fixture `project` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| allowlist (34.4) | 0.00 | 0.01 | 0.16 | 27.2 | 13.7 | 11.0 | 1.9 | 1.9 |
| clean task, launched and finished (38.8) | 0.00 | 0.01 | 0.09 | 28.6 | 12.0 | 14.4 | 1.6 | 2.1 |
| registration record committed with its file (37.9) | 0.00 | 0.01 | 0.11 | 30.9 | 16.2 | 11.1 | 3.0 | 1.5 |
| nothing eligible writes no event (23.9) | | 0.01 | 0.01 | 1.8 | | | | 1.4 |
| status writes no event (23.3) | 0.00 | 0.01 | 0.12 | (`status`: 14.5) | | | | 1.7 |

(cProfile inflates Python time by about 2x and adds pytest's start-up to the total; the ratios are what it is for.)

So the decision a test is named for (how one header line parses, whether a non-candidate has criteria, when a
streak alarms) takes milliseconds, below 1 % of the test. **Stop condition 1 does not hold: the profile does not
refute the cause.** It refines it, below.

## 4. What the profile adds to the cause

Most of a scaffold test's time is not the repository, the database and the child processes in general. It is
**two effects the pass makes whatever the test is about**, plus git:

1. **The controls' planted probe.** Every pass that reaches a launch runs `_controls_gate`
   (`seldon/commands/dispatch.py:3886`), which, when the launch line's fingerprint is new, runs
   `controls.try_limits`: 13 child `seldon dispatch tool-gate` processes, each a full Python start and CLI import, about
   0.78 s each. Every test makes a fresh project, so every launching test pays it: **10.1 s of the 20.5 s mean of the 13
   launching tests (49 %)**. None of those 13 tests is about the controls. In the reach table, a change to
   `controls.try_limits` selects 64 files holding 70.5 % of the suite's test-seconds (`data/reach_shares.txt`).
2. **Seldon's own decision register, read on a `status` or a parallel check.** `dispatch status` calls `parallel_hold`,
   which calls `qc.parallel_records` twice. Each call parses every record in seldon's register (330 records from 545
   files; `SELDON_ROOT` is the source checkout, not the test's project): **2.1 s a call, unprofiled**, so 4.2 s of the
   status test's 6.9 s. Its cost grows with the number of decisions seldon records. A test of a scratch project depends
   on, and pays for, the real repository's history.
3. **git, as a process per question.** 4,059 git processes for 35 tests, two thirds of them `rev-parse` and `config`.
   The `ten_passes` test makes 623. Each answer is a fact (the branch, a path's tracked state, the tree's dirt) the
   pass could be handed.

The Neo4j database, which the scaffold was assumed to make slow, is 2.3 % of the time.

## 5. The cheap tests, for scale

The fastest scaffold tests (the API key, the stop file, `disabled`: 1.8 to 2.1 s) never reach a launch, and are almost
all fixture: 1.6 to 1.9 s of setup, 0.2 to 0.5 s of call. The fixture alone sets the floor of any test that uses it.
The three trial tests (`trial/`), which call the rules with no fixture, ran in 0.11 s together.

## 6. The next four files, and the fixture alone

The same instruments on the next four costliest scaffold files (`data/instrumented_next4.md`) put the five files at
1,556 s for 108 tests: the probe 617 s (40 %; 18 % to 70 % by file, 32 % leaving out the controls' own file), git 365 s
(23 %, 12,965 processes), the test process 363 s (23 %, of which Neo4j 37.8 s), the hooks 106 s (7 %). The pattern of
section 3 holds beyond one file. Timed alone, `make_project` takes 1.64 s (median of five,
`data/make_project_seconds.txt`), and the five files build 0.87 projects a test by their `git init` counts. A register
read takes 2.0 to 2.5 s (`data/register_read_seconds.txt`). The plan orders its seams from these numbers.
