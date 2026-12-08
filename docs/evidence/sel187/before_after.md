# SEL-187: before and after (step 4)

**Before:** this branch's base `ee6b1317` (SEL-184 and SEL-190 merged; ADDENDUM 01 section 2). **After:** `cd612f8b`
(the template). Raw logs and JUnit are in `data/`. Tools are in `tools/`.

## 1. A project, alone (the hypothesis's own unit)

`tools/time_copy.py`, five runs each, built and copied alternating, no database (`data/copy_seconds.txt`, load 5.5):

| | runs (s) | median |
|---|---|---:|
| built (`build_project`, today's build) | 1.377, 1.328, 1.439, 1.877, 1.731 | **1.439** |
| copied (`make_project` once the template exists) | 0.044, 0.044, 0.077, 0.073, 0.052 | **0.052** |
| the template's build plus its first copy, once per process for each set of options | 1.58 | |

- `tools/profile_copy.py` (20 copies at load 14.5) gives 0.094 s a copy. About half of that is the models home
  (`models_fixture.write_models_home`'s YAML round trip, 0.046 s) and about half is the file copy (0.042 s, about 77
  files and 51 directories).
- Inside pytest runs at load 10 to 15, the copies timed by `tools/sel187_fixture_timer.py` had a median of about
  0.17 s, and 3 of about 15 were above 0.5 s (0.65, 0.79, 0.94 s). Builds at the same moments took 1.5 to 4.1 s.
- **Against the hypothesis:** a project costs 0.052 s (median), which is below the predicted 0.1 to 0.4 s, against
  1.44 s built. The refutation line is 0.5 s. The median is under it alone and under load. Single copies crossed it
  only at load averages above 10, when builds took three to four times as long.

## 2. SEL-183's five files, SEL-184's contract test and the serial transcript: outcomes

`tools/before_after.py`, each file alone and serially, the before tree and the after tree side by side
(`data/compare.md`):

| file | tests | before: test-s / wall s | after: test-s / wall s | outcomes |
|---|---:|---|---|---|
| test_dispatch_launch | 35 | 358.5 / 366.2 | 358.3 / 366.2 | 35 passed both |
| test_dispatch_parallel | 15 | 566.5 / 578.8 | 564.8 / 578.7 | 15 passed both |
| test_sel054_identity_and_controls | 21 | 423.4 / 434.2 | 416.0 / 437.4 | 21 passed both |
| test_sel098_kept_hold | 13 | 321.4 / 325.2 | 319.3 / 322.2 | 13 passed both |
| test_sel024_gate_record | 24 | 243.5 / 265.2 | 266.2 / 337.5 | 24 passed both |
| test_sel184 (contract test) | 5 | 75.9 / 146.1 | 66.4 / 70.0 | 5 passed both |
| test_dispatch_serial_transcript (DESK-004R) | 2 | 108.0 / 118.5 | 116.1 / 122.4 | 2 passed both |

- **Tests whose outcome differs: 0 of 115.** The serial transcript pins the history byte for byte after
  normalisation. It passes on copied projects, so no test needed to keep building as today (stop condition 2 did not
  arise).
- **These file seconds cannot show the change.**
  - The two sides ran side by side and stayed in step: in 9 of 11 files the two finished within 0.1 s of each other.
    In `test_dispatch_parallel`'s second pair, both JUnit files carry the same start time and 408.1 s. When one side
    spent 17.7 s less in `make_project`, its test-seconds did not fall.
  - So something the two runs share makes the faster one wait. It was not found, and finding it is not this task.
  - The per-file swing between rounds (sel024 +9 %, the contract test -12 %) is also larger than the 1 % to 4 % this
    seam can move a file.
  - The fixture's own seconds, timed directly, are the measurement (section 3).
- **`test_dispatch_launch.py` does not move.** Its 35 projects come from its own `project` fixture (`git init`, no
  origin), not from `make_project`. ADDENDUM 01 section 1 says to leave that fixture alone, and it is outside
  `Touches`. The plan's "16 % of `test_dispatch_launch.py`" is that fixture, so the plan item that this task builds
  as written does not reach it.

## 3. The fixture's share, measured

`tools/fixture_share.py` with `tools/sel187_fixture_timer.py`, which times every `make_project` call
(`data/fixture_share.md`):

| file | before: calls, s (median) | share | after: calls, s (median) | share |
|---|---|---:|---|---:|
| test_dispatch_parallel | 14, 30.7 (2.05) | 7.6 % | 14, 13.0 (0.36) | **3.2 %** |
| test_sel098_kept_hold | 3, 5.2 (1.53) | 3.1 % | 3, 2.7 (0.12) | **1.6 %** |
| test_sel184 (contract test) | 5, 10.8 (1.80) | 10.4 % | 5, 7.4 (1.96) | **7.3 %** |
| test_sel024_gate_record | 16, 31.5 (1.95) | 10.7 % | 16, 33.6 (1.89) | **11.3 %** |
| test_dispatch_launch | own fixture | about 18 % (ADDENDUM 01) | own fixture | unchanged |

- A template pays only where a test's options repeat within one process. `test_dispatch_parallel` paid four
  templates' builds for 14 calls.
- In `test_sel024_gate_record`, 7 calls name the test's own directory (a recorder script), so they build as today, and
  8 pass a parametrized option of their own, so each pays one template build. The file gains nothing and loses about
  0.05 s a call.
- In the contract test, the guarded call names its own secrets directory and builds.
- `test_sel054_identity_and_controls` was not timed this way. By source, 7 of its 15 calls name the test's own
  directory (`data/suite_projects.txt`).

## 4. Measured saving against the predicted one

- **Predicted (the plan):** 1,700 to 1,900 test-seconds, from "about 1,560 scaffold tests at 0.87 projects a test".
- **What the suite holds** (`tools/suite_estimate.py`, `data/suite_projects.txt`):
  - This is a static count from the tests' source and their collection, because the task forbids a whole-suite run.
  - **511 tests in 83 files build 522 projects** through `make_project`. It agrees with SEL-183's bare `git init`
    counts for the five files: `parallel` 14 and 14, `sel054` 15 and 15, `kept_hold` 3 and 3, `sel024` 16 against 15.
  - Of the 522, 463 pass options that repeat (48 distinct sets), 27 pass parametrized options of their own, and 32 name
    the test's directory and build as today.
  - The plan's 1,560 is SEL-183's count of scaffold-*class* tests: every test that uses git, a database, files or child
    processes (`docs/evidence/sel183/sources_read.md`, "28 % scaffold tests"). Most of those build their projects
    some other way or build none, so `make_project` never reaches them.
- **Estimated saving:**
  - Formula: (463 - T) copies, each saving the build less the copy.
  - T is the number of template builds. It is 48 if every file ran in one process and at most about 288 at six
    workers, if every set of options landed on every worker.
  - Each copy saves 1.39 s at the alone costs (1.44 - 0.05) and about 1.8 s at the in-pytest costs (about 2.0 - 0.17).
  - That gives **about 240 to 750 test-seconds**, which is 2 % to 6 % of SEL-175's 12,095.
  - The merge gate's JUnit is the measurement.
- **Does the hypothesis stand?**
  - **The per-project part holds.** A copy costs 0.052 s, inside the refutation line and below the predicted range,
    and no test's outcome differs. Neither refutation condition is met, so the change stays (stop condition 1 does
    not apply).
  - **The predicted saving does not hold.** It is about a third of the plan's low bound or less. The cause is the
    count premise (section 4 above), not the copy: there are about a third as many `make_project` projects as the
    plan assumed, and about one in nine of them cannot be copied.
  - That is recorded on the plan's item 2, and the plan's total is to be re-read with it.
