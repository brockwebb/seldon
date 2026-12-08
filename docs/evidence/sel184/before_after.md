# SEL-184: before and after the sessions port's stand-in (plan item 1)

**Before:** SEL-183's measurements and its raw logs (`/tmp/sel183`, the same runs `docs/evidence/sel183/profile.md`
and `data/instrumented_next4.md` report), taken at `cc735777`. **After:** this branch at `51d29dac`, measured on
2026-12-07 with SEL-183's own instruments (`tools/measure.py` runs them; `tools/report.py` attributes both sides with
`docs/evidence/sel183/tools/analyse_files.py`, so before and after go through one analysis). Raw outputs:
`data/report.md`, `data/measure.txt`, `data/run{1,2,3}.xml`, `data/test_dispatch_launch.{before,after}.attr.json`.

**Load.** The machine was busy during the after runs (load average 8 to 14; another project's daemons were running).
Under that load, the same git calls and the same Neo4j calls took longer than in SEL-183's runs (git 103 s to 116 s
for the same 4,059 calls in `test_dispatch_launch`; Neo4j 8.6 s to 16.2 s). So the after walls include load the before
walls do not. The probe's own seconds and its child-process counts do not depend on load.

## Per file: one instrumented serial run each

| file | tests | wall s before | wall s after | probe s before | probe s after | probe share after | `tool-gate` children before | after | all Python children before | after | git calls before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `test_dispatch_launch` | 35 | 377 | 296 | 131 | 0 | **0 %** | 169 | 0 | 386 | 217 | 4,059 | 4,059 |
| `test_dispatch_parallel` | 15 | 463 | 326 | 148 | 0 | 0 % | 169 | 0 | 649 | 480 | 4,847 | 4,856 |
| `test_sel054_identity_and_controls` (keeps the real probe) | 21 | 326 | 342 | 229 | 232 | 68 % | 283 | 283 | 376 | 376 | 836 | 836 |
| `test_sel098_kept_hold` | 13 | 179 | 155 | 32 | 0 | 0 % | 39 | 0 | 201 | 162 | 1,605 | 1,608 |
| `test_sel024_gate_record` | 24 | 210 | 160 | 77 | 0 | 0 % | 91 | 0 | 314 | 223 | 1,618 | 1,618 |
| **all five** | 108 | 1,556 | 1,280 | 617 | 232 | 18 % | 751 | 283 | 1,926 | 1,458 | 12,965 | 12,977 |
| **the four that use the stand-in** | 87 | 1,230 | 938 | 388 | **0** | **0 %** | 468 | 0 | 1,550 | 1,082 | 12,129 | 12,141 |

The four files' wall fell 292 s (24 %) while their non-probe time rose 96 s (841 s to 937 s) under the load above.
The probe removed was 388 s, 32 % of their time before.

## `tests/test_dispatch_launch.py`: three plain serial runs

- before: 362.1, 417.0, 378.6 s (mean 385.9)
- after: 331.7, 338.0, 336.4 s (mean 335.4)

The 13 tests that paid the probe (over 1 s of `tool-gate` time each in SEL-183's instrumented run, mean 10.1 s of
probe) fell by a **median of 10.2 s** (mean 8.0 s), the plan's "about 10 s". The mean is pulled down by
`test_the_dispatcher_commits_a_registered_task_file_nobody_committed`, which took 68.0, 41.9 and 31.2 s in the three
after runs and 15.1 s in the instrumented one: the same code and the same test, so the spread is the machine's.

**Tests that never reach the probe and ran slower after.** Several did in the plain runs (for example
`test_a_pass_with_nothing_eligible_writes_no_event`: 7.2, 24.6 and 19.6 s after, against 8.7, 12.7 and 8.6 s before).
They do not reach `_controls_gate`, and the instrumented run puts their extra seconds in-process, where nothing of the
change runs. To tell the change from the load, five of them were run interleaved, three rounds, the commit before the
change (A, `29494b2e`) against this branch (B) (`tools/ab_runs.py`, `data/ab.txt`):

| test | A (before the change), three rounds | B (after) | mean A | mean B |
|---|---|---|---:|---:|
| `test_a_pass_with_nothing_eligible_writes_no_event` | 15.9, 9.6, 18.3 | 10.2, 10.8, 26.2 | 14.6 | 15.7 |
| `test_status_writes_no_event_and_reports_the_vector` | 7.6, 5.8, 6.7 | 6.0, 6.8, 10.0 | 6.7 | 7.6 |
| `test_ten_passes_over_a_dirty_tree_write_one_line_and_then_nothing` | 14.3, 24.5, 16.3 | 14.1, 25.3, 16.7 | 18.4 | 18.7 |
| `..._byte_identical[lease_held]` | 3.9, 6.3, 7.2 | 4.0, 5.9, 4.0 | 5.8 | 4.6 |
| `test_the_dispatcher_commits_a_registered_task_file_nobody_committed` (pays the probe in A) | 24.3, 25.7, 31.5 | 13.9, 29.6, 21.6 | 27.2 | 21.7 |

The same test on the same code moves by a factor of up to 2.6 between rounds; A and B overlap on every test that does
not reach the probe. No slowdown attributable to the change is visible.

## The stand-in alone (`tools/time_stand_in.py`, `stand_in_seconds.txt`)

| launch line | real probe | stand-in | rows |
|---|---:|---:|---:|
| the scaffold's (network plants only) | 14.0 s (`/tmp` probe run) | 0.016 s | 15 |
| the scaffold with a guarded secrets directory | about 48 s (the contract test's 50.3 s less its project build) | 0.049 s | 47 |

## The whole suite (estimated; this session did not run it)

`tools/suite_estimate.py`, `suite_estimate.txt`. A change to `controls.try_limits` selects 64 files, 8,531 s of
SEL-175's 12,095 test-seconds. 53 of them, 6,747 s, now build their projects with the stand-in; 11 files, 1,784 s, do
not (the controls' own files given `real_probe=True`, the serial transcript, and files with their own project fixture:
`test_dispatch_own_record`, `test_dispatch_stuck_and_journal`, `test_cadence_pass`, `test_sel038_...` and others). The
stand-in files' seconds times the per-file probe share measured before:

| share | saving, test-seconds | of the suite |
|---|---:|---:|
| low (18 %) | 1,214 | 10.0 % |
| aggregate of the four files (32 %) | 2,159 | 17.8 % |
| high (37 %) | 2,496 | 20.6 % |

This assumes the gate's share in those files equals the serial share measured in the four, as the plan's own bounds
did. The merge gate's JUnit, set beside SEL-175's, measures it.

## Measured against predicted

| | predicted (plan item 1) | measured or estimated | |
|---|---|---|---|
| probe in a re-profiled `test_dispatch_launch.py` | refuted above 5 % | **0 %** (0 s, 0 children), measured | holds |
| per launching test | about 10 s | **10.2 s** median fall, measured (13 tests, three runs each side) | holds |
| whole suite | 1,500 to 3,200 test-s; refuted under 1,000 | **1,214 to 2,496**, estimated | holds (above 1,000; the low bound is below the plan's) |

**The hypothesis stands.** Its low bound is lower than the plan's because 11 of the 64 files the probe reaches do not
build their projects through the scaffold, so the stand-in does not reach them. The plan's bound applied the share to
all 64.

## Seeds (step 5; `tools/seeds_rerun.py`, `data/seeds_summary.md`, `data/seeds_report.json`)

SEL-169's seed form, on a `git archive` copy of `51d29dac`, each seed alone, after a clean run with none on (0 failing):

- **S17** (`dispatch_stations.py:tool_gate_command` raises): **caught**, 34 failing tests in all six target files.
  SEL-169's four files still fail: `test_disp001r_stations` (3), `test_sel034_terminal_task_stops_session` (5),
  `test_sel065_seven_filings` (3), `test_sel115_network_gate` (10). Two more files fail: the contract test (2: the
  stand-in runs the tool gate, so the result shows the break) and `test_dispatch_launch` (11: the controls' plants exit
  non-zero, the launch is refused `limit_control_failed`, and the task stays `proposed`; for example
  `test_a_clean_task_is_claimed_launched_and_finished`). The 11 do not name the seed in their failure text. They belong
  to S17 by SEL-169's second rule: they fail with only S17 on and pass with none on.
- **S21** (`dispatch_scaffold.py:install_commit_gate` raises): **caught**, 39 failing tests, every one naming the seed:
  all 35 of `test_dispatch_launch` and 4 of the contract test's 5 (`test_nothing_in_production_installs_the_stand_in`
  builds no project).
