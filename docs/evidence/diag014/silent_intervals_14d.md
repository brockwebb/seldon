# Silent intervals, 2026-12-11T21:00:00Z to 2026-12-25T21:00:00Z

Written by `scripts/silent_intervals.py count` (FAC-163 Part A step 2). Every row is in `silent_intervals.csv` beside this file. Hours of different kinds overlap (a blocked task with a kept branch is in both); the union counts each hour of one task, or of one dispatcher, once.

## The headline (silent kinds only)

- intervals: 438; hours summed over kinds: 2383.3; hours as a union per task or dispatcher: 2198.0

| who found it | intervals | hours |
|---|---:|---:|
| ended with no person (the dispatcher, the tick or a check-in) | 387 | 1261.2 |
| still open | 8 | 1013.1 |
| a person or a Desktop thread | 36 | 103.9 |
| not recorded | 7 | 5.1 |

## Who ended a row: read from the session (FAC-193)

- 276 enders read from the session that wrote the ending event; 28 from the actor string alone (the session resolved to nothing): a session (not dispatched: a Desktop or Claude Code thread) 23; the decision register 3; closed (completed) by a session (not dispatched: a Desktop or Claude Code thread) 2

## Blocked: no replay open, or one open (FAC-184)

- 89 blocked intervals (declared holds left out), 18 with a replay of the kept branch registered inside them: 1279.5 h with no replay open, 150.1 h while one was open

## By kind (task_blocked here includes declared holds; the headline does not)

| kind | silent | n | hours | median h | p80 h | max h | open | ended with no person (h) | ended by a person or a Desktop thread (h) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dispatcher_no_pass | no | 221 | 158.3 | 0.47 | 0.96 | 4.13 | 0 | 158.3 | 0 |
| dispatcher_refused_every_pass | yes | 116 | 48.1 | 0.1 | 0.19 | 13.56 | 1 | 46.5 | 1.3 |
| duplicate_replay | yes | 2 | 0.8 | 0.41 | 0.46 | 0.46 | 0 | 0 | 0 |
| filing_unanswered | no | 139 | 4166.0 | 24.85 | 31.77 | 336.0 | 30 | 2655.8 | 445.2 |
| idle_slot_with_candidates | yes | 29 | 39.8 | 0.45 | 1.42 | 14.6 | 0 | 35.5 | 2.5 |
| kept_branch_no_replay | yes | 56 | 115.4 | 1.19 | 2.68 | 25.5 | 0 | 102.1 | 13.4 |
| kept_work_not_landed | yes | 38 | 158.6 | 2.29 | 5.03 | 28.48 | 1 | 100.6 | 33.1 |
| known_failing_check_launch | yes | 2 | 2.4 | 1.21 | 1.24 | 1.24 | 0 | 0 | 0 |
| nothing_eligible_work_refused | yes | 49 | 479.5 | 1.61 | 10.62 | 152.89 | 1 | 430.4 | 38.5 |
| queue_not_moving | no | 654 | 105.0 | 0.09 | 0.12 | 17.96 | 1 | 59.0 | 45.9 |
| task_blocked | yes | 111 | 4555.6 | 1.5 | 9.33 | 336.0 | 11 | 1459.8 | 1176.1 |
| task_refused | yes | 53 | 103.9 | 0.13 | 0.87 | 39.43 | 0 | 103.3 | 0.6 |
| waits_on_dead_predecessor | yes | 4 | 5.2 | 0.66 | 3.55 | 3.55 | 0 | 1.6 | 3.6 |

## By reason within each silent kind (hours)

- **dispatcher_refused_every_pass**: seldon usage_limit 15.8; factory usage_limit 15.7; factory environment_in_flight 10.3; icsp_notebook api_key_present 2.5; critical-thinking-ai environment_in_flight 1.7; seldon environment_in_flight 0.6
- **idle_slot_with_candidates**: seldon predecessor 17 14.6; seldon predecessor 87 7.6; critical-thinking-ai predecessor_unfinished 72 2.5; critical-thinking-ai predecessor_unfinished 84 2.3; seldon predecessor 4 1.8; factory premise_waiting 33 1.4
- **nothing_eligible_work_refused**: icsp_notebook predecessor_unfinished 1757 152.9; icsp_notebook predecessor_unfinished 631 58.5; critical-thinking-ai predecessor_unfinished 996 32.0; squiddy predecessor_unfinished 322 30.2; critical-thinking-ai predecessor_unfinished 792 24.6; critical-thinking-ai predecessor_unfinished 856 20.0
- **task_refused**: factory waits_on_unsatisfied 43.0; critical-thinking-ai dirty_tree 39.4; critical-thinking-ai waits_on_unsatisfied 13.3; factory dirty_tree 5.9; seldon waits_on_unsatisfied 1.3; factory premise_false 0.5
- **task_blocked**: squiddy return_unfiled 676.7; icsp_notebook session_stopped 284.1; ai-readiness-kg merge_blocked:ungated 200.1; factory session_failed 93.1; factory session_stopped:pre 29.8; factory session_stopped 22.5
- **kept_branch_no_replay**: seldon merge_blocked 25.6; ai-readiness-kg merge_blocked 25.5; critical-thinking-ai merge_blocked 20.0; factory merge_blocked 18.9; arnold merge_blocked 16.7; arnold stop_gate_unpassed 3.7
- **waits_on_dead_predecessor**: squiddy predecessor cannot finish 3.6; factory predecessor cannot finish 1.0; critical-thinking-ai predecessor cannot finish 0.6
- **duplicate_replay**: arnold worktree-foamy-soaring-wind 0.5; factory worktree-generic-crunching-taco 0.4
- **known_failing_check_launch**: squiddy python -m squiddy.kitpass status --checkout . 2.4
- **kept_work_not_landed**: seldon regate_red 56.9; seldon register_invalid 30.4; arnold ungated 27.8; critical-thinking-ai regate_red 19.2; factory regate_red 18.8; arnold regate_red 5.3

## Filings no task names (ADDENDUM 01 item 3): the oldest open one per repository

| repository | open unanswered | oldest (h) | file |
|---|---:|---:|---|
| aacps-ai-policy | 1 | 13.752 | 2026-12-25_filing_from_factory_one_line_of_this_repository_s_claude_md_waits_for.md |
| ai-readiness-kg | 1 | 13.75 | 2026-12-25_filing_from_factory_four_lines_of_this_repository_s_claude_md_are_out.md |
| critical-thinking-ai | 1 | 336.0 | 2026-11-29_filing_from_factory_the_hive_pair_and_grant_premise_use_python_and_factory_relative_paths.md |
| hazbrief-mcp | 1 | 336.0 | 2026-12-08_filing_from_seldon_89_live_page_tests_assemble_a_whole_brief_each_and.md |
| seldon | 17 | 28.179 | 2026-12-24_filing_from_factory_a_launch_is_admitted_onto_a_nearly_full_volume_on_its_own_need_and_stopped_on_t |
| squiddy | 9 | 25.981 | 2026-12-24_filing_from_factory_three_places_in_the_kit_still_turn_a_missing_answer_into_a_stop_or_a_decline.md |

## factory's slots since 2026-12-01T11:51:13Z (341.96 h; ADDENDUM 02)

| build tasks running | hours | share |
|---|---:|---:|
| 0 | 82.44 | 0.241 |
| 0 with build waiting | 248.08 | 0.725 |
| 1 | 1.17 | 0.003 |
| 1 with build waiting | 4.72 | 0.014 |
| 2 | 0.2 | 0.001 |
| 2 with build waiting | 5.34 | 0.016 |

## Task files with neither an Exclusive nor a Touches line (ADDENDUM 02)

| repository | open files | open with neither | closed files | closed with neither | of those, by `seldon cc return` |
|---|---:|---:|---:|---:|---:|
| aacps-ai-policy | 1 | 0 | 21 | 7 | 4 |
| ai-readiness-kg | 5 | 1 | 236 | 224 | 0 |
| arnold | 2 | 0 | 272 | 188 | 0 |
| critical-thinking-ai | 13 | 0 | 267 | 15 | 14 |
| factory | 21 | 0 | 1323 | 44 | 41 |
| hazbrief-mcp | 3 | 0 | 282 | 102 | 16 |
| icsp_notebook | 6 | 2 | 282 | 250 | 0 |
| red-green-button | 3 | 0 | 3 | 0 | 0 |
| seldon | 51 | 0 | 547 | 34 | 4 |
| squiddy | 41 | 0 | 476 | 98 | 3 |

## What was read

| repository | event store | pass log | finished passes read | of them not classed (`unknown`) | pass-log files not opened |
|---|---|---|---:|---:|---:|
| aacps-ai-policy | read (22 tasks) | 3934 passes from 2026-12-11T15:01:58Z | 3870 | 0 | 0 |
| ai-readiness-kg | read (359 tasks) | 3886 passes from 2026-12-11T15:48:48Z | 3856 | 0 | 0 |
| arnold | read (297 tasks) | 3725 passes from 2026-12-11T15:01:58Z | 3661 | 1 | 0 |
| critical-thinking-ai | read (280 tasks) | 2792 passes from 2026-12-11T15:01:58Z | 2727 | 0 | 0 |
| factory | read (1370 tasks) | 2326 passes from 2026-12-11T15:02:30Z | 2261 | 0 | 0 |
| hazbrief-mcp | read (307 tasks) | 3903 passes from 2026-12-11T15:02:30Z | 3839 | 1 | 0 |
| icsp_notebook | read (384 tasks) | 3152 passes from 2026-12-13T19:14:28Z (starts inside the window) | 3152 | 0 | 0 |
| red-green-button | read (6 tasks) | 4 passes from 2026-12-25T16:40:04Z (starts inside the window) | 3 | 0 | 0 |
| seldon | read (711 tasks) | 2799 passes from 2026-12-11T15:02:30Z | 2735 | 4 | 0 |
| squiddy | read (553 tasks) | 2510 passes from 2026-12-11T15:01:58Z | 2444 | 0 | 0 |
