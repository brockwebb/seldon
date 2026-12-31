# SEL-387: two tests that fail by chance on main no longer do: a fixture repository is never repacked, and two tests share no session id

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-30. **Authored by:** factory OODA-679 (the coordinator's check-in; F-044, DN-003), change 2, from seldon's red scheduled run `41fd5fdd` (run id `20261230T222429Z-8485ab2c`, commit `29b9f1bd`) and Issue `83aa2288`.
**Governing:** AD-034-R39 (a red scheduled gate closes merges that can change a test until a fix passes); AD-034-R81 (a stop reaches every process that carries the session's id, wherever it runs).
**Prior art:** internal: SEL-364 (`own_processes.Watch`, which finds a session's processes by id over the whole machine), SEL-283 (each test gets its own scratch home), SEL-380 and SEL-385 (red main repaired forward). External: `git help maintenance` of git 2.54.0 on this machine, `maintenance.geometric-repack.auto` (default 100 loose objects) and `maintenance.auto`. Flaky tests as a field (tests that depend on each other or on what runs beside them): seldon's own reading, `docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md` line 97 (Luo et al., FSE 2014); nothing new was looked up.
**Failure class:** test:seldon:tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py | seen before: 1 (seldon:) | cause: two faults in the tests' own fixtures, each red by chance: tests of one file run at once under the one session id `child-290`, so the stop one test makes ends the other's process; and git repacks a fixture's repository by itself after a commit, so the loose object a test removes is no longer a file (record: tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py:87) | change: removes the cause | sfv: none (two test fixtures that are not isolated)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own gate).
**Model:** primary
**Spend:** est. 200k tokens. A reading, not a stop. Basis: judgment: SEL-385's 150k estimate for one line, with two causes and two small tests here.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** tests/dispatch_scaffold.py, tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py, tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py, tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py
**Premises:**
- premise: the sel290 tests share one literal session id on main | check: grep -q '"child-290"' tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

The scheduled whole run on main `29b9f1bd` ended red at 2026-12-30T23:31:07Z on two tests in two files. No recent merge brought either in. Both fail by chance, so a later green run does not mean they are repaired. The gate records charge 18 changes with letting them through; none of those is shown to be the cause.

**The session ended with -15** (`test_a_session_outlives_an_inspection_that_cannot_be_recorded[holder]`). At that moment another worker ran `test_a_reap_a_later_tick_returns_still_ends_the_session[record_fails]` from the same file. Both start their process under the session id `child-290`. Since SEL-364 a stop looks for that id in the environment of every process on the machine, so the second test's stop ended the first test's process. A real session's id is unique, so no real session is at risk from this.

**The loose object was not there** (`test_f04_an_object_git_lacks_makes_the_answer_unknown[its_parents_tree]`). After a commit git may tidy the repository by itself. It guesses the number of loose objects from the folder `objects/17`: here two objects in it were enough to pack everything and remove the loose files. The test then cannot delete its object. Object names change with the commit's time, so it happens now and then.

OODA-679 reproduced both in a scratch clone of main `35c366d1`:

| run | result |
|---|---|
| the holder, supervisor and lane tests in a loop beside the two reap tests | 2 failures with `EXIT=-15` in 15 tests |
| the same two loops, each `_run` with its own id | 0 failures in 12 tests |
| the four `object_git_lacks` tests with git made to repack every time | 4 of 4 fail |
| the same, with `maintenance.auto` false in the fixture's repository | 4 of 4 pass |

## Part A: isolate both

1. See each fault first. Git: run the four `object_git_lacks` tests with `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=maintenance.geometric-repack.auto GIT_CONFIG_VALUE_0=-1` in the environment. Session id: run the two sel290 groups named in the table in two loops at once.
2. In `tests/dispatch_scaffold.py` `build_project`, set `maintenance.auto` to `false` in the project's own git config straight after `git init`, before its first commit, and in the bare origin's before the first push. The same function builds the template that `_copy_template` copies, which also removes a loose object by its path.
3. In `tests/test_sel290_...py`, give each `S._run` call an id of its own (`child-290-<uuid4>`). Do the same for `child-r17` in `tests/test_review017_...py`: its tests stop by id too, and there one test's stop could end the other's process and hide a failure.
4. Search `tests/` for any other fixed id under which a test both starts a real process and stops by id. Repair what you find in the files above; name any in another file in the RESULT and change nothing there.
5. In `tests/test_sel356_...py`, add a test that holds the git half: with the forced repack of step 1 set in the test's environment, a commit in a `make_project` repository leaves its objects loose. It must fail without step 2.
6. Run both reproductions of step 1 again, and the acceptance commands.

Leave Issue `83aa2288` to the dispatcher. Do not change `seldon/core/own_processes.py`: finding processes by id over the whole machine is what AD-034-R81 asks for. Do not make either test retry or skip. Do not redrive SEL-374: seldon gates it again when main is green. Do not run the whole suite.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py -q -p no:cacheprovider` passes.
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py tests/test_dispatch_serial_transcript.py -q -p no:cacheprovider` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.
