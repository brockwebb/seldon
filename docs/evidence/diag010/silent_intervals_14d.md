# Silent intervals, 2026-11-29T03:02:24Z to 2026-12-13T03:02:24Z

Written by `scripts/silent_intervals.py count` (FAC-163 Part A step 2). Every row is in `silent_intervals.csv` beside this file. Hours of different kinds overlap (a blocked task with a kept branch is in both); the union counts each hour of one task, or of one dispatcher, once.

## The headline (silent kinds only)

- intervals: 604; hours summed over kinds: 3436.6; hours as a union per task or dispatcher: 2691.0

| who found it | intervals | hours |
|---|---:|---:|
| ended with no person (the dispatcher, the tick or a check-in) | 430 | 1873.1 |
| still open | 13 | 854.3 |
| a person or a Desktop thread | 121 | 659.9 |
| not recorded | 40 | 50.8 |

## Who ended a row: read from the session (FAC-193)

- 633 enders read from the session that wrote the ending event; 3 from the actor string alone (the session resolved to nothing): a session (not dispatched: a Desktop or Claude Code thread) 2; the decision register 1

## Blocked: no replay open, or one open (FAC-184)

- 163 blocked intervals (declared holds left out), 55 with a replay of the kept branch registered inside them: 994.7 h with no replay open, 397.5 h while one was open

## By kind (task_blocked here includes declared holds; the headline does not)

| kind | silent | n | hours | median h | p80 h | max h | open | ended with no person (h) | ended by a person or a Desktop thread (h) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dispatcher_no_pass | no | 151 | 100.7 | 0.49 | 0.86 | 10.34 | 0 | 100.7 | 0 |
| dispatcher_refused_every_pass | yes | 58 | 44.3 | 0.15 | 0.4 | 13.56 | 0 | 43.9 | 0.4 |
| duplicate_replay | yes | 15 | 31.8 | 0.76 | 2.81 | 10.77 | 0 | 0 | 0 |
| filing_unanswered | no | 203 | 7302.5 | 25.59 | 72.22 | 316.26 | 14 | 6072.1 | 81.1 |
| idle_slot_with_candidates | yes | 39 | 44.0 | 0.31 | 0.99 | 14.6 | 0 | 36.5 | 7.3 |
| kept_branch_no_replay | yes | 102 | 332.0 | 0.69 | 3.5 | 41.04 | 1 | 236.5 | 95.4 |
| kept_work_not_landed | yes | 60 | 628.3 | 5.51 | 16.81 | 64.21 | 2 | 245.7 | 351.0 |
| known_failing_check_launch | yes | 24 | 18.8 | 0.36 | 1.19 | 5.94 | 0 | 0 | 0 |
| merged_landed_nothing | yes | 3 | 283.7 | 3.24 | 277.29 | 277.29 | 1 | 0 | 6.4 |
| nothing_eligible_work_refused | yes | 16 | 45.2 | 0.56 | 4.71 | 16.84 | 0 | 44.9 | 0.3 |
| queue_not_moving | no | 933 | 200.2 | 0.1 | 0.15 | 42.59 | 0 | 154.9 | 45.4 |
| task_blocked | yes | 212 | 3659.5 | 3.27 | 14.64 | 336.0 | 16 | 776.9 | 898.3 |
| task_refused | yes | 96 | 564.3 | 0.4 | 12.68 | 43.36 | 0 | 547.0 | 17.3 |
| waits_on_dead_predecessor | yes | 28 | 52.0 | 1.18 | 3.22 | 8.19 | 0 | 18.7 | 33.3 |

## By reason within each silent kind (hours)

- **dispatcher_refused_every_pass**: seldon usage_limit 15.8; factory usage_limit 15.7; factory environment_in_flight 8.5; critical-thinking-ai environment_in_flight 1.6; seldon environment_in_flight 1.3; factory parallel_not_opted_in 0.9
- **idle_slot_with_candidates**: seldon predecessor 17 14.6; seldon predecessor 87 7.6; factory waits_on_unsatisfied 85 3.8; factory premise_waiting 26 3.1; seldon ooda_blocked 46 2.1; factory waits_on_unsatisfied 2 2.1
- **nothing_eligible_work_refused**: critical-thinking-ai waits_on_unsatisfied 273 16.8; critical-thinking-ai waits_on_unsatisfied 109 10.2; critical-thinking-ai waits_on_unsatisfied 56 5.4; squiddy dirty_tree 165 4.7; seldon premise_false 102 2.7; critical-thinking-ai waits_on_unsatisfied 26 2.2
- **task_refused**: factory waits_on_unsatisfied 206.0; squiddy governing_unverified 121.8; critical-thinking-ai waits_on_unsatisfied 73.6; seldon dirty_tree 31.8; seldon governing_unverified 31.7; seldon waits_on_unsatisfied 22.7
- **task_blocked**: squiddy return_unfiled 447.8; seldon return_unfiled 167.0; seldon merge_blocked:regate_red 129.7; factory session_failed 94.2; critical-thinking-ai merge_blocked:regate_red 92.2; ai-readiness-kg merge_blocked:ungated 78.3
- **kept_branch_no_replay**: seldon merge_blocked 93.1; critical-thinking-ai merge_blocked 62.9; ai-readiness-kg merge_blocked 46.7; factory merge_blocked 41.8; factory hard_stopped 34.2; squiddy stop_gate_unpassed 23.0
- **merged_landed_nothing**: seldon scoped: task_records 277.3; squiddy it recorded no Part 6.4
- **waits_on_dead_predecessor**: seldon predecessor cannot finish 25.6; factory predecessor cannot finish 14.6; squiddy predecessor cannot finish 8.8; critical-thinking-ai predecessor cannot finish 2.9
- **duplicate_replay**: squiddy worktree-jazzy-juggling-tome 10.8; squiddy worktree-rosy-dancing-platypus 9.4; seldon worktree-twinkly-herding-teacup 3.6; factory worktree-snuggly-tinkering-frog 2.3; seldon worktree-jiggly-pondering-nautilus 2.1; hazbrief-mcp worktree-replicated-frolicking-sparkle 1.3
- **known_failing_check_launch**: squiddy python -m squiddy.kitpass record-pass --checkout . 7.9; critical-thinking-ai grep -q "^EXIT=0" docs/evidence/ctai033/step4e_rel 1.8; critical-thinking-ai grep -q "^EXIT=0" docs/evidence/ctai033/step4f_val 1.8; squiddy test -f cc_tasks/2026-12-03_SQ-186_one_entry_is_re 1.2; squiddy python -m pytest tests/test_sq186_entry_ocr.py -q  1.2; squiddy test -f docs/design/2026-12-04_DN-050_ADDENDUM_11_ 1.2
- **kept_work_not_landed**: seldon regate_red 207.8; critical-thinking-ai regate_red 115.5; squiddy uncommitted_changes 67.6; seldon register_invalid 64.3; ai-readiness-kg ungated 55.5; factory regate_red 50.7

## Filings no task names (ADDENDUM 01 item 3): the oldest open one per repository

| repository | open unanswered | oldest (h) | file |
|---|---:|---:|---|
| ai-readiness-kg | 1 | 20.005 | 2026-12-12_filing_from_factory_two_live_model_tests_open_the_tracked_event_store_so_its_cut_over_waits.md |
| critical-thinking-ai | 2 | 316.262 | 2026-11-29_filing_from_factory_the_hive_pair_and_grant_premise_use_python_and_factory_relative_paths.md |
| factory | 2 | 110.451 | 2026-12-08_filing_from_seldon_recall_at_the_point_of_use_shown_as_a_function_with_its_readings.md |
| hazbrief-mcp | 1 | 106.335 | 2026-12-08_filing_from_seldon_89_live_page_tests_assemble_a_whole_brief_each_and.md |
| seldon | 3 | 86.189 | 2026-12-09_filing_from_factory_a_candidate_whose_only_unmet_criterion_is_its_pred.md |
| squiddy | 5 | 67.636 | 2026-12-10_critical_thinking_ai_ctai_099_the_next_assess_drops_a_reopened_entry_s.md |

## factory's slots since 2026-12-01T11:51:13Z (279.19 h; ADDENDUM 02)

| build tasks running | hours | share |
|---|---:|---:|
| 0 | 163.41 | 0.585 |
| 0 with build waiting | 53.36 | 0.191 |
| 1 | 10.14 | 0.036 |
| 1 with build waiting | 30.52 | 0.109 |
| 2 | 4.18 | 0.015 |
| 2 with build waiting | 17.57 | 0.063 |

## Task files with neither an Exclusive nor a Touches line (ADDENDUM 02)

| repository | open files | open with neither | closed files | closed with neither | of those, by `seldon cc return` |
|---|---:|---:|---:|---:|---:|
| aacps-ai-policy | 0 | 0 | 20 | 7 | 4 |
| ai-readiness-kg | 4 | 1 | 234 | 224 | 0 |
| arnold | 11 | 7 | 185 | 181 | 0 |
| critical-thinking-ai | 5 | 0 | 164 | 15 | 14 |
| factory | 26 | 0 | 834 | 44 | 41 |
| hazbrief-mcp | 1 | 0 | 282 | 102 | 16 |
| icsp_notebook | 11 | 7 | 243 | 238 | 0 |
| seldon | 32 | 0 | 430 | 34 | 4 |
| squiddy | 25 | 0 | 364 | 98 | 3 |

## What was read

| repository | event store | pass log | finished passes read | of them not classed (`unknown`) | pass-log files not opened |
|---|---|---|---:|---:|---:|
| aacps-ai-policy | read (20 tasks) | 3866 passes from 2026-11-28T21:06:10Z | 3795 | 0 | 0 |
| ai-readiness-kg | read (356 tasks) | 3789 passes from 2026-11-28T21:03:27Z | 3717 | 0 | 0 |
| arnold | read (209 tasks) | 3341 passes from 2026-11-30T21:38:05Z (starts inside the window) | 3341 | 0 | 0 |
| critical-thinking-ai | read (169 tasks) | 2135 passes from 2026-11-28T21:04:04Z | 2063 | 0 | 0 |
| factory | read (875 tasks) | 2460 passes from 2026-11-28T21:02:56Z | 2424 | 0 | 0 |
| hazbrief-mcp | read (305 tasks) | 3195 passes from 2026-11-28T21:05:59Z | 3124 | 0 | 0 |
| icsp_notebook | read (324 tasks) | none (pass kinds not counted) | 0 | 0 | 0 |
| seldon | read (575 tasks) | 1406 passes from 2026-11-28T21:05:17Z | 1335 | 6 | 0 |
| squiddy | read (423 tasks) | 1766 passes from 2026-11-28T21:04:39Z | 1693 | 0 | 0 |
