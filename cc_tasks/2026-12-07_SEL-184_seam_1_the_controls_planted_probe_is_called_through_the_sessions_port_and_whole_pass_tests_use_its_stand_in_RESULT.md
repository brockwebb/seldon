# RESULT: SEL-184, seam 1: the controls' planted probe is called through the sessions port, and whole-pass tests use its stand-in

**Seconds before:** `tests/test_dispatch_launch.py` 385.9 s (mean of three serial runs); the probe was 131 s of it, and 617 s of SEL-183's five costliest scaffold files (1,556 s).
**Seconds after:** `tests/test_dispatch_launch.py` 335.4 s on a loaded machine; the probe is 0 s in it and in the three other non-controls files (388 s to 0 s). A test that paid the probe fell by a median 10.2 s. Whole suite: an estimated 1,214 to 2,496 test-seconds saved.
**Did the prediction hold:** yes. The probe's share is 0 % (refuted above 5 %), and the estimated saving is above the 1,000 s refutation line. The low end is below the plan's 1,500 because 11 of the 64 files the probe reaches build their projects without the scaffold.

**This task's gate:** the named files only (the whole suite was not run, as the task says). The contract test file: 5 passed (78 s). `test_dispatch_launch.py` passed in all four measurement runs (35 of 35 each, 297 to 338 s). The other four of SEL-183's five passed once each, instrumented: `test_dispatch_parallel` 15, `test_sel054_identity_and_controls` 21, `test_sel098_kept_hold` 13, `test_sel024_gate_record` 24. Then the contract test, `test_sel062_part_a`, `test_dispatch_serial_transcript` and `test_dispatch_notify` ran together: 45 passed in 182 s. Seeds: about 20 minutes over three runs. Test time in this session came to about 1 h 50 min of wall clock.

**Date:** 2026-12-07. **Task:** `cc_tasks/2026-12-07_SEL-184_seam_1_the_controls_planted_probe_is_called_through_the_sessions_port_and_whole_pass_tests_use_its_stand_in.md` (no addenda).
**Governing:** AD-041-R3, R5, R7, R8; AD-038-R45; plan item 1.
**Evidence:** `docs/evidence/sel184/` (`prediction.md`, `before_after.md`, `suite_estimate.txt`, `stand_in_seconds.txt`, `red_before_the_port.txt`, `data/`, `tools/`).

Recall used: seldon:2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured_RESULT, seldon:AD-041-R3, seldon:AD-038-R45, seldon:2026-12-06_SEL-169_a_code_change_runs_the_tests_that_reach_the_code_it_changed_and_not_the_whole_suite_RESULT, seldon:2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current_RESULT

- SEL-183's RESULT gave the plan, the before numbers and the instruments. Its raw logs in `/tmp/sel183` let before and after go through the same analysis.
- AD-041-R3 gave the port, the stand-in and the contract test. AD-038-R45 is why no environment variable selects the stand-in: nothing a production process inherits can turn the real probe off.
- SEL-169 gave the seeds and their form. SEL-175 gave the JUnit and the reach table the whole-suite estimate is read from.

## What was built (Part A)

1. **Prediction first** (`29494b2e`): `docs/evidence/sel184/prediction.md`, the plan's hypothesis unchanged, committed before any code.
2. **Test first:** `tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py`. It was red before the port existed (`red_before_the_port.txt`: an ImportError on `seldon.core.sessions_port`, collection error, exit 2). It is green after. Its tests:
   - the contract test runs the scaffold's launch line through the real probe and through the stand-in and asserts the whole result is equal: every row, refusal, exit code and output, the fingerprint, `ok` and `retry`. It runs twice, once on the scaffold's own line (15 rows) and once with a guarded secrets directory (47 rows, every guard plant), because whole-pass tests run both;
   - a hook line the stand-in does not own goes to a real child, and both sides give the same failed result;
   - the scaffold installs the stand-in unless a test asks for the real probe;
   - nothing under `seldon/` calls `use_stand_in`.
3. **The seam** (`51d29dac`):
   - `seldon/core/sessions_port.py` holds `Sessions` with `try_limits`, the real adapter `REAL` (today's `controls.try_limits`, looked up at call time) and the stand-in `STAND_IN` beside it.
   - `_controls_gate` calls `SP.for_project(project_dir).try_limits(...)`. That is the only line of `seldon/commands/dispatch.py` that changed.
   - The stand-in runs the same `controls.try_limits` and changes only how each plant is delivered: a plant addressed to this interpreter's own `python -P -m seldon dispatch tool-gate` goes to the tool gate's click command in process, with the same stdin and environment. Any other hook line (a release's `env PYTHONPATH=...` line, a foreign or broken command) still goes to a real child. It takes 0.016 s against the real 14 s on the scaffold's line.
   - How the pass receives the port was left open by AD-041 section 9. It is decided here, in the module docstring and in `docs/architecture/dispatcher_architecture.md`: `for_project` answers the real adapter for every project unless a test named that project. Keying by project directory needs no teardown.
4. **Wiring the tests:**
   - `make_project(..., real_probe=False)` installs the stand-in, and `tests/test_dispatch_launch.py`'s `project` fixture installs it too.
   - `real_probe=True` is set in every `make_project` call of `test_sel054_identity_and_controls.py` and `test_sel062_part_a.py` (the controls' own tests, which assert `limits_tried` and `limit_control_failed`), and in `test_dispatch_serial_transcript.py`, whose transcript pins `limits_tried`'s rows.
   - Files that call `S.try_limits` or `seldon dispatch controls` directly (`test_sel070_part_b`, `test_sel073_part_a`, `test_sel087_part_a`, `test_sel101_part_a`) need no change, because that helper and that command are not the pass and still call the real probe.
5. **R8, production unchanged.** In production `for_project` always returns `REAL`, whose call is `CT.try_limits(spec, scfg, Path(project_dir))`, the call that was there before. No event, criterion, refusal or exit code changes, and no stop, alert or check-in was added.

## Measured (step 4; `docs/evidence/sel184/before_after.md`)

| | before | after |
|---|---:|---:|
| `test_dispatch_launch` probe, instrumented | 131 s (35 %), 169 `tool-gate` children | **0 s (0 %), 0 children** |
| the four non-controls files: probe | 388 s of 1,230 s | 0 s of 938 s |
| the four non-controls files: wall, one instrumented run each | 1,230 s | 938 s (-24 %) |
| all five, `tool-gate` children | 751 | 283 (all in the controls' own file) |
| `test_dispatch_launch`, three plain runs | 362.1, 417.0, 378.6 s | 331.7, 338.0, 336.4 s |
| per test that paid the probe (13 tests) | mean 10.1 s of probe | median fall 10.2 s, mean 8.0 s |

- **Load.** The after runs ran at a load average of 8 to 14. The same 4,059 git calls took 116 s against 103 s, and Neo4j took 16 s against 8.6 s. The probe's seconds and its children do not depend on load.
- **Tests that do not reach the probe** ran slower in some plain runs. Five of them were run in three interleaved A/B rounds, the commit before the change against this branch. A and B overlap on every one, and the same test moved by up to 2.6 times between rounds. No slowdown comes from the change.
- **Whole suite, estimated:**
  - 53 of the 64 files the probe reaches, 6,747 s of SEL-175's gate, now use the stand-in.
  - At the per-file probe shares measured before (18 %, 32 %, 37 %), the saving is 1,214, 2,159 or 2,496 test-seconds (10 % to 21 %).
  - The other 11 files (1,784 s) are the controls' own, the serial transcript, and files with their own project fixture: `test_dispatch_own_record`, `test_dispatch_stuck_and_journal` and those importing it, `test_cadence_pass`, `test_sel038_journals_and_held_releases`, `test_sel111_return_closes_at_merge`, `test_sel091_neo4j_tests_start_on_an_empty_graph`, `test_sel078_store_lock` and `test_sel094_lock_times`.
  - This merge's gate JUnit is the measurement.

## Seeds (step 5)

Both seeds were run on a `git archive` copy of `51d29dac`, each alone, after a run with no seed on that had 0 failures.

- **S17** (`dispatch_stations.py:tool_gate_command`) is still caught, by 34 tests in six files.
  - SEL-169's four files still fail: `test_disp001r_stations` 3, `test_sel034_terminal_task_stops_session` 5, `test_sel065_seven_filings` 3, `test_sel115_network_gate` 10.
  - Two files are new. The contract test fails 2. `test_dispatch_launch` fails 11, for example `test_a_clean_task_is_claimed_launched_and_finished`: the plants exit non-zero, the launch is refused `limit_control_failed`, and the task stays `proposed`.
  - The stand-in runs the branch's own tool gate, so a broken gate now also fails the whole-pass tests that launch.
- **S21** (`dispatch_scaffold.py:install_commit_gate`) is still caught, by 39 tests: all 35 of `test_dispatch_launch` and 4 of the contract test's 5, every one naming the seed.

## Step 6

- **Plan item 1** in `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` gained a "Landed (SEL-184)" line with the measured result. The plan's total now says item 1's range is replaced.
- **`docs/architecture/dispatcher_architecture.md`** now says the sessions port exists, one operation wide, how it is injected, and where its contract tests are. Its stage table and module table mark seam 1 landed.

## Departures and notes

- **Files outside the Touches line.** `tests/test_sel054_identity_and_controls.py`, `tests/test_sel062_part_a.py` and `tests/test_dispatch_serial_transcript.py` each gained `real_probe=True`, as step 3 requires ("keep the real probe"). The default had to be the stand-in for whole-pass tests, so the controls' tests had to opt out by name. The plan's "the other test files do not move" did not foresee this.
- **The stand-in is not a recorded result.** The plan says it "returns the result the real probe gives", and it does so by running the same plants through the same gate in process, not from a fixture. This is why the contract holds for any deny paths and why S17 still reaches it.
- **Still open, not built here (scope):** the 11 files that build projects without the scaffold still pay the real probe. Leaving out the three that keep it on purpose (813 s), they hold 971 s, so about 175 to 360 s at the same shares. Seam 2 (one scaffold project per test, copied) is where to move them.
- **Seconds-per-test in a loaded gate.** Whether the gate's share equals the serial share is an assumption of the estimate, as it was of the plan's bounds.

## Spend

No model calls were made by any tool (tokens 0). At Part A's `part_complete` the session had used 232,796 tokens and
5,222 s of wall time, against an estimate of 0.45M.
