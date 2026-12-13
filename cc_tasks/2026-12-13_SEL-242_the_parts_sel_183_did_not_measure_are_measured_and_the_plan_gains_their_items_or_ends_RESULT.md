# RESULT: SEL-242, two candidates hold a saving above the 10 s bound and are added as W14 and W15; release and the check-in are refuted

**First line in full:** two candidates are above the bound. W14 is `hooks.ensure_installed`: about 220 gate
test-seconds (163 to 970 at the per-file extremes), 0.249 s a pass, and 11.45 s alone in `test_dispatch_launch.py`
by itself. W15 is the `git status` that the seven branch-only `tree_state` sites discard: about 147 gate test-seconds
(88 to 280), 3.21 s alone in that file. Three candidates are refuted:
- release and promotion as a rule seam: 8.24 s alone at the widest reading;
- the release step inside a pass: its 25 ms moves to the next `config_path`, about 0.002 s a pass saved;
- the check-in's stand-in-able time: 5 to 6 s alone.

The plan has not ended.

**Date:** 2026-12-13. **Task:** `cc_tasks/2026-12-13_SEL-242_the_parts_sel_183_did_not_measure_are_measured_and_the_plan_gains_their_items_or_ends.md`
(task 98a44881, no addenda). **Governing:** AD-041 R7, R8; the plan
`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`.
**Evidence:** `docs/evidence/unmeasured_seams_release_checkin/`. `prediction.md` holds the table and the verdicts.
The rest are data and tools:
- `files_by_import.md` and `list_files.py`: step 2's files, found by import;
- `base_runs/`, `run_alone.sh` and `alone_means.*`: step 3's runs, three alone runs of each costliest file;
- `measure_plugin.py`, `summarise.py`, `launch_split.*`, `stub_launch_split.*`, `sweep_split.*`, `tree_state_split.*`,
  `stub_launch_cprofile.txt` and `stub_launch_callees.txt`: step 4's split by stage;
- `reach_shares.txt`: selection shares from reach table 58abef3e7b1f;
- `candidates.py` and `candidates.md`: step 5's arithmetic, reproducible from the data above.

## What was measured

- **Step 2.** The JUnit is the scheduled whole-suite gate on main, `logs/dispatch/scheduled.gate.20261212T234622Z-4c994ffe.p53944.junit.xml`
  (2026-12-12T23:46Z, 6,095 tests, 10,972 test-seconds). Found by import:
  - release and promotion: 8 files, 306 s;
  - the check-in (`seldon.core.stations`): 75 files, 3,235 s. The import is wide because the event names live
    there;
  - `ensure_installed`: 3 files, 174 s. Its reach is 78 files and 6,481 s.
- **Step 3.** Each costliest file ran alone three times, with the load recorded:
  - `test_sel054_identity_and_controls`: 249.01, 238.76 and 242.20 s;
  - `test_hooks`: 62.77, 57.89 and 59.29 s;
  - `test_sel043_environment_window`: 40.23, 39.99 and 39.87 s;
  - `test_sel161`: 21.97, 22.62 and 22.89 s;
  - `test_sel127`: about 24.6 s;
  - `test_sel176`: about 14.3 s.

  The load was 5.9 to 16.4. The median gate-to-alone ratio is 2.05.
- **Step 4.** A stub launch test's call phase is 5.45 s in a two-test process:
  - git children: 2.48 s over 92.5 calls;
  - `ensure_installed`: 0.268 s;
  - release: 0.027 s;
  - check-in: 0.007 s;
  - the stub session's own child: 1.40 s;
  - a one-time `rfc3987_syntax` import: 1.51 s, paid by the first test in a process.

  That import is why SEL-240's single-test seconds (5.7 to 6.4 s) exceed the same tests inside a file run (about
  4.1 s). What no rule seam can move is the session child and the git children of the claim, worktree, commit, merge
  and finish. Two kinds of git call in every pass are cheaper to answer, and they are W14 and W15.

## The plan

- W13's line now says what was measured (commit `f6bedc6a`).
- W14 (seam 13, `ensure_installed`, port: hooks) and W15 (seam 14, the discarded status reads, port: workspace second
  slice) are added. Each waits on the row before it, has Size `-`, and carries Origin
  `added by SEL-242 from SEL-242's RESULT`.
- Section "13. and 14." is written in the form of sections 9 to 12, with each item's hypothesis and refutation bound.
- Factory's `plans.py check` parses all 15 items. `ready_here.py` shows nothing ready until SEL-242 completes, and
  then W14.

**Departure, decided and logged:** the task gave the rows' Origin as `added by SEL-242 from its measurement`. Factory's
reader accepts only `^added by \S+ from \S+'s RESULT$` (`~/GitHub/factory/scripts/plans.yaml:49`), so the rows use
the RESULT form. `prediction.md` records this.

**Built:** nothing. No file under `seldon/` or `tests/` changed. The whole suite was not run, and the reach table was not
re-recorded.

**Commits:**
1. `cec120ef`: the W13 row, committed alone.
2. `9fb66cc2`: the evidence.
3. `f6bedc6a`: the W13 line, the W14 and W15 rows, and plan items 13 and 14.
4. This RESULT.

`seldon dispatch part-complete --part A` was recorded after commit 3.

Recall used: seldon:2026-12-13_SEL-240_seam_12_the_launch_environment_becomes_session_env_environ_allowlist_c_RESULT, seldon:2026-12-13_SEL-239_seam_11_standing_conditions_and_pass_entry_become_rules_over_the_last_events_RESULT

Prior art used:
- SEL-183's tools: `junit_rank.py`'s parsing, `per_test_seconds.py`, `reach_share.py` and `cprof_report.py`.
- SEL-239's `measure_plugin.py`, widened from named functions to whole modules.
- SEL-240's `run_alone.sh` and its 10 s alone bound.
- SEL-184's method for a suite estimate: a per-file share times the reaching gate seconds.
- SEL-192's measured leftover, the seven branch-only `tree_state` sites, which became W15.
- SEL-234's plan-reader form.

## Found, for a later task

- In a one-test pytest process, `rfc3987_syntax` (imported lazily through jsonschema's format checker) builds 38 Lark
  grammars, 1.5 s, inside the first test's call phase. It is paid about six times a gate (9 s), so it is not a seam.
  Single-test "alone" timings, such as SEL-240's, should subtract it or warm the import first.
- When the per-test duration list from `pytest --durations=0` was piped through `grep` under `nohup` in this session,
  it came out truncated. Use `--junitxml` for per-test seconds, as `run_alone.sh` here does.
