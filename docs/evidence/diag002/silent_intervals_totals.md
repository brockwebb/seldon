# Silent intervals, 2026-11-19T04:22:00Z to 2026-12-03T04:22:00Z

Written by `scripts/silent_intervals.py count` (FAC-163 Part A step 2). Every row is in `silent_intervals.csv` beside this file. Hours of different kinds overlap (a blocked task with a kept branch is in both); the union counts each hour of one task, or of one dispatcher, once.

## The headline (silent kinds only)

- intervals: 394; hours summed over kinds: 2057.9; hours as a union per task or dispatcher: 1155.0

| who found it | intervals | hours |
|---|---:|---:|
| a person or a Desktop thread | 75 | 1037.7 |
| ended with no person (the dispatcher, the tick or a check-in) | 284 | 910.1 |
| still open | 8 | 78.2 |
| not recorded | 27 | 33.9 |

## Who ended a row: read from the session (FAC-193)

- 694 enders read from the session that wrote the ending event; 7 from the actor string alone (the session resolved to nothing): the decision register 4; a session (not dispatched: a Desktop or Claude Code thread) 2; closed (completed) by a session (not dispatched: a Desktop or Claude Code thread) 1

## Blocked: no replay open, or one open (FAC-184)

- 87 blocked intervals (declared holds left out), 36 with a replay of the kept branch registered inside them: 450.1 h with no replay open, 80.8 h while one was open

## By kind (task_blocked here includes declared holds; the headline does not)

| kind | silent | n | hours | median h | p80 h | max h | open | ended with no person (h) | ended by a person or a Desktop thread (h) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dispatcher_no_pass | no | 100 | 70.5 | 0.71 | 0.95 | 1.44 | 0 | 70.5 | 0 |
| dispatcher_refused_every_pass | yes | 15 | 9.4 | 0.12 | 0.98 | 4.4 | 0 | 9.4 | 0 |
| duplicate_replay | yes | 10 | 19.1 | 0.86 | 2.28 | 10.95 | 2 | 0 | 0 |
| filing_unanswered | no | 184 | 5028.6 | 17.64 | 41.96 | 206.31 | 16 | 3421.9 | 1188.0 |
| idle_slot_with_candidates | yes | 29 | 17.9 | 0.35 | 0.71 | 4.58 | 1 | 8.6 | 6.5 |
| kept_branch_no_replay | yes | 79 | 491.1 | 0.44 | 5.39 | 126.71 | 0 | 155.5 | 335.6 |
| kept_work_not_landed | yes | 40 | 574.1 | 6.61 | 17.94 | 146.04 | 1 | 167.7 | 397.2 |
| known_failing_check_launch | yes | 15 | 13.7 | 0.37 | 1.55 | 5.94 | 0 | 0 | 0 |
| merged_landed_nothing | yes | 1 | 38.6 | 38.61 | 38.61 | 38.61 | 1 | 0 | 0 |
| nothing_eligible_work_refused | yes | 35 | 197.0 | 0.34 | 3.2 | 67.41 | 0 | 193.8 | 3.2 |
| queue_not_moving | no | 988 | 1343.5 | 0.13 | 0.86 | 336.0 | 2 | 697.0 | 310.5 |
| task_blocked | yes | 92 | 1428.7 | 1.06 | 9.31 | 336.0 | 4 | 240.3 | 506.1 |
| task_refused | yes | 73 | 149.4 | 0.09 | 2.35 | 19.61 | 1 | 127.9 | 3.3 |
| waits_on_dead_predecessor | yes | 10 | 16.7 | 0.2 | 4.21 | 9.13 | 0 | 5.0 | 11.6 |

## By reason within each silent kind (hours)

- **dispatcher_refused_every_pass**: factory environment_in_flight 8.5; factory parallel_not_opted_in 0.9
- **idle_slot_with_candidates**: factory premise_waiting 29 4.6; factory exclusive 69 1.9; factory exclusive_waits 3 1.8; factory exclusive 41 1.4; factory exclusive 28 1.3; factory overlap 26 1.0
- **nothing_eligible_work_refused**: seldon no_header 768 67.4; seldon no_header 722 57.6; seldon premise_false 215 19.1; seldon no_header 208 17.6; seldon no_header 68 6.8; squiddy governing_unverified 57 4.9
- **task_refused**: factory waits_on_unsatisfied 29.7; seldon governing_unverified 27.1; critical-thinking-ai waits_on_unsatisfied 20.6; squiddy above_band 19.6; critical-thinking-ai governing_unverified 12.6; seldon waits_on_unsatisfied 12.1
- **task_blocked**: factory merge_blocked:uncommitted_changes 126.7; hazbrief-mcp merge_blocked:regate_red 87.9; factory merge_blocked:lane_wrote_outside 78.6; factory hard_stopped:spend_ceiling 45.7; seldon parked: red twice 37.5; factory merge_blocked:ungated 32.7
- **kept_branch_no_replay**: factory merge_blocked 234.9; hazbrief-mcp merge_blocked 88.3; seldon merge_blocked 78.9; factory hard_stopped 34.5; squiddy stop_gate_unpassed 18.5; critical-thinking-ai stop_gate_unpassed 15.9
- **merged_landed_nothing**: seldon scoped: task_records 38.6
- **waits_on_dead_predecessor**: hazbrief-mcp predecessor cannot finish 9.1; factory predecessor cannot finish 6.7; critical-thinking-ai predecessor cannot finish 0.6; seldon predecessor cannot finish 0.2
- **duplicate_replay**: seldon worktree-splendid-seeking-russell 10.9; factory worktree-snuggly-tinkering-frog 2.3; seldon worktree-jiggly-pondering-nautilus 2.1; hazbrief-mcp worktree-replicated-frolicking-sparkle 1.3; squiddy worktree-rosy-dancing-platypus 0.9; squiddy worktree-jazzy-juggling-tome 0.9
- **known_failing_check_launch**: squiddy python -m squiddy.kitpass record-pass --checkout . 7.9; critical-thinking-ai grep -q "^EXIT=0" docs/evidence/ctai033/step4f_val 1.8; critical-thinking-ai grep -q "^EXIT=0" docs/evidence/ctai033/step4e_rel 1.8; factory test -f cc_tasks/2026-11-29_FAC-89_the_published_w 0.6; critical-thinking-ai test ! -e scripts/ctai029/carry_txt_claims.py 0.4; critical-thinking-ai test -f docs/evidence/ctai043r/reparse_summary.md 0.4
- **kept_work_not_landed**: factory uncommitted_changes 146.0; seldon regate_red 137.3; hazbrief-mcp regate_red 102.2; factory lane_wrote_outside 78.6; squiddy uncommitted_changes 30.4; factory regate_red 26.1

## Filings no task names (ADDENDUM 01 item 3): the oldest open one per repository

| repository | open unanswered | oldest (h) | file |
|---|---:|---:|---|
| critical-thinking-ai | 1 | 77.589 | 2026-11-29_filing_from_factory_the_hive_pair_and_grant_premise_use_python_and_factory_relative_paths.md |
| seldon | 13 | 31.485 | 2026-12-01_filing_from_factory_a_return_task_written_by_seldon_cc_return_carries.md |
| squiddy | 2 | 6.604 | 2026-12-02_consumer_filing_from_critical_thinking_ai_texts_held_attaches_a_folded_copy_with_no_parse.md |

## factory's slots since 2026-12-01T11:51:13Z (40.51 h; ADDENDUM 02)

| build tasks running | hours | share |
|---|---:|---:|
| 0 | 0.36 | 0.009 |
| 0 with build waiting | 16.43 | 0.406 |
| 1 | 1.77 | 0.044 |
| 1 with build waiting | 17.01 | 0.42 |
| 2 | 0.51 | 0.013 |
| 2 with build waiting | 4.43 | 0.109 |

## Task files with neither an Exclusive nor a Touches line (ADDENDUM 02)

| repository | open files | open with neither | closed files | closed with neither | of those, by `seldon cc return` |
|---|---:|---:|---:|---:|---:|
| aacps-ai-policy | 0 | 0 | 19 | 7 | 4 |
| ai-readiness-kg | 4 | 1 | 226 | 224 | 0 |
| arnold | 11 | 7 | 184 | 181 | 0 |
| critical-thinking-ai | 5 | 0 | 110 | 14 | 13 |
| factory | 12 | 0 | 432 | 35 | 32 |
| hazbrief-mcp | 0 | 0 | 282 | 102 | 16 |
| icsp_notebook | 10 | 6 | 236 | 236 | 0 |
| seldon | 40 | 0 | 235 | 34 | 4 |
| squiddy | 26 | 1 | 286 | 96 | 2 |

## What was read

| repository | event store | pass log | finished passes read | of them not classed (`unknown`) | pass-log files not opened |
|---|---|---|---:|---:|---:|
| aacps-ai-policy | read (19 tasks) | 3878 passes from 2026-11-18T22:24:56Z | 3807 | 0 | 0 |
| ai-readiness-kg | read (346 tasks) | 3867 passes from 2026-11-18T22:26:50Z | 3796 | 0 | 0 |
| arnold | read (208 tasks) | 612 passes from 2026-11-30T21:38:05Z (starts inside the window) | 612 | 0 | 0 |
| critical-thinking-ai | read (115 tasks) | 794 passes from 2026-11-25T06:52:34Z (starts inside the window) | 793 | 0 | 0 |
| factory | read (445 tasks) | 2893 passes from 2026-11-18T22:24:56Z | 2822 | 0 | 0 |
| hazbrief-mcp | read (304 tasks) | 2073 passes from 2026-11-18T22:52:55Z | 2056 | 0 | 0 |
| icsp_notebook | read (290 tasks) | none (pass kinds not counted) | 0 | 0 | 0 |
| seldon | read (388 tasks) | 2308 passes from 2026-11-18T22:26:07Z | 2236 | 0 | 0 |
| squiddy | read (344 tasks) | 2447 passes from 2026-11-18T22:25:33Z | 2375 | 0 | 0 |
