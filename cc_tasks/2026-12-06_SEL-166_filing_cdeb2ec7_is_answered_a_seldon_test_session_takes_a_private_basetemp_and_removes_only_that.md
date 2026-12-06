# SEL-166: filing cdeb2ec7 is answered: a seldon test session takes a private basetemp outside pytest's shared numbered root and removes only that

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-06. **Authored by:** SEL-152 (seldon's rulings on ten waiting filings), ruling on filing `cdeb2ec7`.
**Answers:** seldon:2026-12-03_filing_from_factory_the_session_fixture_that_deletes_its_own_pytest_basetemp_unlocks_another_sessions
**Filing answered:** `cdeb2ec7`, `cc_tasks/2026-12-03_filing_from_factory_the_session_fixture_that_deletes_its_own_pytest_basetemp_unlocks_another_sessions.md`.
**Governing:** SQ-010 ADDENDUM 02 D3.3 (a session removes its own basetemp; disk bound); the ruling in `docs/evidence/filing_rulings_2026_12_05/rulings.md`, filing 6. It answers the filing's two questions. Yes, seldon's sessions take a basetemp outside the shared numbered root, and the fixture removes only that private root, never anything under `pytest-of-<user>`.
**Prior art:** factory FAC-230 (the same change, made in factory's `tests/conftest.py`), adopted. pytest's documentation of `--basetemp` (an explicit basetemp is used as given and emptied at start) and of `tmp_path_retention_policy` and `make_numbered_dir_with_cleanup` (`_pytest/pathlib.py`), whose number reuse and atexit lock removal are the mechanism factory reproduced (`factory:docs/evidence/fac230/reproduce.py`). pytest-xdist gives each worker a subdirectory of the controller's explicit basetemp.
**Failure class:** kind:gate_red:basetemp_lost | seen before: 1 (factory OODA-235 regate, 802 errors, gate_run `2e6867de`) | cause: removing a numbered `pytest-N` before the process exits lets another session reuse N, and this session's atexit then unlinks that session's lock (record: tests/pytest_basetemp.py:30; factory docs/evidence/fac230/cause.md) | change: removes the cause
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.25M tokens. Basis: fourteen SEL RESULTs of 2026-12-04 and 05 record 75k to 306k actual; the build reference class has median 226k and 80th percentile 351k. This is one fixture and one configure hook, with a test that runs toy pytest sessions, plus the full suite under xdist and serially.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** tests/pytest_basetemp.py, tests/conftest.py, tests/test_pytest_tmp_retention.py, tests/test_sel166_private_basetemp.py

## Why

`tests/pytest_basetemp.py` removes the session's own `pytest-N` at teardown while the process is still alive.
Factory reproduced what follows:
- another session takes N again;
- this session's atexit unlinks that session's `.lock`;
- a later cleanup deletes a live basetemp.

17 of 40 and 14 of 40 victims lost their basetemp, against 0 in the controls. OODA-235's merge gate lost 802 tests to
it. Every default-retention pytest session on the machine is exposed, in every repository.

## Part A: a private root, removed whole

1. Write the test first (`tests/test_sel166_private_basetemp.py`) and see it fail, in the style of
   `tests/test_pytest_tmp_retention.py` (toy suites under a private `PYTEST_DEBUG_TEMPROOT`).
   - Assert that a session loading the plugin with no `--basetemp` creates nothing under `pytest-of-<user>`, and that
     its private root is gone after it exits.
   - Assert that a session with an explicit `--basetemp` keeps it.
   - Assert that a default-retention session running beside it keeps its basetemp and its `.lock` (factory's
     synchronised sequence, made deterministic).
   - Assert the same under `-n 2`: each worker's directory sits under the private root.
2. In the plugin, when `config.option.basetemp` is None, set it in `pytest_configure` (on the controller, not on an
   xdist worker) to a fresh `tempfile.mkdtemp(prefix="seldon-pytest-")`. Remember that the plugin chose it. At session
   end on the controller, remove that root only if the plugin chose it. A basetemp the user gave stays theirs, as
   today.
3. Update the module docstring with the reason, citing this filing and FAC-230, and keep its account of why `"none"`
   retention is unsafe.
4. Run the full suite with xdist and one serial file run, and record both in the RESULT.

Acceptance:
- `check: pytest tests/test_sel166_private_basetemp.py tests/test_pytest_tmp_retention.py -q` passes.

## What NOT to do

- Remove nothing under `$TMPDIR/pytest-of-<user>` by hand, and signal no process.
- Do not set `tmp_path_retention_policy = "none"`.
- Do not change squiddy's copy of the fixture. It is squiddy's, and factory filed it there.
- Write no `for_operator` item.
