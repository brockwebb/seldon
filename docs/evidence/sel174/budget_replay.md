# SEL-174R: the long run, the budget's range, and the experiment

**Task:** `cc_tasks/2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does.md`
(ADDENDA 01 to 03). **Decision:** `docs/design/AD-034_ADDENDUM_34_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest.md`.
**Data:** `data/` (made by `tools/long_run.py`, `tools/seed_plans.py`, `tools/budget_replay.py`; see `README.md`).
No model call was made and no test was run to make any number here: tokens 0.

**Units.** A test file's cost is its unit seconds in the reach table (`state/reach_table.json.gz`, recorded on
38a53fb0): one pytest process per file, measured by the recorder. The 322 files total 18,682 unit-seconds. Against the
39 whole-suite JUnit files the record holds, a file's table seconds are a median 1.6 times its test-seconds (10th to
90th percentile 1.04 to 6.15): the table counts the process start-up a JUnit does not. Gate wall seconds are predicted
as unit-seconds times **0.171**, the record's median wall seconds per unit-second over its 48 passing scoped gates
(R56's own estimate; range 0.117 to 0.684, so it is a coarse estimate, which R59's monitor watches).

## 1. The long run (ADDENDUM 01 section 1.2)

| record | what | as far back as |
|---|---|---|
| `gate_run` events | 126 (31 not green: merge gate 14, Stop gate 10, by hand 7) | 2026-11-21 |
| per-test JUnit files | 76 (39 of the whole suite: wall 1,049 to 3,611 s) | 2026-11-27 |
| main's fast-forward merges | 152, each planned by the built planner (128 change code) | 2026-11-06 |

- **Per test file, run time.** Table seconds: median 17.9, mean 58.0, largest `test_dispatch_parallel` 826 and
  `test_dispatch_launch` 823. Across the 39 whole-suite runs a file's run time varies with a median coefficient of
  variation of 0.30 (90th percentile 0.47): load moves it.
- **Per test file, failure history.** 60 distinct files failed in the record, 78 failures in all. One file holds 13:
  `test_dispatch_parallel` (merge gate 6, Stop gate 4, by hand 3), the `union_merge` flake SEL-078 diagnosed. Every
  other file failed once or twice. None of the five files that fail in any clone (SEL-175) failed in a recorded gate.
- **Per merge, selected test-seconds.** Of the 128 code changes, 26 plans are full by R32's named causes
  (`gate_config_changed` 8, `slice_tests_missing` 8 on old trees whose slices named files that did not exist yet,
  `full_path` 4, `coverage_forced` 3, `conftest` 3). A budget never touches a full plan. The other 102:

| statistic | unit-seconds |
|---|---|
| mean (the centre line) | 9,098 |
| median | 10,835 |
| 10th, 25th, 75th, 90th percentile | 1,399; 2,701; 13,048; 15,339 |
| range | 0 to 17,676 |
| mean moving range | 5,998 |
| natural process limits (mean ± 2.66 × mean moving range) | -6,855 to 25,052 |

**Shape: two humps.** 26 changes at 0 to 3,000 unit-seconds, 64 at 9,000 to 17,676, 12 between. The upper hump is the
changes that reach the dispatcher pass, which most test files drive (SEL-169 note section 6.2).

**The range.** Floored at 0 and capped at the suite, the limits hold every value a budget can take: 0 to 18,682.
Shewhart's limits say where common-cause variation ends, and here it does not end inside the parameter's domain. So the
statistics bound the range and do not choose the point. **The point is the centre line, 9,098**, for the reason in
ADDENDUM 34 section 3: it caps the changes above the process average (64 of the 102) and leaves the lower hump as it is.

**The recent window (drift).** The 7 days to 2026-12-07T11:13 EST: 77 scoped code changes, centre 9,416, median
11,980, limits -8,560 to 27,393. The recent centre is inside the long run's limits: no drift.

## 2. The experiment: SEL-169's seeds (ADDENDUM 01 section 2; ADDENDUM 03)

**Seeds on the current tree (ADDENDUM 03 item 1).** Option (b) was taken: S16's failing set is
`test_sel034_terminal_task_stops_session` plus the seven files SEL-172 found red reproducibly with S16 alone
(`test_disp002_breaker`, `test_dispatch_parallel_held`, `test_sel040_interrupted_session_resumed`,
`test_sel111_completion_reads_the_merged_launch`, `test_sel111_return_closes_at_merge`, `test_sel114_supervisor_lost`,
`test_sel127_release_pass`). The current table selects all eight for S16 (16 files selected). Every other seed's set is
SEL-169's judging, which SEL-172 says S16 alone changed. The selection misses no failing file of any seed
(`data/seed_plans.json`).

**Load-only files (ADDENDUM 03 item 2), counted in neither column:** `test_dispatch_notify`,
`test_sel013r_answers_files_its_return`, `test_sel042_stopped_session_never_merges`,
`test_sel066_part_a_filing_governed_commits_and_protected_paths` (load-sensitive under Luo 2014's taxonomy).

**No test was run in a clone**, so ADDENDUM 03 item 3's fetch and set-asides were not needed: the seeds' plans are
the planner's, and their failing files are the judged sets.

**Method.** Each seed's plan goes through `gate_budget.apply` with a record of one full gate an hour before and no
failure, so nothing is promoted by Wf or We: the conservative reading. "Caught before merge" is the budgeted plan, in
the planner's own order, holding at least one test file the seed breaks. "Expected" is the same over 2,000 other
orders. "Failing files left out" are found after merge by the scheduled run.

| budget (unit-s) | share of the suite | seeds caught before merge (of 22) | expected over orders | failing files left out (of 536) |
|---|---|---|---|---|
| 1,000 | 5% | 21 (S17 missed: 4 failing of 66 selected) | 21.66 | 418 |
| 2,000 | 11% | 22 | 21.86 | 381 |
| 4,670 | 25% | 22 | 21.98 | 294 |
| 6,500 | 35% | 22 | 21.99 | 245 |
| **9,098 (chosen)** | **49%** | **22** | **22.00** | **150** |
| 10,835 | 58% | 22 | 22.00 | 97 |
| 12,000 | 64% | 22 | 22.00 | 73 |

At 9,098 the budget binds on 9 seeds (S01, S04, S05, S07, S13, S14, S15, S17, S21), and each still runs a failing
file: the seeds that select most files are the ones that break most (S14 and S15 break all 118 they select).

## 3. The experiment: the week's merges

**Method.** The 77 scoped and 8 full code merges of the 7 days to the newest merge, in order, each through
`gate_budget.apply`. Wf reads the real recorded failures; We reads a simulated record: a full gate at the week's start
and every 86,400 s (R38's `full_every_s`), and each merge's own planned files at its merge. Wf = 12 h, We = 48 h.

| budget (unit-s) | binding (of 77) | file-runs left out (week) | mean predicted gate wall (s) | median | worst |
|---|---|---|---|---|---|
| none | 0 | 0 | 1,609 | 2,047 | 3,020 |
| 1,000 | 73 | 6,928 | 213 | 171 | 1,830 |
| 2,000 | 59 | 6,227 | 352 | 341 | 1,830 |
| 4,670 | 50 | 4,671 | 665 | 798 | 1,830 |
| 6,500 | 50 | 3,680 | 860 | 1,110 | 1,830 |
| **9,098** | **49** | **2,386** | **1,132** | **1,553** | **1,830** |
| 10,835 | 43 | 1,613 | 1,303 | 1,850 | 1,851 |
| 12,000 | 38 | 1,055 | 1,407 | 2,009 | 2,050 |

The worst at every budget up to 9,098 is one merge (269c8ce6, 2026-12-05T00:59 EST) whose always-run set was 10,708
unit-seconds: files that failed in the record within the 12 hours before it. That is Elbaum's priority 1 doing what it
says. The always-run set's median over the week is 94 unit-seconds.

**Gate minutes, before and after, for the week's merges.** Before (no budget, predicted): mean 26.8 min, median 34.1,
worst 50.3. After, at 9,098: mean 18.9 min, median 25.9, worst 30.5. The actual recorded gates of those merges were
mostly full or slice-scoped (SEL-171's selection switched on 2026-12-06), so the like-for-like comparison is the
predicted one; R59's monitor records the actual once the budget is on.

## 4. The hypothesis against the result (ADDENDUM 34 section 5)

| | predicted | result | refuted? |
|---|---|---|---|
| H1: mean predicted wall, budgeted over unbudgeted | at most 0.80 (the long run predicts 0.74) | 1,132 / 1,609 = 0.70 | no |
| H1: every merge's predicted wall inside 0 to 2,627 s | inside | worst 1,830 s | no |
| H2: seeds caught before merge | at least 21 of 22 | 22 of 22 (expected 22.00) | no |
| failing files found only after merge | reported | 150 of 536 | (not bounded) |

Neither half is refuted, so ADDENDUM 01's condition for switching it on holds. Under ADDENDUM 02 the switch-on is its
own change after the release that holds this code is promoted (SEL-174R's RESULT gives it).
