# Silent intervals, 2026-11-26T03:45:36Z to 2026-12-10T03:45:36Z

Written by `scripts/silent_intervals.py count` (FAC-163 Part A step 2). Every row is in `silent_intervals.csv` beside this file. Hours of different kinds overlap (a blocked task with a kept branch is in both); the union counts each hour of one task, or of one dispatcher, once.

## The headline (silent kinds only)

- intervals: 621; hours summed over kinds: 3002.4; hours as a union per task or dispatcher: 2287.8

| who found it | intervals | hours |
|---|---:|---:|
| ended with no person (the dispatcher, the tick or a check-in) | 452 | 1770.9 |
| still open | 11 | 652.0 |
| a person or a Desktop thread | 119 | 530.3 |
| not recorded | 39 | 50.6 |

## Who ended a row: read from the session (FAC-193)

- 675 enders read from the session that wrote the ending event; 1 from the actor string alone (the session resolved to nothing): a session (not dispatched: a Desktop or Claude Code thread) 1

## Blocked: no replay open, or one open (FAC-184)

- 164 blocked intervals (declared holds left out), 57 with a replay of the kept branch registered inside them: 765.6 h with no replay open, 371.3 h while one was open

## By kind (task_blocked here includes declared holds; the headline does not)

| kind | silent | n | hours | median h | p80 h | max h | open | ended with no person (h) | ended by a person or a Desktop thread (h) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dispatcher_no_pass | no | 112 | 83.2 | 0.51 | 0.95 | 10.34 | 0 | 83.2 | 0 |
| dispatcher_refused_every_pass | yes | 45 | 10.8 | 0.13 | 0.26 | 1.13 | 0 | 10.4 | 0.4 |
| duplicate_replay | yes | 15 | 31.8 | 0.76 | 2.81 | 10.77 | 0 | 0 | 0 |
| filing_unanswered | no | 248 | 7359.2 | 22.15 | 48.7 | 244.98 | 21 | 6231.4 | 387.1 |
| idle_slot_with_candidates | yes | 33 | 19.0 | 0.28 | 0.68 | 3.77 | 0 | 11.8 | 7.3 |
| kept_branch_no_replay | yes | 109 | 320.5 | 0.54 | 3.85 | 27.07 | 1 | 226.0 | 78.7 |
| kept_work_not_landed | yes | 65 | 567.2 | 5.2 | 15.26 | 33.06 | 2 | 287.1 | 237.9 |
| known_failing_check_launch | yes | 24 | 18.8 | 0.36 | 1.19 | 5.94 | 0 | 0 | 0 |
| merged_landed_nothing | yes | 3 | 212.4 | 3.24 | 206.01 | 206.01 | 1 | 0 | 6.4 |
| nothing_eligible_work_refused | yes | 32 | 99.2 | 0.56 | 4.71 | 19.1 | 0 | 95.7 | 3.5 |
| queue_not_moving | no | 1007 | 283.3 | 0.1 | 0.15 | 113.87 | 0 | 163.4 | 119.8 |
| task_blocked | yes | 211 | 2974.9 | 2.81 | 12.53 | 336.0 | 11 | 662.8 | 882.2 |
| task_refused | yes | 105 | 536.6 | 0.35 | 11.17 | 31.51 | 3 | 475.4 | 20.5 |
| waits_on_dead_predecessor | yes | 26 | 49.4 | 1.04 | 3.22 | 8.19 | 0 | 18.7 | 30.7 |

## By reason within each silent kind (hours)

- **dispatcher_refused_every_pass**: factory environment_in_flight 6.9; seldon environment_in_flight 1.3; critical-thinking-ai environment_in_flight 1.2; factory parallel_not_opted_in 0.9; aacps-ai-policy environment_in_flight 0.2; aacps-ai-policy database_unavailable (ServiceUnavailable 0.2
- **idle_slot_with_candidates**: factory waits_on_unsatisfied 85 3.8; factory premise_waiting 26 3.1; seldon ooda_blocked 46 2.1; factory waits_on_unsatisfied 2 2.1; factory waits_on_unsatisfied 4 2.0; factory waits_on_unsatisfied 16 1.0
- **nothing_eligible_work_refused**: seldon premise_false 215 19.1; seldon no_header 208 17.6; critical-thinking-ai waits_on_unsatisfied 273 16.8; critical-thinking-ai waits_on_unsatisfied 109 10.2; critical-thinking-ai waits_on_unsatisfied 56 5.4; squiddy governing_unverified 57 4.9
- **task_refused**: factory waits_on_unsatisfied 136.8; squiddy governing_unverified 126.6; critical-thinking-ai waits_on_unsatisfied 69.4; seldon dirty_tree 31.8; seldon governing_unverified 31.7; seldon premise_false 30.1
- **task_blocked**: squiddy return_unfiled 305.3; seldon return_unfiled 167.0; seldon merge_blocked:regate_red 129.8; factory merge_blocked:lane_wrote_outside 94.6; factory session_failed 75.6; critical-thinking-ai merge_blocked:regate_red 54.2
- **kept_branch_no_replay**: factory merge_blocked 108.9; seldon merge_blocked 92.6; factory hard_stopped 34.3; critical-thinking-ai merge_blocked 24.5; squiddy stop_gate_unpassed 23.0; critical-thinking-ai stop_gate_unpassed 15.9
- **merged_landed_nothing**: seldon scoped: task_records 206.0; squiddy it recorded no Part 6.4
- **waits_on_dead_predecessor**: seldon predecessor cannot finish 23.0; factory predecessor cannot finish 14.6; squiddy predecessor cannot finish 8.8; critical-thinking-ai predecessor cannot finish 2.9
- **duplicate_replay**: squiddy worktree-jazzy-juggling-tome 10.8; squiddy worktree-rosy-dancing-platypus 9.4; seldon worktree-twinkly-herding-teacup 3.6; factory worktree-snuggly-tinkering-frog 2.3; seldon worktree-jiggly-pondering-nautilus 2.1; hazbrief-mcp worktree-replicated-frolicking-sparkle 1.3
- **known_failing_check_launch**: squiddy python -m squiddy.kitpass record-pass --checkout . 7.9; critical-thinking-ai grep -q "^EXIT=0" docs/evidence/ctai033/step4f_val 1.8; critical-thinking-ai grep -q "^EXIT=0" docs/evidence/ctai033/step4e_rel 1.8; squiddy test -f docs/design/2026-12-04_DN-050_ADDENDUM_11_ 1.2; squiddy python -m pytest tests/test_sq186_entry_ocr.py -q  1.2; squiddy test -f cc_tasks/2026-12-03_SQ-186_one_entry_is_re 1.2
- **kept_work_not_landed**: seldon regate_red 218.8; factory lane_wrote_outside 83.5; critical-thinking-ai regate_red 72.5; squiddy uncommitted_changes 67.6; factory regate_red 65.7; squiddy spec_modified 17.6

## Filings no task names (ADDENDUM 01 item 3): the oldest open one per repository

| repository | open unanswered | oldest (h) | file |
|---|---:|---:|---|
| critical-thinking-ai | 4 | 244.982 | 2026-11-29_filing_from_factory_the_hive_pair_and_grant_premise_use_python_and_factory_relative_paths.md |
| factory | 3 | 39.171 | 2026-12-08_filing_from_seldon_recall_at_the_point_of_use_shown_as_a_function_with_its_readings.md |
| hazbrief-mcp | 1 | 35.055 | 2026-12-08_filing_from_seldon_89_live_page_tests_assemble_a_whole_brief_each_and.md |
| seldon | 7 | 23.711 | 2026-12-09_filing_from_factory_prior_art_receipts_are_printed_not_saved_and_a_search_with_only_word_overlap_ca |
| squiddy | 6 | 36.816 | 2026-12-08_critical_thinking_ai_ctai091_r376_short_title_passes_another_work.md |

## factory's slots since 2026-12-01T11:51:13Z (207.91 h; ADDENDUM 02)

| build tasks running | hours | share |
|---|---:|---:|
| 0 | 107.67 | 0.518 |
| 0 with build waiting | 37.82 | 0.182 |
| 1 | 10.14 | 0.049 |
| 1 with build waiting | 30.52 | 0.147 |
| 2 | 4.18 | 0.02 |
| 2 with build waiting | 17.57 | 0.085 |

## Task files with neither an Exclusive nor a Touches line (ADDENDUM 02)

| repository | open files | open with neither | closed files | closed with neither | of those, by `seldon cc return` |
|---|---:|---:|---:|---:|---:|
| aacps-ai-policy | 0 | 0 | 20 | 7 | 4 |
| ai-readiness-kg | 1 | 1 | 229 | 224 | 0 |
| arnold | 11 | 7 | 185 | 181 | 0 |
| critical-thinking-ai | 11 | 0 | 152 | 15 | 14 |
| factory | 20 | 0 | 783 | 44 | 41 |
| hazbrief-mcp | 1 | 0 | 282 | 102 | 16 |
| icsp_notebook | 12 | 6 | 236 | 236 | 0 |
| seldon | 41 | 0 | 394 | 34 | 4 |
| squiddy | 24 | 0 | 356 | 98 | 3 |

## What was read

| repository | event store | pass log | finished passes read | of them not classed (`unknown`) | pass-log files not opened |
|---|---|---|---:|---:|---:|
| aacps-ai-policy | read (20 tasks) | 3875 passes from 2026-11-25T21:50:32Z | 3804 | 0 | 0 |
| ai-readiness-kg | read (346 tasks) | 3877 passes from 2026-11-25T21:50:29Z | 3806 | 0 | 0 |
| arnold | read (209 tasks) | 2519 passes from 2026-11-30T21:38:05Z (starts inside the window) | 2519 | 0 | 0 |
| critical-thinking-ai | read (163 tasks) | 1822 passes from 2026-11-25T21:46:36Z | 1751 | 0 | 0 |
| factory | read (807 tasks) | 2382 passes from 2026-11-25T21:49:30Z | 2312 | 0 | 0 |
| hazbrief-mcp | read (305 tasks) | 3012 passes from 2026-11-26T02:31:44Z | 2997 | 0 | 0 |
| icsp_notebook | read (292 tasks) | none (pass kinds not counted) | 0 | 0 | 0 |
| seldon | read (548 tasks) | 1186 passes from 2026-11-26T02:54:30Z | 1179 | 6 | 0 |
| squiddy | read (414 tasks) | 1510 passes from 2026-11-25T21:48:45Z | 1438 | 0 | 0 |
