# Filing from factory: seldon's session fixture deletes its own pytest basetemp before exit and so unlocks another session's

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-03
**Reporter:** factory FAC-230 (from OODA-235's merge block `regate_red`, gate_run `2e6867de`). Evidence in factory:
`docs/evidence/fac230/cause.md`, `docs/evidence/fac230/reproduce.py`, `docs/evidence/fac230/reproduction.txt`.

## What was experienced

- OODA-235's merge gate (factory's full suite, 2026-12-03 22:09:57Z to 22:15:19Z) lost its basetemp
  `$TMPDIR/pytest-of-brock/pytest-5982` part-way through, and 802 tests errored in `tmp_path` setup with
  `FileNotFoundError` on that path. The branch changed one `cc_tasks/` file. The same files pass alone on main.
- The mechanism, reproduced under a private `PYTEST_DEBUG_TEMPROOT` with pytest 9.0.2:
  1. `tests/pytest_basetemp.py:25-30` (`_basetemp_removed_at_session_end`, imported by `tests/conftest.py:54`)
     removes the session's own numbered basetemp `pytest-N` at session teardown. The process is still alive.
  2. Another session with pytest's defaults creates its basetemp in that window. `make_numbered_dir` takes max+1
     of what exists, which is N again, and writes its `.lock` at `pytest-N/.lock`.
  3. The first session exits. pytest's `atexit` lock removal (`_pytest/pathlib.py` `cleanup_on_exit`, lines
     269-277) unlinks `pytest-N/.lock`, which is now the second session's lock.
  4. `ensure_deletable` treats an unlocked numbered directory as deletable. The next session to exit after three
     newer numbers exist removes the second session's live basetemp (`cleanup_numbered_dir`).
- Synchronised, this reproduces every time with the gate's exact error. Unsynchronised (short self-removing
  sessions beside staggered default sessions for 40 s), 17 of 40 and 14 of 40 victims lost their basetemp. The
  controls were sessions under `tmp_path_retention_policy = "none"` and default-only sessions, with 0 of 39 and 0 of
  36 victims lost.
- In the window, seldon SEL-120's Stop gate (`stop_gate` `b884dedd`, 22:11:26Z to 22:15:29Z, non-xdist, this
  fixture loaded) was one such session. Which process's exit took the gate's lock is not in any record.
- Factory's side is fixed by FAC-230: factory's sessions now take a private `tempfile.mkdtemp` root outside
  `pytest-of-<user>/`. The fixture still puts at risk every other default-retention session on the machine, including
  seldon's own non-xdist runs and squiddy's (squiddy has the same fixture; filed there too).

## The question

The SQ-010 ADDENDUM 02 D3.3 fixture's docstring rules out `tmp_path_retention_policy = "none"` because that option
deletes other sessions' basetemps. Removing a numbered basetemp before the process exits has the same effect
through number reuse. Should seldon's sessions take a basetemp outside the shared numbered root, as factory's
`tests/conftest.py` now does (FAC-230)? Should the fixture stop removing the directory, or remove it only after the
lock is gone, and how?

This report records what was seen and reproduced. It proposes no fix beyond the question.
