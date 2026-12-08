# RESULT: SEL-187, seam 2: a whole-pass test's scaffold project is copied from a template built once, and not built per test

**Seconds before:** a scaffold project took 1.44 s to build (median of five, alone).
**Seconds after:** a copied project takes 0.052 s (median of five, alone; about 0.17 s inside loaded pytest runs). The whole suite is estimated to save 240 to 750 test-seconds.
**Did the prediction hold:** half of it did. The per-project cost held, and no test's outcome changed (0 of 115). The suite saving did not: 240 to 750 s against the predicted 1,700 to 1,900, because the plan counted 1,560 tests and only 511 tests (522 projects) call `make_project`.

**This task's gate:** the named files only (the whole suite was not run, as the task says).
- `tests/test_sel187_a_copied_scaffold_project_equals_a_built_one.py`: 13 passed (48 s).
- With SEL-184's contract test: 18 passed (239 s).
- SEL-183's five files, the contract test and the serial transcript: twice each, once on the base and once on this branch, 115 tests each side, all passed (about 40 min, the sides run together). Four of them ran twice more with the fixture timed (about 21 min).
- Seeds: two runs of about 31 min each (23 min of that is the run with no seed on). The first run found a defect, which was fixed; the second is the result.
- Test time in this session came to about 2 h 20 min of wall clock, some of it with runs going side by side.

**Date:** 2026-12-08. **Task:** `cc_tasks/2026-12-07_SEL-187_seam_2_a_whole_pass_tests_scaffold_project_is_copied_from_a_template_built_once_and_not_built_per_test.md` and its ADDENDUM 01 (read first).
**Governing:** AD-041-R5, R7, R8; plan item 2.
**Evidence:** `docs/evidence/sel187/` (`prediction.md`, `before_after.md`, `red_before_the_template.txt`, `red_failed_template_build.txt`, `data/`, `tools/`).

Recall used: seldon:2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured_RESULT, seldon:AD-041-R5, seldon:2026-12-06_SEL-169_a_code_change_runs_the_tests_that_reach_the_code_it_changed_and_not_the_whole_suite_RESULT, seldon:2026-10-27_DESK-004R_every_file_the_machine_writes_is_committed_by_the_tool_that_wrote_it_RESULT

- **SEL-183's RESULT** gave the instruments: `time_make_project.py` (extended here to `time_copy.py`) and the five files.
- **AD-041-R5** is why the equality test compares what a whole-pass test can see of the project (files, commits, hooks, configuration, origin) and not the function's internals.
- **SEL-169** gave the seeds and their form. SEL-184's `seeds_rerun.py` was reused with S21 and S13 to S15.
- **DESK-004R** (the serial transcript pins the history) is why each copy gets its own `init` commit, with the template's tree, message and identities and the copy's own time. A shared commit sha across tests would have been a difference no built project has.

## What was built (Part A)

1. **Prediction first** (`9b3b6f4f`): `docs/evidence/sel187/prediction.md`, the plan's hypothesis unchanged. The moved base from ADDENDUM 01 is written beside it.
2. **Test first.** `tests/test_sel187_a_copied_scaffold_project_equals_a_built_one.py` was red before the template existed (`red_before_the_template.txt`: 11 failed, 1 passed, all on missing `build_project` and template functions). It is green after. It checks seven option sets: the default, `real_probe`, `union_store=False`, `track_store=False`, `placement="common_dir"`, a parallel `dispatch_extra` and `gate_command: None`. For each, a copied project and a built one have:
   - the same tracked files, byte for byte, with the same modes;
   - the same commit count, trees, messages and identities, and the same reflog messages;
   - the same configuration in every scope, with each project's own paths;
   - the same untracked files (the stub names its own spec), and the models home at its own path;
   - the same status, and an origin at the project's own path holding its HEAD;
   - no byte naming the template's directory anywhere in the copy or its origin.
   Further tests check that:
   - each copy has its own fresh `init` commit, the template's commit object is gone from the copy, and a write to one copy reaches neither the other nor the template;
   - a copy commits through its own hooks (both `core.hooksPath` scopes) and pushes to its own origin;
   - **ADDENDUM 01:** the stand-in is registered on the copy's own resolved path (`STAND_IN` by default, `REAL` with `real_probe=True`, for copied and built projects alike), and the template's directory is never registered;
   - an option naming the test's own directory builds as today;
   - one template is built per process for each set of options;
   - a failed template build fails every asking test with its own cause (added at step 5, below).
3. **The template** (`cd612f8b`, `19a11cc8`, all in `tests/dispatch_scaffold.py`):
   - `build_project` is today's `make_project`, unchanged.
   - `make_project` keeps its signature and options. It keys the options as canonical JSON, together with the test database and the Neo4j URI, which `seldon.yaml` carries.
   - On the first call with a key in a process (one per xdist worker), it builds the template with `build_project(real_probe=True)` into a per-process temporary directory, removed at exit. Every call then copies it.
   - **The copy** (`_copy_template`) does the following:
     - copies `proj/` and `origin.git/` with `shutil.copy`, so no file times are carried over and nothing is linked;
     - replaces the template's directory with the test's in both repositories' configuration, in the form each line had: the origin URL unresolved, the absolute `core.hooksPath` resolved;
     - writes the template's `init` commit object again with the copy's time, into both repositories;
     - points the refs and reflog lines that named the old commit at the new one, with the copy's time, and removes the old object;
     - rewrites the stub and writes the models home under `tmp_path`, as the build does.
   - Then, unless `real_probe=True`, it calls `use_stand_in(<the copy's path>)` (ADDENDUM 01 section 1).
   - **Not covered, built as today:** options that are not plain data, and options naming the test's own directory (a secrets directory, a recorder script).
   - Nothing under `seldon/` changed. No event, criterion, refusal or exit code changed (R8), and no stop, alert or check-in was added.

## Measured (step 4; `docs/evidence/sel187/before_after.md`)

| | before | after |
|---|---:|---:|
| a project, alone (median of five) | 1.439 s built | **0.052 s copied** |
| a copy in loaded pytest runs (load 10 to 15) | | median about 0.17 s; 3 of about 15 above 0.5 s |
| `make_project`'s share of `test_dispatch_parallel` (measured) | 7.6 % (30.7 s) | **3.2 %** (13.0 s) |
| of `test_sel098_kept_hold` | 3.1 % | **1.6 %** |
| of the contract test | 10.4 % | 7.3 % |
| of `test_sel024_gate_record` | 10.7 % | 11.3 % (no call's options repeat) |
| of `test_dispatch_launch` | its own fixture | unchanged (out of scope) |
| outcomes over 7 files, 115 tests | all passed | all passed, **0 differ** |
| whole suite, estimated | | **240 to 750 test-seconds** (2 % to 6 %) |

- **File seconds cannot show this seam.**
  - The before and after trees ran side by side and stayed in step: in 9 of 11 files they finished within 0.1 s of each other. Something the two runs share makes the faster side wait; it was not found.
  - The per-file swing between rounds (up to ±12 %) is also larger than the 1 % to 4 % this seam can move a file.
  - So the fixture's own seconds were timed directly, with a pytest plugin (`tools/sel187_fixture_timer.py`).
- **The suite estimate** comes from `tools/suite_estimate.py`, a static count because the task forbids a whole-suite run:
  - 511 tests in 83 files build 522 projects through `make_project`. This agrees with SEL-183's bare `git init` counts for four of the five files exactly, and within one for the fifth.
  - 463 of them pass options that repeat (48 distinct sets), 27 pass parametrized options of their own, and 32 build as today.
  - With 48 to about 288 template builds (one process up to six workers) and 1.39 to 1.8 s saved per copy, the saving is 240 to 750 test-seconds.
- **Does the hypothesis stand?**
  - Neither refutation line is crossed. A copy costs 0.052 s against the 0.5 s line, and no outcome differs. So stop condition 1 does not apply and the change stays.
  - The predicted saving is missed by a factor of about three. The cause is the count premise, not the copy. The plan's 1,560 is SEL-183's count of every scaffold-class test (`docs/evidence/sel183/sources_read.md`, "28 % scaffold tests"), not the number that call `make_project`.
  - `test_dispatch_launch.py`, whose fixture the plan's "16 %" figure describes, builds its 35 projects with its own fixture. ADDENDUM 01 keeps that fixture out of scope.

## Seeds (step 5)

Each seed was run alone on a `git archive` copy of `19a11cc8`, after a run with no seed on that had 0 failures (80 tests in 5 files). The tool is `tools/seeds_rerun.py`, SEL-184's with these seeds and files; the files are `test_dispatch_launch`, the contract test, this task's test, `test_dispatch_parallel` and `test_sel098_kept_hold`. Summary: `data/seeds_summary.md`.

| seed | caught by | naming the seed |
|---|---:|---:|
| S21 `dispatch_scaffold.py:install_commit_gate` | 69 | 69 |
| S13 `hooks.py:hooks_pre_commit` | 69 | 69 |
| S14 `hooks.py:hooks_commit_msg` | 69 | 69 |
| S15 `hooks.py:hooks_prepare_commit_msg` | 69 | 69 |

- **Every seed is still caught**, by the same 69 tests:
  - `test_dispatch_launch` 35;
  - `test_dispatch_parallel` 14 (every test there that builds a project, all copied);
  - `test_sel098_kept_hold` 3;
  - the contract test 4;
  - this task's test 13.
- The hooks seeds reach copied projects because each process builds its template from its own code, through the hooks, on the first call. A seeded hook fails that build, and so fails every test that asks for a project. Nothing is cached across runs.
- **S21 against SEL-184's 39, by name:** all 39 are still caught and none left. 30 are new: the 14, the 3 and the 13 above, which SEL-184 did not run.

## Step 6

Plan item 2 in `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` gained a "Landed (SEL-187, measured)" entry. The plan's total now says that item 2's 1,700 to 1,900 is replaced by an estimated 240 to 750.

## Departures and notes

- **A defect found by the seeds and fixed in this task** (`19a11cc8`).
  - In the first seed run, a seeded break failed the template's build, and the half-built directory stayed. The next test's attempt in that process then failed with `FileExistsError` and not with the seed.
  - The break was still caught (68 failing tests per seed), but 23 failures no longer named their cause.
  - The test that catches this was written first and shown red (`red_failed_template_build.txt`). Now each attempt has its own directory and a failed one is removed.
  - The first run's catchers are kept in `data/seeds_run1_summary.md`.
- **One-off options cost a little.**
  - A call whose options appear once in a process pays the template's build plus a copy, about 0.05 to 0.1 s more than a build. There are 27 such calls in the suite by source, about 2 to 3 s in all.
  - The alternative was to build a template only on the second sight of a key. That would pay one extra full build for every repeated key on every worker, which costs more.
- **The copied commit is written by the scaffold, not by `git commit-tree`.** It is the same object bytes as the template's commit with the time changed. This avoids a child process per copy, and the equality test reads the result back through git, including `git fsck`.
- **Lint:** `ruff` is not installed in this environment, so the changed files were not linted here. The gate runs its own checks.

## Open items (not built here; scope)

- **`tests/test_dispatch_launch.py`'s own `project` fixture.** 35 projects at about 1.4 s each, roughly 50 test-seconds. It could become a second template in the scaffold, at the cost of a test-file change outside `Touches`. ADDENDUM 01 said to leave it alone.
- **SEL-184's 11 files with their own project fixtures** (about 971 s, leaving out the three that keep the real probe). With a template these could move cheaply when their bytes do not depend on the test's directory. Some do, for example a secrets directory under `tmp_path`.
- **Parametrized `dispatch_extra` values.** `test_sel024_gate_record` alone has 8. They could be covered by copying the default template and committing a changed `seldon.yaml` with plumbing. That would bypass the hooks on that commit, which differs from a built project. It was not done.
- **What makes two side-by-side pytest runs finish in lock step** is not known. It matters for any future A/B timing run like this one.

## Spend

No tool made a model call (0 tokens). At Part A's `part_complete` (`114bca88`), the session had used 207,513 tokens and 7,697 s of wall time, against an estimate of 0.45M.
