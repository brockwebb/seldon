# Silent intervals, 2026-11-29T19:56:10Z to 2026-12-13T19:56:10Z

Written by `scripts/silent_intervals.py count` (FAC-163 Part A step 2). Every row is in `silent_intervals.csv` beside this file. Hours of different kinds overlap (a blocked task with a kept branch is in both); the union counts each hour of one task, or of one dispatcher, once.

## The headline (silent kinds only)

- intervals: 582; hours summed over kinds: 3235.2; hours as a union per task or dispatcher: 2735.9

| who found it | intervals | hours |
|---|---:|---:|
| ended with no person (the dispatcher, the tick or a check-in) | 417 | 1753.5 |
| still open | 7 | 867.9 |
| a person or a Desktop thread | 119 | 566.9 |
| not recorded | 39 | 48.4 |

## Who ended a row: read from the session (FAC-193)

- 576 enders read from the session that wrote the ending event; 24 from the actor string alone (the session resolved to nothing): a session (not dispatched: a Desktop or Claude Code thread) 22; the decision register 2

## Blocked: no replay open, or one open (FAC-184)

- 152 blocked intervals (declared holds left out), 52 with a replay of the kept branch registered inside them: 1027.9 h with no replay open, 400.9 h while one was open

## By kind (task_blocked here includes declared holds; the headline does not)

| kind | silent | n | hours | median h | p80 h | max h | open | ended with no person (h) | ended by a person or a Desktop thread (h) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dispatcher_no_pass | no | 153 | 101.0 | 0.49 | 0.86 | 10.34 | 0 | 101.0 | 0 |
| dispatcher_refused_every_pass | yes | 67 | 45.2 | 0.12 | 0.29 | 13.56 | 0 | 44.8 | 0.4 |
| duplicate_replay | yes | 14 | 29.5 | 0.67 | 2.81 | 10.77 | 0 | 0 | 0 |
| filing_unanswered | no | 164 | 7185.2 | 45.39 | 74.25 | 333.16 | 9 | 6160.4 | 81.1 |
| idle_slot_with_candidates | yes | 43 | 46.4 | 0.31 | 0.95 | 14.6 | 1 | 37.8 | 7.3 |
| kept_branch_no_replay | yes | 90 | 309.7 | 0.67 | 4.06 | 41.04 | 0 | 214.2 | 95.4 |
| kept_work_not_landed | yes | 51 | 397.2 | 4.3 | 10.79 | 31.39 | 0 | 139.1 | 258.1 |
| known_failing_check_launch | yes | 23 | 18.2 | 0.35 | 1.19 | 5.94 | 0 | 0 | 0 |
| merged_landed_nothing | yes | 3 | 300.5 | 3.24 | 294.18 | 294.18 | 1 | 0 | 6.4 |
| nothing_eligible_work_refused | yes | 18 | 61.2 | 0.64 | 7.5 | 16.84 | 1 | 53.4 | 0.3 |
| queue_not_moving | no | 972 | 476.3 | 0.1 | 0.13 | 247.58 | 1 | 113.0 | 362.7 |
| task_blocked | yes | 201 | 3780.6 | 3.32 | 17.41 | 336.0 | 11 | 793.2 | 898.3 |
| task_refused | yes | 94 | 550.7 | 0.28 | 13.89 | 43.36 | 0 | 533.3 | 17.3 |
| waits_on_dead_predecessor | yes | 27 | 47.8 | 1.04 | 3.22 | 8.19 | 0 | 14.4 | 33.3 |

## By reason within each silent kind (hours)

- **dispatcher_refused_every_pass**: seldon usage_limit 15.8; factory usage_limit 15.7; factory environment_in_flight 9.4; critical-thinking-ai environment_in_flight 1.7; seldon environment_in_flight 1.3; factory parallel_not_opted_in 0.9
- **idle_slot_with_candidates**: seldon predecessor 17 14.6; seldon predecessor 87 7.6; factory waits_on_unsatisfied 85 3.8; factory premise_waiting 26 3.1; seldon ooda_blocked 46 2.1; factory waits_on_unsatisfied 2 2.1
- **nothing_eligible_work_refused**: critical-thinking-ai waits_on_unsatisfied 273 16.8; critical-thinking-ai waits_on_unsatisfied 109 10.2; squiddy predecessor_unfinished 97 8.3; critical-thinking-ai predecessor_unfinished 258 7.5; critical-thinking-ai waits_on_unsatisfied 56 5.4; squiddy dirty_tree 165 4.7
- **task_refused**: factory waits_on_unsatisfied 198.0; squiddy governing_unverified 121.8; critical-thinking-ai waits_on_unsatisfied 73.6; seldon dirty_tree 31.8; seldon governing_unverified 31.7; seldon waits_on_unsatisfied 22.7
- **task_blocked**: squiddy return_unfiled 481.6; seldon return_unfiled 167.0; seldon merge_blocked:regate_red 129.7; factory session_failed 111.1; ai-readiness-kg merge_blocked:ungated 95.2; critical-thinking-ai merge_blocked:regate_red 92.0
- **kept_branch_no_replay**: seldon merge_blocked 94.5; critical-thinking-ai merge_blocked 62.7; ai-readiness-kg merge_blocked 46.7; factory hard_stopped 28.9; factory merge_blocked 27.2; squiddy stop_gate_unpassed 23.0
- **merged_landed_nothing**: seldon scoped: task_records 294.2; squiddy it recorded no Part 6.4
- **waits_on_dead_predecessor**: seldon predecessor cannot finish 25.6; factory predecessor cannot finish 10.4; squiddy predecessor cannot finish 8.8; critical-thinking-ai predecessor cannot finish 2.9
- **duplicate_replay**: squiddy worktree-jazzy-juggling-tome 10.8; squiddy worktree-rosy-dancing-platypus 9.4; seldon worktree-twinkly-herding-teacup 3.6; seldon worktree-jiggly-pondering-nautilus 2.1; hazbrief-mcp worktree-replicated-frolicking-sparkle 1.3; squiddy worktree-misty-splashing-stonebraker 1.2
- **known_failing_check_launch**: squiddy python -m squiddy.kitpass record-pass --checkout . 7.9; critical-thinking-ai grep -q "^EXIT=0" docs/evidence/ctai033/step4f_val 1.8; critical-thinking-ai grep -q "^EXIT=0" docs/evidence/ctai033/step4e_rel 1.8; squiddy test -f docs/evidence/sq186/measure.md 1.2; squiddy python -m pytest tests/test_sq186_entry_ocr.py -q  1.2; squiddy test -f cc_tasks/2026-12-03_SQ-186_one_entry_is_re 1.2
- **kept_work_not_landed**: seldon regate_red 148.5; critical-thinking-ai regate_red 72.8; squiddy uncommitted_changes 67.6; factory regate_red 46.8; seldon register_invalid 25.2; squiddy spec_modified 17.6

## Filings no task names (ADDENDUM 01 item 3): the oldest open one per repository

| repository | open unanswered | oldest (h) | file |
|---|---:|---:|---|
| critical-thinking-ai | 2 | 333.158 | 2026-11-29_filing_from_factory_the_hive_pair_and_grant_premise_use_python_and_factory_relative_paths.md |
| factory | 1 | 127.347 | 2026-12-08_filing_from_seldon_recall_at_the_point_of_use_shown_as_a_function_with_its_readings.md |
| hazbrief-mcp | 1 | 123.231 | 2026-12-08_filing_from_seldon_89_live_page_tests_assemble_a_whole_brief_each_and.md |
| seldon | 3 | 20.269 | 2026-12-12_filing_from_factory_a_task_renumbered_at_filing_keeps_its_old_number_in_its_lowercase_paths.md |
| squiddy | 2 | 18.969 | 2026-12-12_filing_from_icsp_notebook_w3c_skos_reference_is_a_work_to_admit.md |

## factory's slots since 2026-12-01T11:51:13Z (296.08 h; ADDENDUM 02)

| build tasks running | hours | share |
|---|---:|---:|
| 0 | 164.95 | 0.557 |
| 0 with build waiting | 68.71 | 0.232 |
| 1 | 10.14 | 0.034 |
| 1 with build waiting | 30.52 | 0.103 |
| 2 | 4.18 | 0.014 |
| 2 with build waiting | 17.57 | 0.059 |

## Task files with neither an Exclusive nor a Touches line (ADDENDUM 02)

| repository | open files | open with neither | closed files | closed with neither | of those, by `seldon cc return` |
|---|---:|---:|---:|---:|---:|
| aacps-ai-policy | 1 | 0 | 20 | 7 | 4 |
| ai-readiness-kg | 6 | 1 | 234 | 224 | 0 |
| arnold | 11 | 7 | 185 | 181 | 0 |
| critical-thinking-ai | 6 | 0 | 168 | 15 | 14 |
| factory | 8 | 0 | 907 | 44 | 41 |
| hazbrief-mcp | 1 | 0 | 282 | 102 | 16 |
| icsp_notebook | 11 | 6 | 248 | 243 | 0 |
| seldon | 26 | 0 | 450 | 34 | 4 |
| squiddy | 19 | 0 | 374 | 98 | 3 |

## What was read

| repository | event store | pass log | finished passes read | of them not classed (`unknown`) | pass-log files not opened |
|---|---|---|---:|---:|---:|
| aacps-ai-policy | read (21 tasks) | 3870 passes from 2026-11-29T13:58:04Z | 3799 | 0 | 0 |
| ai-readiness-kg | read (358 tasks) | 3788 passes from 2026-11-29T14:01:04Z | 3717 | 0 | 0 |
| arnold | read (209 tasks) | 3543 passes from 2026-11-30T21:38:05Z (starts inside the window) | 3543 | 0 | 0 |
| critical-thinking-ai | read (174 tasks) | 2196 passes from 2026-11-29T15:45:18Z | 2191 | 0 | 0 |
| factory | read (935 tasks) | 2473 passes from 2026-11-29T14:25:00Z | 2451 | 0 | 0 |
| hazbrief-mcp | read (305 tasks) | 3264 passes from 2026-11-29T14:44:45Z | 3258 | 0 | 0 |
| icsp_notebook | read (335 tasks) | none (pass kinds not counted) | 0 | 0 | 0 |
| seldon | read (589 tasks) | 1481 passes from 2026-11-29T16:42:12Z | 1478 | 6 | 0 |
| squiddy | read (427 tasks) | 1807 passes from 2026-11-29T14:28:56Z | 1801 | 0 | 0 |
