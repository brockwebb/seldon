# Silent intervals, 2026-12-08T04:12:02Z to 2026-12-22T04:12:02Z

Written by `scripts/silent_intervals.py count` (FAC-163 Part A step 2). Every row is in `silent_intervals.csv` beside this file. Hours of different kinds overlap (a blocked task with a kept branch is in both); the union counts each hour of one task, or of one dispatcher, once.

## The headline (silent kinds only)

- intervals: 354; hours summed over kinds: 2564.9; hours as a union per task or dispatcher: 2355.1

| who found it | intervals | hours |
|---|---:|---:|
| ended with no person (the dispatcher, the tick or a check-in) | 279 | 1223.6 |
| still open | 9 | 1005.3 |
| a person or a Desktop thread | 60 | 332.5 |
| not recorded | 6 | 4.0 |

## Who ended a row: read from the session (FAC-193)

- 288 enders read from the session that wrote the ending event; 24 from the actor string alone (the session resolved to nothing): a session (not dispatched: a Desktop or Claude Code thread) 24

## Blocked: no replay open, or one open (FAC-184)

- 61 blocked intervals (declared holds left out), 21 with a replay of the kept branch registered inside them: 1239.8 h with no replay open, 193.1 h while one was open

## By kind (task_blocked here includes declared holds; the headline does not)

| kind | silent | n | hours | median h | p80 h | max h | open | ended with no person (h) | ended by a person or a Desktop thread (h) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dispatcher_no_pass | no | 214 | 136.5 | 0.46 | 0.73 | 10.34 | 0 | 136.5 | 0 |
| dispatcher_refused_every_pass | yes | 105 | 48.1 | 0.1 | 0.2 | 13.56 | 1 | 47.7 | 0.3 |
| duplicate_replay | yes | 5 | 3.6 | 0.06 | 2.81 | 2.81 | 0 | 0 | 0 |
| filing_unanswered | no | 105 | 4340.1 | 23.77 | 70.64 | 336.0 | 15 | 2834.6 | 173.1 |
| idle_slot_with_candidates | yes | 52 | 140.1 | 0.82 | 4.5 | 15.24 | 1 | 83.9 | 56.0 |
| kept_branch_no_replay | yes | 35 | 168.1 | 0.9 | 12.37 | 41.04 | 1 | 100.1 | 66.7 |
| kept_work_not_landed | yes | 23 | 135.9 | 2.35 | 8.95 | 29.8 | 1 | 37.7 | 96.9 |
| known_failing_check_launch | yes | 1 | 0.3 | 0.35 | 0.35 | 0.35 | 0 | 0 | 0 |
| nothing_eligible_work_refused | yes | 46 | 408.8 | 2.69 | 9.92 | 133.83 | 1 | 238.3 | 36.8 |
| queue_not_moving | no | 539 | 184.4 | 0.09 | 0.11 | 47.31 | 2 | 47.7 | 136.4 |
| task_blocked | yes | 99 | 4934.0 | 3.7 | 24.2 | 336.0 | 15 | 564.1 | 386.4 |
| task_refused | yes | 25 | 225.9 | 2.08 | 18.67 | 45.81 | 0 | 223.3 | 2.6 |
| waits_on_dead_predecessor | yes | 1 | 1.0 | 1.0 | 1.0 | 1.0 | 0 | 1.0 | 0 |

## By reason within each silent kind (hours)

- **dispatcher_refused_every_pass**: seldon usage_limit 15.8; factory usage_limit 15.7; factory environment_in_flight 12.5; icsp_notebook api_key_present 2.5; critical-thinking-ai environment_in_flight 0.8; seldon environment_in_flight 0.4
- **idle_slot_with_candidates**: factory premise_waiting 162 15.2; seldon predecessor 8 13.7; factory premise_waiting 144 13.2; factory premise_waiting 101 9.2; factory premise_waiting 91 9.2; factory premise_waiting 177 8.4
- **nothing_eligible_work_refused**: icsp_notebook predecessor_unfinished 1545 133.8; critical-thinking-ai predecessor_unfinished 996 32.0; squiddy predecessor_unfinished 322 30.2; critical-thinking-ai predecessor_unfinished 792 24.6; critical-thinking-ai predecessor_unfinished 856 20.0; icsp_notebook predecessor_unfinished 183 16.9
- **task_refused**: factory waits_on_unsatisfied 126.9; seldon dirty_tree 45.8; critical-thinking-ai waits_on_unsatisfied 22.8; seldon waits_on_unsatisfied 22.7; seldon ooda_blocked 4.2; factory dirty_tree 2.1
- **task_blocked**: squiddy return_unfiled 672.0; ai-readiness-kg merge_blocked:ungated 248.3; icsp_notebook session_stopped 195.3; factory session_failed 76.5; seldon merge_blocked:regate_red 73.5; critical-thinking-ai merge_blocked:regate_red 67.0
- **kept_branch_no_replay**: seldon merge_blocked 68.5; ai-readiness-kg merge_blocked 46.7; critical-thinking-ai merge_blocked 45.7; factory merge_blocked 3.5; seldon hard_stopped 1.9; factory stop_gate_unpassed 1.2
- **waits_on_dead_predecessor**: factory predecessor cannot finish 1.0
- **duplicate_replay**: seldon worktree-twinkly-herding-teacup 3.6
- **known_failing_check_launch**: factory /opt/anaconda3/bin/python scripts/coordinator_tick 0.3
- **kept_work_not_landed**: seldon regate_red 53.7; critical-thinking-ai regate_red 36.0; seldon register_invalid 31.7; ai-readiness-kg ungated 11.0; factory regate_red 3.5

## Filings no task names (ADDENDUM 01 item 3): the oldest open one per repository

| repository | open unanswered | oldest (h) | file |
|---|---:|---:|---|
| arnold | 1 | 30.902 | 2026-12-20_filing_from_factory_ooda495_neo4j_passwords_committed_in_config_headless_mcp_json.md |
| critical-thinking-ai | 4 | 336.0 | 2026-11-29_filing_from_factory_the_hive_pair_and_grant_premise_use_python_and_factory_relative_paths.md |
| hazbrief-mcp | 1 | 323.496 | 2026-12-08_filing_from_seldon_89_live_page_tests_assemble_a_whole_brief_each_and.md |
| seldon | 4 | 36.264 | 2026-12-20_filing_from_factory_every_answered_filing_makes_a_return_session_and_two_in_five_do_nothing.md |
| squiddy | 5 | 14.666 | 2026-12-21_filing_from_factory_fac518s_cost_literature_has_landed_and_bears_on_rows_l1_l2_l6_and_adds_seven_pa |

## factory's slots since 2026-12-01T11:51:13Z (341.94 h; ADDENDUM 02)

| build tasks running | hours | share |
|---|---:|---:|
| 0 | 153.31 | 0.448 |
| 0 with build waiting | 188.3 | 0.551 |
| 1 with build waiting | 0.33 | 0.001 |

## Task files with neither an Exclusive nor a Touches line (ADDENDUM 02)

| repository | open files | open with neither | closed files | closed with neither | of those, by `seldon cc return` |
|---|---:|---:|---:|---:|---:|
| aacps-ai-policy | 0 | 0 | 21 | 7 | 4 |
| ai-readiness-kg | 4 | 1 | 236 | 224 | 0 |
| arnold | 20 | 7 | 189 | 181 | 0 |
| critical-thinking-ai | 8 | 0 | 187 | 15 | 14 |
| factory | 7 | 0 | 1125 | 44 | 41 |
| hazbrief-mcp | 3 | 0 | 282 | 102 | 16 |
| icsp_notebook | 7 | 3 | 280 | 249 | 0 |
| seldon | 27 | 0 | 496 | 34 | 4 |
| squiddy | 26 | 0 | 418 | 98 | 3 |

## What was read

| repository | event store | pass log | finished passes read | of them not classed (`unknown`) | pass-log files not opened |
|---|---|---|---:|---:|---:|
| aacps-ai-policy | read (21 tasks) | 3928 passes from 2026-12-07T22:13:55Z | 3857 | 0 | 0 |
| ai-readiness-kg | read (358 tasks) | 3846 passes from 2026-12-07T22:14:55Z | 3775 | 0 | 0 |
| arnold | read (232 tasks) | 3933 passes from 2026-12-07T22:15:41Z | 3862 | 0 | 0 |
| critical-thinking-ai | read (195 tasks) | 3210 passes from 2026-12-07T22:13:42Z | 3138 | 0 | 0 |
| factory | read (1157 tasks) | 2743 passes from 2026-12-07T22:15:48Z | 2672 | 0 | 0 |
| hazbrief-mcp | read (307 tasks) | 3902 passes from 2026-12-07T22:15:48Z | 3831 | 1 | 0 |
| icsp_notebook | read (383 tasks) | 2183 passes from 2026-12-13T19:14:28Z (starts inside the window) | 2183 | 0 | 0 |
| seldon | read (636 tasks) | 3305 passes from 2026-12-07T22:51:11Z | 3262 | 3 | 0 |
| squiddy | read (480 tasks) | 2897 passes from 2026-12-07T22:15:44Z | 2825 | 0 | 0 |
