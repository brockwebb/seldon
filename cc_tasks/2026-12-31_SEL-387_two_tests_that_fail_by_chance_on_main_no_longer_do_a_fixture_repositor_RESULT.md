# RESULT: SEL-387, both tests that failed by chance on main are repaired at their cause

**The object that was not there.** Git no longer packs a fixture's repository by itself. `build_project` turns git's own upkeep off in the
project and in its bare origin, and every copy of the template takes that setting along.
**The session that ended with -15.** Each `S._run` call in the sel290 and review017 tests now has a session id of its own, so one test's stop
cannot reach another test's process.
**One more test file has the second fault, and I did not change it:** `tests/test_dispatch_andon.py` (below).

Recall used: seldon:2026-12-28_SEL-364_a_session_s_end_names_the_runs_it_leaves_and_one_command_stops_a_sessi_RESULT, seldon:AD-034-R81
**Failure class:** test:seldon:tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py | seen before: 1 (seldon:) | cause: as filed; both faults reproduced before the change | change: removes the cause | sfv: none
**Addenda to the task:** none. **Date:** 2026-12-30.

## Before and after

| run | before | after |
|---|---|---|
| the four `object_git_lacks` tests, git made to repack every time | 4 of 4 fail | 4 of 4 pass |
| the holder, supervisor and lane tests, six rounds beside the two reap tests | 6 failures in 18 tests, each `EXIT=-15` | 0 failures in 18 tests |

The second row is chance under load, so 0 of 18 alone is not proof. What rules the fault out is that no two of these sessions share an id.

## The test that holds the git half

`test_git_never_packs_a_fixtures_repository_by_itself`, in the sel356 file. It fails without the setting in the project, and fails again with
the project's setting but not the origin's.

**A departure from the task's words:** it forces the repack through a git config file (`GIT_CONFIG_GLOBAL`), not `GIT_CONFIG_COUNT`. Git
does not hand the latter to the receiving side of a push (a hook there saw it empty), so the origin would have gone unchecked. The file also
makes git pack in the foreground, so that the pack is there when the test looks.

No test holds the session-id half: two tests under one id again would fail only by chance, as before.

## The other fixed id (step 4)

`tests/test_dispatch_andon.py:78` starts a real process under the id `child-1` and stops by that id. Three other files start a real process
through `_run` under the same id: `test_sel115_network_gate.py`, `test_sel135_landed_sweep_and_finish_path.py` and
`test_sel204_a_part_reading_counts_what_is_recorded_and_is_taken_for_every_launch.py`. If the andon test's stop runs while one of theirs
lives, theirs ends with -15. I found this by reading and have not seen it happen. The repair is one line in the andon test: an id of its own.

The other tests that stop by id use one made per test, or the dispatcher's own.

## Checks

Both acceptance sets pass: 72 tests in the first, 12 in the second. The second was run as two commands, one per file, because my first run
of it was cut off by a 10-minute tool limit with the machine at load 75. Alone on the serial transcript file it took 6 minutes.

Also passed: the tests that compare a copied project with a built one, and the cut-over tests (26). The whole suite was not run, as the task
says. Issue `83aa2288` is left to the dispatcher. Its text still names an earlier red run on `tests/test_sel081_store_lock_and_reconcile.py`,
which this task did not look at.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
