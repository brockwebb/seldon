# SEL-184: prediction, written before any code (AD-041-R7)

**Task:** `cc_tasks/2026-12-07_SEL-184_seam_1_the_controls_planted_probe_is_called_through_the_sessions_port_and_whole_pass_tests_use_its_stand_in.md`.
**Source of the hypothesis:** the plan's item 1
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`), copied unchanged.

## Hypothesis (the plan's, unchanged)

A saving of **1,500 to 3,200 test-seconds** (12 % to 26 % of SEL-175's suite of 12,095 test-seconds); each launching
test falls by about **10 s**.

The bounds are the per-file probe shares SEL-183 measured, 18 % and 37 %, applied to the 8,531 s that a change to
`controls.try_limits` selects (64 files; `docs/evidence/sel183/data/reach_shares.txt`).

## Refuted if

- the measured saving is under **1,000 s**; or
- a re-profiled `tests/test_dispatch_launch.py` still shows the probe above **5 %** of its time.

If refuted: stop after measuring, change nothing further, and say what the profile shows (the task's stop condition 1:
commit the evidence, revert the code change on the branch, report).

## How it will be measured

- `tests/test_dispatch_launch.py` re-profiled three times with SEL-183's tools (`docs/evidence/sel183/tools/`), and the
  other four of SEL-183's five files (`test_dispatch_parallel`, `test_sel054_identity_and_controls`,
  `test_sel098_kept_hold`, `test_sel024_gate_record`) run once, instrumented the same way.
- Before: SEL-183's numbers (`docs/evidence/sel183/profile.md`, `data/instrumented_next4.md`,
  `data/three_runs_per_test.md`).
- The whole-suite saving is not measured by this session (the task forbids running the whole suite here). It is
  estimated from the five files' measured per-test fall applied to the scaffold tests that reach the probe; the merge
  gate's JUnit, set beside SEL-175's, is the measurement, and the RESULT says which of the two each number is.

## Note on what the stand-in is (decided at design, recorded here before the code)

The stand-in does not return a recorded answer. It runs the same `controls.try_limits` with the same plants, and only
the delivery of each plant changes: a plant addressed to this interpreter's own `seldon dispatch tool-gate` is handed
to the tool gate's click command in process, rather than to a new `python -P -m seldon` child. Any other hook command
(a release's `env PYTHONPATH=...` line, a broken or foreign command) goes to the real child, as today. The contract test
asserts the two give the same result for the scaffold's launch line.
