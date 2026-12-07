# RESULT: SEL-172, every child process a test starts imports the tree under test, so the gate tests the branch and not main

**Date:** 2026-12-07. **Task:** `cc_tasks/2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main.md`
and its ADDENDUM 01 (hypothesis, experiment, monitoring) and ADDENDUM 02 (packaged recorder in a clone, five
clone-only files, 322 files).
**Evidence:** `docs/evidence/sel172/` (its `README.md` lists every tool, input and output).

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
