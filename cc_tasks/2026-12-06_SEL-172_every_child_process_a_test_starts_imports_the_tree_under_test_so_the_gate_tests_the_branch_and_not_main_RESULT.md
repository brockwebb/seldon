# RESULT: SEL-172, every child process a test starts imports the tree under test, so the gate tests the branch and not main

**Date:** 2026-12-07. **Task:** `cc_tasks/2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main.md`
and its ADDENDUM 01 (hypothesis, experiment, monitoring) and ADDENDUM 02 (packaged recorder in a clone, five
clone-only files, 322 files).
**Evidence:** `docs/evidence/sel172/` (its `README.md` lists every tool, input and output).

**Recall used:** seldon:2026-12-06_SEL-169_a_code_change_runs_the_tests_that_reach_the_code_it_changed_and_not_the_whole_suite_RESULT, seldon:AD-037-R14

SEL-169's RESULT gave three things: the list of 51 files, the recorder method I reused for the fix (a
`sitecustomize` on `PYTHONPATH`, plus a `subprocess.Popen` audit hook that gives an explicit `env` back what it
lacks), and the seeds. AD-037-R14 is the rule whose scope I had to show did not cover these children.

## In short

- **The number, before and after.** Test files with a child that ran the primary checkout's seldon: **51 of 321
  before** (SEL-169) and **0 of 325 after**. That is the packaged recorder in a clone with `--primary`
  (`docs/evidence/sel172/data/primary_files_after.json`).
- **Two causes, both fixed in `tests/` only.**
  - The dispatcher strips `PYTHONPATH` from a session (SEL-114), so every child of a test's stand-in session
    imported the editable install. This covered all 51.
  - A second cause in `test_sel176` (added after SEL-169's recording). A scratch `seldon/__init__.py` was found
    first, and setuptools' editable finder supplied its submodules from the primary.
- **The experiment held.** With S16 (`stop_gate_command`) on, 11 of the 51 files went from green before the fix to
  red after it. 7 of them reproduce with S16 alone, and all 11 are green with nothing on. None went from red to
  green. With no seed on, all 51 are green before and after: no test was passing only because it ran main's code.
- **The sensor is in every session.** Where the tree under test is not the installed checkout (every worktree and
  clone gate), a child that imports the installed seldon fails the session and is named. The standing test also
  works in the primary checkout, by copying the tree with a marker.

## Before the fix (ADDENDUM 01; written at branch base b2928f0a, before any test file was changed)

**Observed.** SEL-169's recording (`docs/evidence/sel163/data/reaches.json.gz`, row key `primary_files`) has 51 of
321 test files in which some child process executed `seldon/` code from the primary checkout
(`/Users/brock/GitHub/seldon`) and not from the clone under test. The modules come in four sets:

- 37 files: 11 modules (`seldon/__main__.py`, `cli.py`, `commands/hooks.py`, `core/hooks.py`, ...). This is
  `python -m seldon hooks <pre-commit|commit-msg|prepare-commit-msg>`, the git hooks of a scratch project.
- 2 files: the same 11 plus `core/worktree.py`.
- 9 files: 50 modules, 2 files: 40 modules, 1 file: 54 modules. These are `python -P -m seldon dispatch
  <stop-gate|part-complete|classifier-denied|...>`: the hook lines of a dispatched session and its
  `part-complete` call.

**Cause, from the code, not assumed.**

- The dispatcher builds a launched session's environment with `seldon.release.session_env`
  (`seldon/commands/dispatch.py:_session_env`, called with `os.environ` in `_run`). Since SEL-114 (AD-037-R26) it
  drops `PYTHONPATH` (`release.SESSION_STRIP`) on purpose: in production a session's own `seldon` calls resolve to
  the pass's release or to the installed code, and a session in a seldon worktree imports its worktree.
- The session's hook lines are `python -P -m seldon dispatch ...` (`release.hook_argv`). `env PYTHONPATH=<release
  root>` is put in front only when a release runs. In a test, none runs. The scratch project's git hooks
  (`seldon/core/hooks.py`) run `"$py" -m seldon hooks ...` in the session's worktree.
- So a child of a test's stand-in session resolves `seldon` through its working directory (a scratch project, which
  has no `seldon/`) and then through site-packages. There it finds the editable install
  (`__editable___seldon_0_1_0_finder.py`), which is the primary checkout. The dispatcher itself ran in the pytest
  process from the tree under test. Only its session's children change trees.
- **Checked on four of the 51 by reading them.**
  - `test_friction002_stop_hook_gate.py` (50-module set): `write_stub` with `part_complete` and `stop_hook`. The
    stub runs `sys.executable -m seldon dispatch part-complete` and the launch's `Stop` hook line.
  - `test_desk004r_tool_commits_what_it_writes.py` (11): its Part B pass launches `write_stub`'s session, which
    commits, so the scratch project's hooks run.
  - `test_sel041_gate_call_sites.py` (11): `make_project` plus `write_stub`. The session commits its RESULT.
  - `test_sel091_neo4j_tests_start_on_an_empty_graph.py` (40): it runs `test_friction002_auto_mode.py`'s tests in
    a child pytest, which launch `write_stub` sessions.
- **One cause covers all 51.** 47 of them call `tests/dispatch_scaffold.write_stub`. `test_dispatch_launch.py`,
  `test_dispatch_notify.py` (which imports `test_dispatch_launch`'s fixtures) and `test_dispatch_own_record.py` write
  their own stub `claude` as a shell script. `test_sel091` reaches a `write_stub` session through its child pytest.
  In every case the child that leaves the tree is a descendant of a session the dispatcher launched with
  `session_env(os.environ)`. That holds for three different stub programs, so a fix in one stub would not cover the
  others. The one place all of them share is the environment the dispatcher gives the session.
- **Why AD-037-R14 did not cover this.** R14 governs a station's `check:` command. `stations.run_check` puts the tree
  it runs in first on `PYTHONPATH` (`tree_path`). SESSION_STRIP exists to serve R14 for real sessions in seldon
  worktrees. Neither rule says what a test's stand-in session should import. In production a session's children run
  the installed code, which is the code the dispatcher runs. In a test, the installed code is the primary checkout and
  the dispatcher runs the tree under test, so the two differ. SEL-147 fixed the gate command's own `PYTHONPATH` entry,
  and that entry is exactly what the session strip removes.

**Hypothesis (numbers, with what refutes it).**

1. After the fix, the packaged recorder (`python -m seldon.core.gate_reach record <clone> <out> --primary
   /Users/brock/GitHub/seldon`) finds 0 test files of the branch's 324 with a non-empty `primary_files`. Before, it
   was 51 of 321. Refuted if the count is above 0: that would be a second cause, to be named.
2. With the subprocess seeds S13 to S16 of SEL-169 switched on (the three git hooks and `stop_gate_command`), the
   seeded code is reached only through a session's children. In a clone outside the primary path, run with
   `PYTHONPATH=<clone>` as the gate runs, some of the 51 files are green before the fix and red after it.
   Refuted if no file goes from green to red. Also refuted if any file goes from red to green, because that would
   mean the fix hides a failure.
3. With no seed on, the 51 files end the same way before and after the fix. A file that goes red with no seed on was
   passing only because it ran main's code, and it is listed, not skipped (stop condition 1).

**Experiment.** Two clones of the branch under `/tmp/sel172/`: `before` at b2928f0a and `after` at the fix's commit.
In each, SEL-169's seeds are applied switched off (`docs/evidence/sel163/tools/seeds.py apply`). The 51 files are
run with no seed on, then with S13, S14, S15 and S16 on together. Then the recorder runs over the whole suite in the
`after` clone.

**Deviation from the plan, recorded as it happened.** The S13 to S16 group turned all 51 files red before the fix
as well as after. Each of the 51 makes its scaffold's own commits from pytest (`make_project`), so the seeded git
hooks (S13 to S15) run in a process that already has the tree. Of SEL-169's 22 seeds, only S16
(`stop_gate_command`) and S17 (`tool_gate_command`) are reached through a session's hook lines, so each was then
run alone in both clones. The first two runs are kept as they ended. The `after` clone is c469e6da.

## Part A

### Step 1: the failing test first

`tests/test_sel172_a_tests_child_imports_the_tree_under_test.py::test_a_dispatched_sessions_children_import_the_tree_under_test`
copies the tree (`seldon/`, `tests/`, `pyproject.toml` and the small data directories) to a scratch directory. It
adds one marker to the copy's `seldon/__init__.py`, which writes a line for each process that imports the copy. It
then runs one dispatcher scenario there in a child pytest. The assertion is that the **session's** children (those
carrying the session's `SELDON_SESSION_ID`) wrote the marker. The test's own commits do not count, because pytest
already has the tree. The copy is never the installed checkout, so the test means the same in the primary checkout,
where R38's scheduled run executes it.

There are three scenarios, one for each way the 51 start a session:

| scenario | target | session's children required |
|---|---|---|
| `write_stub_in_process` | `test_friction002_stop_hook_gate.py::...never_merged[passing]` | `hooks pre-commit`, `dispatch part-complete`, `dispatch stop-gate` |
| `shell_stub` | `test_dispatch_launch.py::test_a_clean_task_is_claimed_launched_and_finished` | `hooks pre-commit` |
| `supervisor` | `test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge` | `hooks pre-commit` |

**Red at the base (b2928f0a), before any fix: 3 failed.** For example, `write_stub_in_process` failed with
"children that did not import the tree under test: ['hooks pre-commit', 'dispatch part-complete', 'dispatch
stop-gate']; the session's children that did: []". **After the fix: green.**

### Step 2: one place, not 51 files

Three different stub programs launch the sessions: `dispatch_scaffold.STUB`, the shell stub of
`test_dispatch_launch`, and that of `test_dispatch_own_record`. A supervisor, a separate process started by
`supervisor_env`, launches sessions too. So a fix in one stub, or a monkeypatch of `session_env` in the pytest process,
would not cover every launch. What reaches every launch is the environment. The fix is two files and conftest's
wiring:

- `tests/sel172_child_tree/sitecustomize.py`, put first on `PYTHONPATH` by `tests/conftest.py` through
  `tests/sel172_sensor.py`. In every Python child it:
  - inserts the tree (`SELDON_TEST_TREE`) into `sys.path` just before site-packages. A release root, a `tmp_path`
    copy or a planted fake that the child's own path names first still wins.
  - puts itself back into any explicit `env=` mapping a child is started with (a `subprocess.Popen` audit hook). This
    is the reach recorder's own method (`seldon/core/gate_reach_hook/sitecustomize.py`, from factory's FAC-312). It
    keeps any other `sitecustomize` directory the process carries and runs the next one on `sys.path`, so the
    recorder's hook still loads.
- **The second cause** (`test_sel176`, found by this task's recording; see step 3). Its scratch project stands in
  for seldon's own checkout with a one-line `seldon/__init__.py`. Its git hooks run `python -m seldon` with the
  scratch project as cwd, which comes first on `sys.path`, so they found that package. Its missing submodules then
  came from the editable install. Lines 25 to 27 of `__editable___seldon_0_1_0_finder.py` resolve an immediate child
  of a mapped package from `MAPPING` (`/Users/brock/GitHub/seldon/seldon`), whatever `__path__` says. The stub is now
  `seldon/sel176_newer_release.py`; any file under `seldon/` is a package commit (`release.PACKAGE_PATHS`). Without an
  `__init__.py` the scratch directory is only a namespace portion, and the tree's regular package wins. The test's
  assertions are unchanged.

Production code is unchanged. `SESSION_STRIP` is right in production: there, the session's children should run the
installed code, which is the code the dispatcher runs. Only in a test do the two differ.

**What it costs:** 0.7 ms median per Python child start on a quiet machine, 2.2 ms under load
(`data/startup_cost.txt`, n=40 interleaved). SEL-169 counted 11,626 Python processes in a whole suite, so this is
about 8 to 26 s of process time per run.

### Step 3: the recorder, and the standing test

**Recorder (ADDENDUM 02 item 1).** The command was `python -m seldon.core.gate_reach record /tmp/sel172/rec/seldon
<out> --primary /Users/brock/GitHub/seldon`, in a `git clone --shared` of the branch under `/tmp`.

| recording | units | non-empty `primary_files` |
|---|---|---|
| SEL-169, before (321 files) | 321 | **51** |
| this task, first, c469e6da | 78 (stopped) | 78: `seldon/__init__.py` only, caused by my own sensor (below) |
| this task, 4547a801 | 325 | 2: `test_sel172_...` (my planted control) and `test_sel176_...` (second cause) |
| this task, the 2 re-recorded at cc689a17 | 325 | **0** |

- **The first recording was stopped and discarded.** My sensor found the installed checkout by importing it in a
  `-I` child, and coverage measured that child in every unit. It now uses `importlib.util.find_spec`, which runs no
  code.
- **On the 4547a801 row.** My planted control imported the real installed seldon. It now plants its own "installed"
  checkout under `tmp_path`.
- **The final count.** 323 units are from 4547a801 and the two re-recorded ones from cc689a17. Between those commits
  only those two test files and the sensor's submodule check changed. `primary_files` is coverage's measurement and
  does not depend on the sensor.
- **Data:** `data/primary_files_after.json` (every unit's row) and `data/reach_table_after.json.gz`.
- **Units that did not pass in that recording:** the five clone-only files of step 5, and
  `test_sel175_the_scheduled_run_re_records_the_reach_table.py`. Four more failed their first attempt and passed
  their retry (`test_sel040_interrupted_session_resumed`, `test_sel041_gate_call_sites` and both `test_sel054_*`).
  All five non-clone files passed when re-run together in the same clone (89 passed). The recording ran at a load
  average around 23 (another project's `pytest -n auto` was on the machine), so these were load flakes.

**The standing sensor (Part A step 3, ADDENDUM 01 "After it lands").**

- **Every session where the tree under test is not the installed checkout** (a worktree's or clone's gate): the hook
  adds a finder first on `sys.meta_path`. It writes a row for any `seldon` or `seldon.*` module that resolves into the
  installed checkout. At the end, the controller (`tests/sel172_sensor.py`, built like AD-036-R9's
  `tests/r9_shim.py`) prints the children and fails the session.
  - Shown working: the old form of `test_sel176`, run in this worktree, passed its 4 tests and failed the session,
    naming 200 child imports of the primary's `seldon hooks` code.
  - Controls in the test file: a child importing a planted installed checkout is named. So is a submodule taken from
    it behind a scratch package. A child, or a grandchild started with an explicit environment, is given the tree
    and not named.
- **In the primary checkout,** where R38's scheduled run executes the whole suite, the tree is the installed
  checkout, so no import can be told apart. The header says "child-tree sensor: off". There, the report is the
  standing test of step 1, which copies the tree. ADDENDUM 02 item 2: the scheduled recording in the primary
  (`state/reach_table.json.gz`) is not the sensor and is not cited as one.

**Known limits** (stated in the hook's docstring). It cannot see a child started with `-I`, `-E` or `-S`, a
non-Python child, or a child started with `env=None` from a process that took the hook out of its own `os.environ`.

### Step 4: what changed outcome once the 51 ran the branch's code

`data/experiment.md` has the per-file table and `data/runs.jsonl` the runs. `data/confirm.jsonl` has the re-runs
of each changed file with S16 alone and then with nothing on.

| seeds on | before (main's code in children) | after (branch's code) |
|---|---|---|
| none | 0 of 51 red | 0 of 51 red |
| S13 to S16 | 51 red | 51 red |
| S16 | 1 red (`test_friction002_stop_hook_gate`: its own direct hook calls) | 12 red |
| S17 | 51 red | 51 red |

- **11 files went from green to red under S16 once they ran the branch's code.** All 11 are green with nothing on.
  - Reproduced with S16 alone (7): `test_disp002_breaker`, `test_dispatch_parallel_held`,
    `test_sel040_interrupted_session_resumed`, `test_sel111_completion_reads_the_merged_launch`,
    `test_sel111_return_closes_at_merge`, `test_sel114_supervisor_lost` and `test_sel127_release_pass`.
  - Not reproduced alone (4, red only in the loaded `-n 6` run): `test_dispatch_notify`,
    `test_sel013r_answers_files_its_return`, `test_sel042_stopped_session_never_merges` and
    `test_sel066_part_a_filing_governed_commits_and_protected_paths`.
  - Their failures do not name `SEL169_SEED_S16`, because the seed raises in a grandchild (the Stop hook) and the test
    sees what follows from it (for example "DID NOT RAISE SupervisorDied" in `test_sel114_supervisor_lost`).
- **No file went from red to green** under any seed, so the fix hid no failure.
- **No test was passing only because it ran main's code.** With no seed on, all 51 are green after the fix as before
  it, and the whole suite on this branch is green (Checks).
- **SEL-169's other seeds:** S01 to S12, S18 to S25 and S13 to S15 alone were not run. None of the in-process,
  script, helper, constant or copied seeds is reached through a session's children. S13 to S15 and S17 are also
  reached by the test process itself, so their outcome cannot change.

The hypothesis is **not refuted.** Its numbers: 0 files importing from outside the tree (predicted 0), at least one
file green before and red after (11, 7 reproduced), and 0 files red before and green after.

### Step 5: the five files that fail in a clone (ADDENDUM 02 item 3)

None has this task's cause, so all are left for their own task. Each was run in a `/tmp` clone of this branch.

- **`test_go`, `test_qc_chart`, `test_sel114_promotion`: the clone has no `refs/seldon/events`.** These read the
  repository's own event store, which is `common_dir`-placed since AD-040, and a plain clone does not fetch that ref
  (`StoreMissing`). After `git fetch origin 'refs/seldon/*:refs/seldon/*'` in the clone, all 53 of their tests pass.
  The fix belongs to whatever makes measurement clones (`docs/evidence/sel163/tools/make_clone.py`, and SEL-175's
  recorder clone if it is a plain clone): fetch the ref.
- **`test_sel063_part_b`: it depends on where the checkout sits.**
  - It compares sibling repositories by resolved path. In the clone, `../factory` and `../squiddy` are symlinks to
    the real ones, so `/private/tmp/sel172/rec/factory` is not `/Users/brock/GitHub/factory`.
  - Its scratch-directory guard refuses `/tmp` because `/tmp` is a temporary directory.
- **`test_dispatch_first_article::test_plant_a_first_article_pass_continues_the_loop`: a timing race.** It also
  fails in this worktree, 3 of 3 at a load average around 6, and at the base commit in a clone. So it is not caused
  by this branch, and it is not about clones as such.
  - The test inspects once, after `time.sleep(0.3)`. If the session thread has not written `first_article` by then,
    nothing answers it, and the session's three 0.5 s polls end in `first_article_unanswered`.
  - With the inspection moved to 1.0 s, the pass is written and the loop continues (exit 0).
  - This is Luo et al. 2014's "async wait". The fix is to inspect until the record appears, within a ceiling, as
    SEL-049 did for the stub's rendezvous. It passes in the primary's gate, so the session thread is fast enough
    there.

## Checks

- **The task's acceptance check:** `python -m pytest tests/test_sel172_a_tests_child_imports_the_tree_under_test.py
  -q -p no:cacheprovider`, run in this worktree with credentials and the tree on `PYTHONPATH`, as the gate runs:
  8 passed in 92 s, exit 0.
- **The gate's command** (`seldon.yaml: dispatch.gate_command`, `-n 6`) in this worktree at cc689a17 plus the
  evidence: **5,559 passed, 8 skipped in 2,416 s, exit 0.** The sensor was on ("SEL-172 child-tree sensor: on
  (installed seldon /Users/brock/GitHub/seldon, tree .../worktrees/snappy-pondering-ripple)"), and no child was
  named.
- `python -m pyflakes` on every new or changed file: clean. The two warnings `tests/conftest.py` already had on main
  are unchanged.

## Spend

No tool made a model call (0 tokens). Wall time on the machine, at a load average of 6 to 25:

- the experiment, 8 runs of the 51 files plus the confirm re-runs (about 5 hours);
- the recorder, about 4 hours across its runs;
- the whole suite.

## Open items (not filed here)

1. **Measurement clones need `refs/seldon/events`** for `test_go`, `test_qc_chart` and `test_sel114_promotion` (step 5).
2. **`test_dispatch_first_article`'s one-shot inspection** races the session thread (step 5).
3. **`test_sel063_part_b`'s location dependence** (step 5).
