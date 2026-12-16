# Silent intervals, 2026-12-02T06:27:33Z to 2026-12-16T06:27:33Z

Written by `scripts/silent_intervals.py count` (FAC-163 Part A step 2). Every row is in `silent_intervals.csv` beside this file. Hours of different kinds overlap (a blocked task with a kept branch is in both); the union counts each hour of one task, or of one dispatcher, once.

## The headline (silent kinds only)

- intervals: 563; hours summed over kinds: 3076.8; hours as a union per task or dispatcher: 2652.4

| who found it | intervals | hours |
|---|---:|---:|
| ended with no person (the dispatcher, the tick or a check-in) | 441 | 1800.4 |
| still open | 8 | 778.6 |
| a person or a Desktop thread | 92 | 465.0 |
| not recorded | 22 | 34.0 |

## Who ended a row: read from the session (FAC-193)

- 531 enders read from the session that wrote the ending event; 27 from the actor string alone (the session resolved to nothing): a session (not dispatched: a Desktop or Claude Code thread) 24; the decision register 3

## Blocked: no replay open, or one open (FAC-184)

- 140 blocked intervals (declared holds left out), 45 with a replay of the kept branch registered inside them: 1151.2 h with no replay open, 438.0 h while one was open

## By kind (task_blocked here includes declared holds; the headline does not)

| kind | silent | n | hours | median h | p80 h | max h | open | ended with no person (h) | ended by a person or a Desktop thread (h) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dispatcher_no_pass | no | 191 | 127.1 | 0.49 | 0.95 | 10.34 | 0 | 127.1 | 0 |
| dispatcher_refused_every_pass | yes | 96 | 47.8 | 0.1 | 0.21 | 13.56 | 0 | 47.4 | 0.4 |
| duplicate_replay | yes | 10 | 27.6 | 0.98 | 9.43 | 10.77 | 0 | 0 | 0 |
| filing_unanswered | no | 155 | 6469.4 | 31.77 | 74.25 | 336.0 | 7 | 5534.8 | 50.1 |
| idle_slot_with_candidates | yes | 59 | 86.2 | 0.36 | 2.32 | 14.6 | 0 | 77.8 | 7.3 |
| kept_branch_no_replay | yes | 75 | 242.3 | 0.66 | 3.18 | 41.04 | 0 | 169.6 | 72.7 |
| kept_work_not_landed | yes | 54 | 382.9 | 3.45 | 10.79 | 33.06 | 1 | 154.7 | 227.5 |
| known_failing_check_launch | yes | 9 | 5.1 | 0.35 | 1.19 | 1.19 | 0 | 0 | 0 |
| merged_landed_nothing | yes | 2 | 6.4 | 3.18 | 3.24 | 3.24 | 0 | 0 | 6.4 |
| nothing_eligible_work_refused | yes | 34 | 183.0 | 1.08 | 8.28 | 32.02 | 3 | 164.0 | 0.3 |
| queue_not_moving | no | 854 | 370.6 | 0.1 | 0.12 | 189.06 | 1 | 92.1 | 278.3 |
| task_blocked | yes | 193 | 4429.7 | 3.31 | 19.0 | 336.0 | 15 | 778.4 | 879.9 |
| task_refused | yes | 72 | 496.0 | 0.55 | 16.1 | 43.36 | 0 | 478.7 | 17.3 |
| waits_on_dead_predecessor | yes | 12 | 10.2 | 0.86 | 1.04 | 2.81 | 0 | 7.2 | 3.0 |

## By reason within each silent kind (hours)

- **dispatcher_refused_every_pass**: seldon usage_limit 15.8; factory usage_limit 15.7; factory environment_in_flight 11.8; icsp_notebook api_key_present 2.5; critical-thinking-ai environment_in_flight 1.2; seldon environment_in_flight 0.3
- **idle_slot_with_candidates**: seldon predecessor 17 14.6; factory premise_waiting 144 13.2; factory premise_waiting 177 8.4; seldon predecessor 87 7.6; factory premise_waiting 51 4.7; factory premise_waiting 102 4.5
- **nothing_eligible_work_refused**: critical-thinking-ai predecessor_unfinished 996 32.0; squiddy predecessor_unfinished 322 30.2; critical-thinking-ai predecessor_unfinished 792 24.6; critical-thinking-ai waits_on_unsatisfied 273 16.8; squiddy predecessor_unfinished 97 16.5; icsp_notebook predecessor_unfinished 119 10.6
- **task_refused**: factory waits_on_unsatisfied 180.8; squiddy governing_unverified 121.8; critical-thinking-ai waits_on_unsatisfied 63.8; seldon dirty_tree 31.8; seldon governing_unverified 22.9; seldon waits_on_unsatisfied 22.7
- **task_blocked**: squiddy return_unfiled 598.7; seldon return_unfiled 167.0; ai-readiness-kg merge_blocked:ungated 153.7; factory session_failed 152.1; seldon merge_blocked:regate_red 127.3; critical-thinking-ai merge_blocked:regate_red 91.4
- **kept_branch_no_replay**: seldon merge_blocked 83.4; critical-thinking-ai merge_blocked 62.2; ai-readiness-kg merge_blocked 46.7; factory merge_blocked 28.6; factory hard_stopped 5.4; seldon stop_gate_unpassed 4.9
- **merged_landed_nothing**: squiddy it recorded no Part 6.4
- **waits_on_dead_predecessor**: squiddy predecessor cannot finish 6.7; critical-thinking-ai predecessor cannot finish 2.1; factory predecessor cannot finish 1.2; seldon predecessor cannot finish 0.2
- **duplicate_replay**: squiddy worktree-jazzy-juggling-tome 10.8; squiddy worktree-rosy-dancing-platypus 9.4; seldon worktree-twinkly-herding-teacup 3.6; seldon worktree-jiggly-pondering-nautilus 2.1; squiddy worktree-misty-splashing-stonebraker 1.2; seldon worktree-cheeky-whistling-flurry 0.5
- **known_failing_check_launch**: squiddy test -f docs/design/2026-12-04_DN-050_ADDENDUM_11_ 1.2; squiddy python -m pytest tests/test_sq186_entry_ocr.py -q  1.2; squiddy test -f docs/evidence/sq186/measure.md 1.2; squiddy test -f cc_tasks/2026-12-03_SQ-186_one_entry_is_re 1.2; factory /opt/anaconda3/bin/python scripts/coordinator_tick 0.3
- **kept_work_not_landed**: seldon regate_red 122.1; critical-thinking-ai regate_red 75.7; squiddy uncommitted_changes 67.6; factory regate_red 49.1; seldon register_invalid 31.7; squiddy spec_modified 17.6

## Filings no task names (ADDENDUM 01 item 3): the oldest open one per repository

| repository | open unanswered | oldest (h) | file |
|---|---:|---:|---|
| critical-thinking-ai | 2 | 336.0 | 2026-11-29_filing_from_factory_the_hive_pair_and_grant_premise_use_python_and_factory_relative_paths.md |
| hazbrief-mcp | 1 | 181.754 | 2026-12-08_filing_from_seldon_89_live_page_tests_assemble_a_whole_brief_each_and.md |
| seldon | 3 | 17.558 | 2026-12-15_filing_from_factory_a_return_is_sequenced_after_a_blocked_task.md |
| squiddy | 1 | 4.409 | 2026-12-16_filing_from_factory_init_render_names_gitignore_in_its_record_only_when_it_rewrote_it.md |

## factory's slots since 2026-12-01T11:51:13Z (341.93 h; ADDENDUM 02)

| build tasks running | hours | share |
|---|---:|---:|
| 0 | 170.34 | 0.498 |
| 0 with build waiting | 117.81 | 0.345 |
| 1 | 8.72 | 0.025 |
| 1 with build waiting | 26.25 | 0.077 |
| 2 | 3.79 | 0.011 |
| 2 with build waiting | 15.01 | 0.044 |

## Task files with neither an Exclusive nor a Touches line (ADDENDUM 02)

| repository | open files | open with neither | closed files | closed with neither | of those, by `seldon cc return` |
|---|---:|---:|---:|---:|---:|
| aacps-ai-policy | 1 | 0 | 20 | 7 | 4 |
| ai-readiness-kg | 6 | 1 | 234 | 224 | 0 |
| arnold | 11 | 7 | 185 | 181 | 0 |
| critical-thinking-ai | 6 | 0 | 173 | 15 | 14 |
| factory | 7 | 0 | 1014 | 44 | 41 |
| hazbrief-mcp | 1 | 0 | 282 | 102 | 16 |
| icsp_notebook | 7 | 3 | 278 | 249 | 0 |
| seldon | 25 | 0 | 474 | 34 | 4 |
| squiddy | 22 | 0 | 387 | 98 | 3 |

## What was read

| repository | event store | pass log | finished passes read | of them not classed (`unknown`) | pass-log files not opened |
|---|---|---|---:|---:|---:|
| aacps-ai-policy | read (21 tasks) | 3870 passes from 2026-12-02T00:29:25Z | 3799 | 0 | 0 |
| ai-readiness-kg | read (358 tasks) | 3782 passes from 2026-12-02T00:30:47Z | 3711 | 0 | 0 |
| arnold | read (211 tasks) | 3890 passes from 2026-12-02T00:27:36Z | 3818 | 0 | 0 |
| critical-thinking-ai | read (179 tasks) | 2653 passes from 2026-12-02T00:57:15Z | 2648 | 0 | 0 |
| factory | read (1041 tasks) | 2667 passes from 2026-12-02T00:32:02Z | 2621 | 0 | 0 |
| hazbrief-mcp | read (305 tasks) | 3788 passes from 2026-12-02T00:55:33Z | 3772 | 0 | 0 |
| icsp_notebook | read (376 tasks) | 566 passes from 2026-12-13T19:14:28Z (starts inside the window) | 566 | 0 | 0 |
| seldon | read (612 tasks) | 2017 passes from 2026-12-02T00:44:34Z | 2013 | 8 | 0 |
| squiddy | read (443 tasks) | 2286 passes from 2026-12-02T02:56:35Z | 2283 | 0 | 0 |
