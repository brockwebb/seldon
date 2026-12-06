# RESULT: SEL-156, the replay check's no-leftover test counts only its own process's scratch databases

**Done.** `test_replay_check_leaves_no_scratch_database_behind` now counts only scratch databases whose
`SCRATCH_RE` pid group is `os.getpid()`. A concurrent replay from another xdist worker or another session no longer
turns it red. The red was reproduced on purpose before the fix: a planted `seldon-replaycheck-p57770-0948bfeb`, owned
by the parent pid, failed the old assertion, which is the failure SEL-136 and SEL-142 saw. After the fix it passes
with that database present. A second new test confirms the narrowed check still catches this process's own leak.

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-06_SEL-156_the_replay_check_s_no_leftover_test_counts_only_its_own_process_s_scra.md`. There were no addenda.
**Recall used:** none. The task file already named the fix from SEL-136's RESULT. The hits were not needed to change
the approach.
**Spend:** 67,147 tokens at `part_complete` Part A (est. 0.25M), wall 2,278 s.

## Part A

1. **Read.** `seldon/core/replay_check.py`: `SCRATCH_RE` captures the pid in group 1. `scratch_database_name(pid=)`
   embeds it. `replay_check` sweeps stale scratch databases only when their pid is dead (`stale_scratch_databases`).
   For that reason the planted foreign database uses `os.getppid()`, a live pid that is not this process, so the
   sweep leaves it alone the way it would leave a real concurrent run's database.
2. **Red first.** I added `test_no_leftover_check_ignores_another_process_scratch_database` and a test helper,
   `_own_scratch_leftovers`, that at first kept the old body (every `is_scratch_database` name). Result: `1 failed`
   on `'seldon-replaycheck-p57770-0948bfeb'`. The planted database is dropped in the test's `finally`.
3. **Narrowed.** The helper now keeps a name only when `SCRATCH_RE.match(name).group(1) == os.getpid()`. It uses the
   module's own pattern and adds no second one, because the module has no pid-reading helper. The original test uses
   the helper.
4. **Both directions.** With the foreign database present, the tests passed: `3 passed` (the original plus the two
   new tests). `test_no_leftover_check_still_catches_this_process_leak` replaces the module's
   `drop_scratch_database` with a recorder, which simulates the skipped drop. It asserts that the narrowed check
   returns exactly the leaked name, then drops that name in `finally`. In a separate run, two whole-file pytest
   processes ran concurrently against the same server, and each passed 47 of 47.
5. **Evidence:** `docs/evidence/replay_check_own_scratch/runs.md`.

`seldon/core/replay_check.py` is not changed. No test drops or touches another process's scratch database. The only
databases dropped are the one the foreign test planted itself and the one the leak test leaked itself.

## Checks

- `python -m pytest tests/test_replay_check.py -q`: 47 passed (twice, concurrently).
- `test -f docs/evidence/replay_check_own_scratch/runs.md`: passes.
- `python -m pyflakes tests/test_replay_check.py`: clean.
- Full suite on `cbb45e9b` (`PYTHONPATH=<worktree> python -m dotenv -f $SELDON_PRIMARY_CHECKOUT/.env run -- python
  -m pytest tests/ -q -n auto`): **5475 passed, 8 skipped in 1888.89 s, EXIT=0**.

## Not done

- The full gate ran as plain pytest with `-n auto`, not as `seldon gate run --full`. The dispatcher re-runs its gate
  before it merges.
