# SEL-242: the parts SEL-183 did not measure, measured, and the candidates they hold

**Task:** `cc_tasks/2026-12-13_SEL-242_the_parts_sel_183_did_not_measure_are_measured_and_the_plan_gains_their_items_or_ends.md`
(task 98a44881, no addenda). **Plan:** `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md#W13`.
**Bound:** a candidate is refuted when the seconds it retires or stands in for, net of replacements, come to less than 10
test-seconds alone (the bound SEL-219, SEL-227, SEL-238, SEL-239 and SEL-240 applied). Gate-scaled figures are given
beside the alone figures.

**Verdict:** two candidates are above the bound and become plan items 13 and 14 (rows W14 and W15). They are the commit
gate's `hooks.ensure_installed`, about 220 gate test-seconds (11.45 s alone in `test_dispatch_launch.py` by itself), and
the `git status` that the branch-only `tree_state` sites run and then discard, about 147 gate test-seconds (3.21 s alone
in that file). Three candidates are refuted: release and promotion, the check-in, and the release step inside the
pass.

## Step 2: the files, by import, from the latest whole-suite gate on main

JUnit: `logs/dispatch/scheduled.gate.20261212T234622Z-4c994ffe.p53944.junit.xml` in the primary checkout. This is
the scheduled whole-suite run on main of 2026-12-12T23:46Z: 6,095 tests, 10,972 test-seconds, six workers, exit 0.
The table is `files_by_import.md`, made by `list_files.py` from the import patterns in its docstring.
- **Release and promotion** (imports `seldon.release` or `seldon.commands.release`): 8 files, 306 test-seconds (2.8 %).
  The costliest are `test_sel043_environment_window` (97.8 s; it imports the release only for the stretch),
  `test_sel172_a_tests_child_imports_the_tree_under_test` (81.3 s; not a pass), `test_sel161_...` (47.7 s),
  `test_sel127_release_pass` (35.8 s), `test_sel176_...` (27.3 s), `test_sel114_release_pin` (9.0 s) and
  `test_sel114_promotion` (6.8 s). `test_a_task_runs_on_a_release_that_holds_its_change` (SEL-236) is newer than this
  run: it has 21 tests and 5 to 8 s in each selected gate since then.
- **The check-in** (imports `seldon.core.stations`): 75 files, 3,235 test-seconds (29.5 %). The import is wide because
  the dispatcher's event names live there, so importing the module says nothing about where a file's time goes. The
  files named in the task are `test_disp001r_stations` (0.1 s), `test_friction001_stations_tree` (14.6 s) and
  `test_a_serial_pass_launches_a_build_beside_its_check_in` (55.3 s). The costliest file overall is
  `test_sel054_identity_and_controls` (499 s), which is the controls' real probe and is kept by seam 1's design.
- **`ensure_installed`** (named in the source): `test_hooks` (123.5 s), `test_desk004r_tool_commits_what_it_writes`
  (36.7 s) and `test_sel052_hook_path` (13.9 s). Its reach is wider than its importers: a change to
  `hooks.ensure_installed` selects 78 files and 6,481 s (`reach_shares.txt`, reach table 58abef3e7b1f).

## Step 3: the costliest files alone, three runs each

`run_alone.sh` runs one file in its own serial pytest process. `base_runs/runs.txt` holds each run's time and load,
`base_runs/*.junit.xml` the per-test seconds, and `alone_means.md` the sums and means.

| File | Runs (JUnit test-s) | Mean | Load (1-min, before) | Gate s (12-12) | Gate/alone |
|---|---|---|---|---|---|
| test_sel054_identity_and_controls (costliest check-in importer) | 249.01, 238.76, 242.20 | 243.32 | 14.6, 13.4, 9.5 | 499.0 | 2.05 |
| test_hooks (costliest `ensure_installed` file) | 62.77, 57.89, 59.29 | 59.98 | 13.5, 14.7, 11.6 | 123.5 | 2.06 |
| test_sel043_environment_window (costliest release importer) | 40.23, 39.99, 39.87 | 40.03 | 16.4, 13.2, 10.1 | 97.8 | 2.44 |
| test_sel127_release_pass | 24.31, 24.72, 24.84 | 24.62 | 6.6, 5.9, 6.9 | 35.8 | 1.45 |
| test_sel161_a_release_is_promoted_after_the_consumers_gate | 21.97, 22.62, 22.89 | 22.49 | 13.7, 12.4, 9.8 | 47.7 | 2.12 |
| test_sel176_an_unreadable_config_value_does_not_stop_promotion | 14.36, 14.26, 14.32 | 14.31 | 7.2, 5.9, 6.9 | 27.3 | 1.91 |

The median gate-to-alone ratio is 2.05. `candidates.py` uses it to turn gate seconds into alone seconds.

## Step 4: where a pass's time goes, by stage

`measure_plugin.py` wraps every function of `seldon.core.stations` and `seldon.commands.dispatch_stations`
(`checkin`), of `seldon.release` and `seldon.commands.release` together with the pass's release wrappers (`release`),
`hooks.ensure_installed`, `_dispatch_once` (`pass`), and `subprocess.run` of `git`, split by subcommand. It also
wraps `tree_state`, split by caller. Each group is inclusive and is charged once per outermost call. `summarise.py`
and `candidates.py` read its JSON lines.

**`tests/test_dispatch_launch.py` alone, serial** (`launch_split.*`, load 4.6 to 10.9, two runs). The files hold
the second run, which added the `tree_state` split. The first run's figures (79.77 s, 11.89 s, 1.45 s, 0.44 s) are
from its printed summary. The call phase is 76.77 s and 79.77 s. Within it:
- passes: 67.01 s;
- `ensure_installed`: **11.45 s and 11.89 s** over 46 passes, **0.249 s and 0.258 s a pass** (15 %);
- the release group: 1.30 s and 1.45 s;
- the check-in: 0.43 s and 0.44 s;
- git children: 54.96 s (72 %).

**One stub launch test** (`test_a_clean_task_is_claimed_launched_and_finished` and
`test_a_none_task_never_inherits_an_allowlist`, each in a two-test process, three runs; `stub_launch_split.*`, load
8.1 to 9.3). The call phase is 5.45 s a test. Within it:
- the pass: 5.40 s;
- git children: 2.48 s over 92.5 calls (`rev-parse` 0.77 s over 29.5 calls, `status` 0.74 s over 26, `config` 0.22 s
  over 9; the rest are `merge-base`, `show`, `check-ignore`, `ls-files`, `check-attr`, `worktree`, `diff`,
  `rev-list`, `merge` and `ls-tree`);
- `ensure_installed`: 0.268 s;
- release: 0.027 s;
- check-in: 0.007 s.

A cProfile of the first test alone (`stub_launch_cprofile.txt`, `stub_launch_callees.txt`) names the rest:
- **the stub session**, which is a child process: 1.40 s waited in `Popen.wait`, plus 0.25 s of `INIT_POLL_S`;
- **a one-time import:** `rfc3987_syntax` builds 38 Lark grammars when it is first imported, 1.51 s in the call phase
  of the first test in a process;
- **Neo4j:** the per-process test database's create and drop, 1.23 s, in fixtures. The pass's own queries are about
  0.4 s;
- **`finish_session` and the merge:** 1.6 s, mostly git.

The one-time import explains most of the gap between SEL-240's single-test-process seconds (5.7 to 6.4 s) and the same
tests inside a whole-file run (about 4.1 s each in `launch_split`).

**What no rule seam can move.** About 4.1 s is left of a stub launch test inside a file run. It is the stub session's
own process, the git children of the claim, worktree, commit, merge and finish, and the pass's graph writes. These are
the effects the test exists to check. Of the git children, two kinds are questions the pass asks on every pass and
could answer more cheaply. They are candidates 1 and 2 below.

**The share sample** (`tree_state_split.*`, eleven whole-pass files at six workers, 154 tests, 1,124.8 call-seconds,
load 10.9 to 19.1). `ensure_installed` is 59.84 s (5.3 %, 125 passes). Branch-only `tree_state` is 51.34 s (567
calls), and its `status` half is 26.24 s (2.3 %). The check-in is 11.51 s, of which `run_check` is 4.39 s and the
environment premise in `test_sel043` is 2.82 s. Release is 5.51 s.

**The wider sweep** (`sweep_split.*`, 23 files at six workers, 475 tests). In whole-pass files that are not about
release, release is 0 % to 2 % of the call phase. Most of the check-in's time is in its own tests: `run_check` is
136.0 s, 133 s of it in `test_sel076_part_a`, whose subject is the check runner.

## Step 5: the candidates

| # | Candidate | Kind | Tests it retires or stands in for | Their seconds | Saving net of replacements | Bound | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | The commit gate's `ensure_installed`, answered by a stand-in in whole-pass tests not about the hooks | port (hooks) | every pass in the 78 files that reach it, less the three files whose subject is the hooks (174.1 s), which keep it real | 0.249 s a pass alone; 3.48 % of call (median per file; 5.32 % ratio of sums) of 6,307 gate s | **220 gate s** (336 by ratio of sums; 163 to 970 at the per-file extremes); **107 to 163 s alone**; 11.45 s alone in `test_dispatch_launch.py` by itself. Less one contract test (about 0.3 s) | 10 s alone | **Above: plan item 13 (W14)** |
| 2 | The `git status` run and discarded by the seven call sites that read only `tree_state(...)["branch"]` (`_reconcile`, `_record_own_lines`, `_record_journals`, `_push`, `_commit_shared`, `_merge`, `commit_journal_append`) | port (workspace, second slice; SEL-192's measured leftover) | none retire: every pass that reaches them asks one git call fewer at each site | about 24 ms a call, 136 calls in the launch file; 2.32 % of call (median per file) of 6,344 gate s | **147 gate s** (88 to 280 at the extremes); **about 72 s alone**; 3.21 s alone in `test_dispatch_launch.py` by itself. No replacement: the change asks less | 10 s alone | **Above: plan item 14 (W15)** |
| 3 | Release and promotion: the decision claims of the release tests moved to in-process rule tests | rule | at most the 11 release tests whose claim is a decision (`alone_means.md`: five of `test_sel161`, three of `test_sel176`, three of `test_sel127`); the rest run real builds, smokes and trials, which are the subject | 8.24 s alone (16.5 gate s), at the widest reading where all 11 retire and none stays as wiring | **8.2 s alone**, less about 0.02 s of in-process tests | 10 s alone | **Refuted:** 8.2 s alone, under 10 s, even if every decision test retires |
| 4 | The release step inside a pass, answered by a stand-in in whole-pass tests not about release | port (release) | every pass's `_release_step`, `_release_trial` and `_config_readable_again` | 0.33 % of call (median), 21 gate s, about 10 s alone. Nearly all of it is `_config_readable_again`'s `config_path`: the pass's first ask of the git common directory (25 ms), which SEL-192's per-pass memo hands to every later `config_path` (`stub_launch_callees.txt`: `_release_step`'s `config_path` is 0.000 s) | **about 0.002 s a pass**: a stand-in moves the 25 ms to the next `config_path`, it does not remove it | 10 s alone | **Refuted:** the seconds move, they are not saved |
| 5 | The check-in: the stations answered by a stand-in in whole-pass tests not about them | port (stations) | the stations' in-pass time less `run_check` (the Part's declared check command; no in-process stand-in can run a shell check, and seam 1 ruled out recorded answers) and `parts_in_merge` (the Parts the scenario declares) | 0.14 % of call (median), 0.19 % by ratio of sums, of 6,667 gate s; 0.007 s a stub launch pass; 0.43 s alone in the launch file | **10 gate s (13 by ratio of sums), 5 to 6 s alone** | 10 s alone | **Refuted:** about 5 to 6 s alone, under 10 s. With `run_check` counted as well, the stations' in-pass time is 0.64 % of call, about 39 gate s and 19 s alone. That time is the declared checks' own commands, which no seam stands in for |

Candidate 1's figure assumes that a stand-in costs nothing and that every pass outside the three hook files can take
it. The task that files it re-reads its numbers first (the plan's rule) and keeps the real `ensure_installed` in every
test that asserts an install, a refusal for a missing hook, or a hook commit.

Candidate 2 changes the pass for production as well: about 0.2 s fewer of git on each launching pass. The branch is
`rev-parse --abbrev-ref HEAD`, which `tree_state` already asks first. The seven sites discard the `dirty` and
`dirty_paths` that its `status` computes. SEL-192 measured this and left it (`docs/evidence/sel192/before_after.md:89`:
"`tree_state` callers that read only `["branch"]`. There are seven call sites"; plan item 3's last line).

The order follows the saving, 220 s before 147 s.

## What was not measured, and why

- **Neo4j** in a pass is about 0.4 s of a stub launch, and graph writes are a pass's effect. It is not a candidate
  here.
- **The one-time `rfc3987_syntax` import** (1.5 s) is paid once per process, about six times a gate (9 s). That is
  under the bound, and it is not dispatcher code.
- **The whole suite** was not run, and the reach table was not re-recorded (the task forbids both).

## Departure from the task text

The task gives the new rows' Origin as `added by SEL-242 from its measurement`. Factory's plan reader accepts only
`plan` or `^added by \S+ from \S+'s RESULT$` (`~/GitHub/factory/scripts/plans.yaml:49`; SEL-234). The rows therefore
carry `added by SEL-242 from SEL-242's RESULT`, which says the same thing in the form the reader takes.
