# RESULT: SEL-166, a seldon test session takes a private basetemp outside pytest's shared numbered root and removes only that

**Done.** `tests/pytest_basetemp.py` is now a plugin, not an imported session fixture. When no `--basetemp` is given,
the controller sets `--basetemp` in a tryfirst `pytest_configure`. The value is `<temproot>/seldon-pytest-XXXX/basetemp`,
with the root made by `tempfile.mkdtemp`. xdist workers are skipped (`workerinput`). `pytest_unconfigure` removes
that root whole, but only if the plugin chose it. A `--basetemp` the user gave is kept. A session that loads the plugin
makes nothing under `pytest-of-<user>`, so it can no longer free a number that another session reuses, and it can no
longer unlink that session's `.lock` at exit. I added one thing the task did not name; it follows factory FAC-230.
Each root carries `owner.pid`, and the next session's start prunes roots whose owner has exited. Without that, every
session that was killed would leak its root permanently. This session saw it happen (step 5).

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-06_SEL-166_filing_cdeb2ec7_is_answered_a_seldon_test_session_takes_a_private_basetemp_and_removes_only_that.md`. It has no addenda.
**Recall used:** none. I read the hits (SEL-158, SQ-010, SEL-091, SEL-043, R-254, AD-038-R40, AD-038-R44, R-253) by their titles and reasons. The design came from the task's prior art, factory `tests/conftest.py` (FAC-230), which I adopted with the two departures given in step 2.
**Spend:** 89,553 tokens at `part_complete` Part A (est. 0.25M), wall 2,513.4 s. Most of the wall time was the test runs, including one 10-minute tool timeout (step 5).

**Failure class:** kind:gate_red:basetemp_lost | seen before: 1 (factory OODA-235 regate, gate_run `2e6867de`) | cause: the session fixture removed its own numbered `pytest-N` while the process was alive; another session reused N and this session's atexit unlinked that session's `.lock` (record: the red in step 1, reproduced deterministically here) | change: removes the cause

## Part A

1. **Test first, red.** I wrote `tests/test_sel166_private_basetemp.py` in the style of
   `tests/test_pytest_tmp_retention.py`: toy suites run in subprocesses under a private `PYTEST_DEBUG_TEMPROOT`. I ran it
   against the old fixture, with only the `PRIVATE_ROOT_PREFIX` constant added: **3 failed, 1 passed**.
   - No-basetemp session: its tmp_path was `root/pytest-of-brock/pytest-0/test_one0`, inside the shared root.
   - Neighbour session: `AssertionError: the plugin session's exit unlinked the default session's .lock`. This is
     factory's mechanism. It is made deterministic with signal files: session A (with the plugin) finishes its tests and
     holds in `pytest_unconfigure`; a default session B then starts and takes `pytest-0`, which A had just freed; A then
     exits, and B's `.lock` is gone.
   - `-n 2`: the workers' directories were `root/pytest-of-brock/pytest-0/popen-gw0/…`.
   - The explicit-`--basetemp` test passed, as expected: an explicit basetemp was already kept.

   xdist 3.8 names worker directories `popen-gw<N>`, not `gw<N>`; the test accepts both.
2. **The plugin** (`tests/pytest_basetemp.py`). It is FAC-230's shape: the root comes from `mkdtemp`, and pytest's
   basetemp is `<root>/basetemp`. A subdirectory is needed because pytest removes and re-makes a given basetemp that
   already exists, and the unique mkdtemp name has to stay ours. There are two departures from factory, both recorded
   in the docstring:
   - The root is placed where pytest would put `pytest-of-<user>`, that is `PYTEST_DEBUG_TEMPROOT` or
     `tempfile.gettempdir()`, so the existing isolation of toy suites still holds.
   - The root is removed whether the session passed or failed. Seldon's behaviour since SQ-010 D3.3 is to remove the
     basetemp passed or failed, so no failed-session roots are kept.

   Removal runs in `pytest_unconfigure` (trylast), after pytest's own `pytest_sessionfinish` has read the basetemp.
   It is a hook, not a session fixture, because the xdist controller runs no fixtures. There is no `ignore_errors`.
3. **Registration and docstring.** `tests/conftest.py` registers the module with `pytest_plugins = ["tests.pytest_basetemp"]`,
   in place of the old fixture import. The docstring now gives the reason, cites filing cdeb2ec7, FAC-230 and factory's
   `cause.md`/`reproduce.py`, and keeps the account of why `tmp_path_retention_policy = "none"` is unsafe. That policy is
   not set.
   `tests/test_pytest_tmp_retention.py::test_a_session_leaves_no_basetemp_passed_or_failed` used to check that
   `pytest-of-*` existed, to make its emptiness check non-vacuous. That check is now inverted: there must be no
   `pytest-of-*`, and nothing may be left in the temp root. The new test's first case proves the session really ran
   under a private root, using its recorded tmp_path.
4. **Acceptance:** `pytest tests/test_sel166_private_basetemp.py tests/test_pytest_tmp_retention.py -q`: **7 passed**
   (18 s; this includes the prune test from step 5).
5. **A killed session's root (added).** My first run of the slice in step 6 was in the foreground and the 10-minute
   tool timeout killed it. That SIGTERM'd both pytest sessions, so no `pytest_unconfigure` ran, and two roots were left
   in `$TMPDIR`: `seldon-pytest-jzu74nlv` (the xdist run, with `popen-gw0..5`) and `seldon-pytest-9i4pw1l7` (the serial
   run). Before this change, pytest's numbered retention would eventually have pruned such leftovers; a private root is
   never pruned by it. This is the disk bound D3.3 exists for, and gate timeouts and stall kills do kill sessions. So
   I adopted FAC-230's owner file: the controller writes its pid to `owner.pid`, and the next controller's start
   removes every `seldon-pytest-*` root whose owner has exited.
   - A root with no owner file, or an unreadable one, counts as alive and is kept. A recycled pid also reads as alive,
     which only delays the prune.
   - A `FileNotFoundError` from a concurrent prune is the outcome wanted, and is passed over.

   The test went red first (on `OWNER_FILE`), then green: a dead owner's root is pruned, and a live owner's root and an
   unstamped root are kept. I removed the two leftover roots by hand. They were this session's own, identified by
   their mtimes and contents, they were outside `pytest-of-<user>`, and they had no owner file, so the prune would
   have kept them.
6. **Suite runs.** I did not run the full suite in this session. The constitution's §5 ("Do not run the whole suite in
   a session: the merge gate selects and runs the tests for the change") overrides step 4's request for it.
   `seldon gate plan` already selects the full gate for this branch (`also full: conftest: tests/conftest.py`), which
   is `-n 6` under xdist, so the gate's `gate_run` record is the full xdist run. In its place I ran the gate command's
   exact form, launched detached and polled to EXIT, on the files most exposed to the change: those that start pytest
   sessions or use `tmp_path_factory` (`test_cc_register_commits`, `_note`, `test_neo4j_fixture_gate`,
   `test_no_live_model_calls`, `test_sel071/076/107_part_a`, `test_sel091_…`, `test_sel094_gate_records`,
   `test_sel172_…`, `test_station001_…`), plus the two basetemp test files:
   - **xdist** (`-n 6`, 13 files): **351 passed in 225.66 s, EXIT=0**.
   - **serial run** (no `-n`; `test_cc_register_commits.py` with the two basetemp files): **13 passed in 66.40 s, EXIT=0**.
   - Afterwards: no `seldon-pytest-*` root left in `$TMPDIR`.

## Not done, by the task

Nothing under `$TMPDIR/pytest-of-<user>` was removed by hand, and no process was signalled. Squiddy's copy of the
fixture was not changed. No `for_operator` item was written.

## For factory

Filing `cdeb2ec7` is answered by this change once it merges. Its two questions: yes, a seldon test session now takes
its basetemp outside the shared numbered root (`<temproot>/seldon-pytest-*/basetemp`, `tests/pytest_basetemp.py`),
and it removes only that private root, never anything under `pytest-of-<user>`.

1. Record the filing as answered by seldon SEL-166, citing this RESULT.
2. Nothing else is asked. Seldon adopted FAC-230's owner-file prune of killed sessions' roots as well; factory already
   has it. Squiddy's copy of the old fixture is unchanged here, because factory filed that one with squiddy.
