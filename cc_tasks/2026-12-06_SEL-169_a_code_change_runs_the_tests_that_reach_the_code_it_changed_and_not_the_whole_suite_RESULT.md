# RESULT: SEL-169, a code change runs the tests that reach the code it changed, and not the whole suite (Part A only, per ADDENDUM 01)

**Part A done, stopped after A.** ADDENDUM 01 says to stop after Part A, and the task's second stop condition holds
anyway. The median code change merged in the last 7 days still selects more than half the suite under the best
reading: 78% of test-seconds. No Part B was built. No code under `seldon/` changed.

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-06_SEL-169_a_code_change_runs_the_tests_that_reach_the_code_it_changed_and_not_the_whole_suite.md`
and its ADDENDUM 01 (research first, no build).
**Note:** `docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`
(`seldon prior-art verify`: PASS). **Evidence:** `docs/evidence/sel163/` (its `README.md` lists every tool, input and
output).

**Recall used:** seldon:2026-11-21_SEL-041_the_gate_runs_what_a_change_touched_and_the_whole_suite_only_at_declared_points_RESULT, seldon:2026-11-27_SEL-055_the_gate_runs_what_a_change_can_break_and_no_queue_waits_an_hour_for_a_one_line_change_RESULT

SEL-041's testmon measurement (39 of 41 hook-reached test files missed) changed the approach. I diagnosed testmon
before setting it aside, then built the recorder on coverage.py's subprocess support. SEL-055's RESULT gave step 0
its "no safe way to select tests for code exists yet" baseline, and R38's scheduled run on main.

## Part A

### Step 0: what the landed fixes were built on (note section 1)

From the record only:

- **SEL-041 and SEL-055 cited the right field, but by name or from memory.** They cited Fowler, TAP, Ekstazi,
  Elbaum, Rothermel and Harrold. Of these, only Fowler's page was fetched; TAP's library copy was metadata only.
- **They removed the non-code waste.** Declared slices cover documents, and the whole suite moved to a schedule on
  main (R29 to R40).
- **They left the code case as it was, and the record said so.** Every code change still runs everything.
- **testmon was taken as a verdict, not a defect.** SEL-041's one measurement of it was read as a judgment on the
  whole approach, and the cause of its misses was never looked for.
- **FAC-312 was the first fix to read a held copy (Ekstazi).** It was also the first to record dependencies at run
  time, but it applied this to data files only.

### Step 1: prior art (note section 2)

- **Held copies in factory's library graph, read at the page.** These were Yoo and Harman, Gligoric's dissertation
  (Ekstazi), Legunsen 2016, NameRTS (`pyrts2026names`, for Python), Memon 2017 (TAP), Elbaum 2014, the test-order
  papers (Zhang, Bell, Gyori), Luo 2014 (flaky tests) and Uber's "Keeping Master Green".
- **Receipts.** There are 7 library receipts and 44 internal ones.
- **The field's pattern.** Keep a per-test dependency record built by running the tests. Force everything for a
  small named set. Also run new tests and failing tests. Run everything on main after merge. seldon had built the
  second half of this pattern, not the first.

### Step 2: testmon first, then the recorder (note sections 4 and 5; `testmon.md`, `reaches.md`)

**testmon 2.3.1 fails on this suite, and this is exactly how.**

- `setup_coverage(subprocess=False)` is the only path into `setup_subprocess`, and no caller passes `True`. So no
  child process is ever measured.
- Its map built in 5,037 s.
- It caught 13 of 22 real seeds and missed 304 failing test files. All but 2 of those misses reach the seed through
  a child process: `git` hooks, `mcp-call`, scripts, and the copied gate plugin.

**The recorder** is FAC-312's `sitecustomize` hook plus coverage.py's `patch = subprocess, _exit, execv`, with one
pytest process per test file. It is checkpointed per CLAUDE.md section 15, and its SIGKILL-resume check passes
(`data/check_resume.txt`).

- It recorded 321 of 321 test files, with no errors, in about 90 minutes at 5 workers.
- That is 26,017 unit-seconds, about 1.6 times a whole run's test time.
- The median function is reached by 5 test files.

### Step 3: replay of 7 days (note section 6.2; `replay.md`)

The replay covers 106 merges, 85 of which change code.

| reading | plans full | median share of test-seconds | plans over half |
|---|---|---|---|
| A: functions | 29 | 0.95 | 71 |
| B: + measured reads | 6 | 0.90 | 68 |
| C: + names | 6 | 0.78 | 58 |

The worst case is 1.00, the whole suite: 6 plans, forced by `pyproject.toml`, `tests/conftest.py` or `seldon.yaml`.
All 58 plans over half are listed in `replay.md` and `data/replay_v2.json.gz`. Over the week, reading C would have run
65% of the whole-suite test time.

**The shared modules that cause it.** In 44 of the 52 wide non-full plans, one function alone selects more than half
the suite. They are the dispatcher pass:

- `core/dispatch.py`: `load_dispatch_config` (0.90), `evaluate`, `static_checks`, `disk_state`;
- `commands/dispatch.py`: `dispatch_once`, `evaluate_queue`, `_gate_reading`, `_reconcile`, `_held`;
- `commands/dispatch_worktree.py`: `_merge`, `finish_session`;
- `core/stations.py`: `load_stations_config` (0.87), `inspect`;
- `core/events.py`: `append_events` (0.91);
- `core/reconcile.py:classify` and `core/controls.py:try_limits`.

Most dispatcher, station and hook test files drive a whole pass through a scaffold.

### Step 4: seeds (note section 6.1; `seeds.md`)

Of 25 seeds, 22 broke at least one test and 3 were void.

- **Table at row format 1:** caught 20 of 22, missing 7 files. These are code run from a copy: a package copied
  under `tmp_path` (S01), and the gate plugin copied as `seldon_gate_recorder.py` (S25).
- **Table at row format 2,** with copies mapped back by a named `copies` list: caught 22 of 22, 0 misses.
- **testmon:** caught 13 of 22.
- **The git hooks.** S14 and S15 each ran the whole suite alone, because in the grouped run S13's `pre-commit`
  failed before `commit-msg` and `prepare-commit-msg` ran. Each breaks 118 files, and the table selected all 118.

So the first stop condition (a miss the design cannot remove) does **not** hold. The second (the median plan is over
half) **does**.

### Step 5: the note

The note answers (a) to (e) by name in its section 7, and says in section 8 how a consumer would switch selection on.
For (c), which trade to take next is a value input for the operator:

- a merge-time budget, with the scheduled whole suite catching what the budget skipped after merge (Elbaum and TAP;
  R38 and R39 already exist); or
- restructuring the dispatcher-pass tests so that fewer of them run a whole pass.

Selection alone saves about a third of test time at merge.

## Open items found on the way (not filed here; each needs a task)

1. **51 test files start a child that runs the primary checkout's seldon, not the tree under test.** These children
   are started without the tree on `PYTHONPATH`, so in the gate they test main's code, not the branch's. This is a
   gate-correctness finding, separate from selection (note section 5). Proposed task: "every child process a test
   starts imports the tree under test", with this branch's 51 files as its list (`data/reaches.json.gz`,
   `primary_files`).
2. **10 test files read source with `inspect.getsource`.** The recorder does not count `.py` reads, so a selector
   built on it would miss them (note section 7 (d)).
3. **`test_sel091_neo4j_tests_start_on_an_empty_graph.py` is missed by testmon under S04 and S21.** The cause was not
   examined; the table catches it.
4. **Four test files fail in any clone outside the primary path:** `test_go`, `test_qc_chart`, `test_sel063_part_b`
   and `test_sel114_promotion`. They depend on where the checkout sits.

## Network (ADDENDUM 01: no fetch; hostnames to fetch)

The one fetch was pip's download of `pytest_testmon-2.3.1-py3-none-any.whl` from `pypi.org`, as ADDENDUM 01 item 3
asks. To read the unread leads, a task needs these hosts:

- `learn.microsoft.com`
- `devblogs.microsoft.com`
- `docs.datadoghq.com`
- `testing.googleblog.com`
- `hackthology.com`
- `bazel.googlesource.com`
- `martinfowler.com`
- `arxiv.org`
- `coverage.readthedocs.io`
- `testmon.org`

The exact paths are in note section 9.

## Checks

- `test -f docs/evidence/sel163/reaches.md`: exit 0.
- `test -f docs/evidence/sel163/seeds.md`: exit 0.
- `seldon prior-art verify docs/design/2026-12-06_SEL-169_...md`: PASS (exit 0).
- Recorder kill-and-resume (CLAUDE.md s15.8): PASS (`docs/evidence/sel163/data/check_resume.txt`).

## Spend

No tool made a model call, so the tools used 0 tokens. The session's own tokens are as the dispatcher records them.
The measuring wall time was about 7 hours:

- two full recordings, about 90 minutes each;
- testmon's build, 84 minutes;
- four seeded whole-suite runs, about 15 minutes each;
- single-file judge reruns.

## For factory

The question to decide comes first:

- **The question.** The operator's complaint ("nothing should run the full suite on every change") is answered in
  part: selection is safe on seldon's seeds and saves about a third of test time. Most of seldon's code changes touch
  the dispatcher pass, which most tests run. Going further is a choice between a merge-time budget, with failures
  caught later on main, and restructuring the tests. That choice is the operator's.

Facts for factory's own suite:

- **testmon 2.3.1 cannot see child processes.** For any suite tested through `git` hooks or CLIs run as children,
  testmon's selection is unsafe.
- **FAC-312's hook extends to cover them.** Add `coverage.process_startup()` and put `COVERAGE_PROCESS_START` on its
  keep list, as `docs/evidence/sel163/tools/hook/sitecustomize.py` does.
