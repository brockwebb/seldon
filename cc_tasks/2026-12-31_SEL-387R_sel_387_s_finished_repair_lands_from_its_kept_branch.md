# SEL-387R: SEL-387's finished repair lands from its kept branch, main's copy of the one file both changed is kept, and the andon test gets a session id of its own

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-31. **Authored by:** factory OODA-680 (the coordinator's check-in; F-044, DN-003), from SEL-387's merge block of 2026-12-31T01:01:03Z and its RESULT on the kept branch.
**Lands:** a21fdcf8
**Governing:** AD-034 ADDENDUM 30 (a task that lands a kept branch launches first); AD-034-R81 (a stop reaches every process that carries the session's id, wherever it runs); AD-037-R31 (a branch carries replayed commits, never a merge commit).
**Prior art:** internal: SEL-387's own RESULT and measurements, on its kept branch; SEL-383, which made the same repair in one of the files (commit `18551439`). Nothing new is designed.
**Failure class:** test:seldon:tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py | seen before: 2 (seldon:, seldon:SEL-387) | cause: two faults in the tests' own fixtures: tests that start a real process under one shared session id can end each other's, and git repacks a fixture's repository by itself, so a loose object a test removes is no longer a file (record: cc_tasks/2026-12-31_SEL-387_two_tests_that_fail_by_chance_on_main_no_longer_do_a_fixture_repositor.md:8) | change: removes the cause | sfv: none (test fixtures that are not isolated)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own gate).
**Model:** primary
**Spend:** est. 150k tokens. A reading, not a stop. Basis: judgment: SEL-387 did the work in 126,025; this replays one commit and changes one line.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** tests/dispatch_scaffold.py, tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py, tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py, tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py, tests/test_dispatch_andon.py
**Premises:**
- premise: SEL-387's kept commit is in this repository | check: git cat-file -e 5b5ca0e46d1aad983cf3968fdad90330dc96c018

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

SEL-387 repaired two tests that fail by chance on main, and passed its Stop gate. While it ran, SEL-383 merged the same repair to one of its files, `tests/test_sel290_...py`, so SEL-387's merge stopped with `rebase_conflict` on that file. The other half, git repacking a fixture's repository, is not on main, so main can still turn red by chance.

SEL-387 cannot be redriven: its premise asks for the literal `"child-290"` on main, and SEL-383 removed it.

The two versions of the conflicting file do the same thing. Each gives every session an id of its own from a helper named `_child`; only the helper's docstring differs.

## Part A: land it

1. Cherry-pick `5b5ca0e4` (branch `worktree-temporal-plotting-newell`) onto this branch. In the conflict in `tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py`, keep main's version of the whole file. A trial merge with main `18551439` conflicted in that file only.
2. In `tests/test_dispatch_andon.py`, `test_the_holder_reaps_its_own_session_group_when_the_inspector_says_so` starts a real process under the id `child-1` and stops by that id. Three other files start one under the same id: `test_sel115_network_gate.py`, `test_sel135_landed_sweep_and_finish_path.py` and `test_sel204_a_part_reading_counts_what_is_recorded_and_is_taken_for_every_launch.py`. Give the andon test's `_run` call an id of its own, `child-andon-<uuid4>`. That test sets `SELDON_SESSION_ID` to `child-1` elsewhere in the file for another purpose; leave that. SEL-387 found this by reading and has not seen it fail, so the RESULT says so too.
3. See the git half still hold after the replay: `test_git_never_packs_a_fixtures_repository_by_itself` passes, and fails with the setting in `tests/dispatch_scaffold.py` taken out.
4. Run the acceptance commands, side by side where the machine's load allows it. The second takes about 6 minutes in one of its files.

Do not change `seldon/core/own_processes.py`. Do not make a test retry or skip. Do not edit SEL-387's task file; its RESULT comes in with the commit as it is. Leave Issue `83aa2288` and SEL-374 to the dispatcher. Do not run the whole suite.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py tests/test_dispatch_andon.py -q -p no:cacheprovider` passes.
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py tests/test_dispatch_serial_transcript.py -q -p no:cacheprovider` passes.
- `check: grep -q "maintenance.auto" tests/dispatch_scaffold.py` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.
