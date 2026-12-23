# SEL-277: the units that start the recorder or a stand-in interpreter, recorded after the fix

Recorded 2026-12-23 in a scratch clone at 0672c421 (the fix), with `tools/record_units.sh` and printed by `tools/rows.py`.
The three right-hand refusal columns with `error` are every refusal `table_from_checkpoint` makes. The 31 units are:

- every test file that calls `GR.record(`, `run_scheduled(` or `record_reach(`;
- every test file that writes an executable (`chmod`, `#!/bin/sh`, `#!/usr/bin/env`) and names an interpreter;
- this task's test file, `test_dispatch_first_article.py`, and the four test files added to main since the last
  recording (2026-12-22, commit 3891d75e) that the two rules above do not catch.

The other units were recorded on 2026-12-22 by the scheduled run: of its 398 rows only SEL-267's was refused.

| unit | exit | tests | error | hook_errors | no_coverage | unmeasured | processes | (file, function) pairs | s |
|---|---:|---|---|---:|---|---|---:|---:|---:|
| `tests/test_a_covered_main_is_a_passing_scheduled_run.py` | 0 | 20 passed in 44.43s | None | 0 | [] | None | 15 | 274 | 48.4 |
| `tests/test_a_false_shell_check_is_a_failure.py` | 1 | 2 failed, 38 passed in 10.71s | None | 0 | [] | None | 5 | 128 | 15.1 |
| `tests/test_a_nested_recording_does_not_spoil_the_outer_one.py` | 0 | 6 passed in 27.99s | None | 0 | [] | None | 3 | 107 | 31.5 |
| `tests/test_a_reach_re_record_does_not_hold_a_consumer.py` | 0 | 2 passed in 6.26s | None | 0 | [] | None | 3 | 205 | 9.8 |
| `tests/test_cc_register_commits_note.py` | 0 | 7 passed in 93.68s (0:01:33) | None | 0 | [] | None | 66 | 516 | 98.1 |
| `tests/test_desk001_desktop_commit.py` | 0 | 16 passed in 110.90s (0:01:50) | None | 0 | [] | None | 106 | 262 | 115.9 |
| `tests/test_desk004r_tool_commits_what_it_writes.py` | 0 | 10 passed in 57.87s | None | 0 | [] | None | 47 | 973 | 63.1 |
| `tests/test_dispatch_first_article.py` | 1 | 1 failed, 4 passed in 6.53s | None | 0 | [] | None | 4 | 227 | 11.0 |
| `tests/test_dispatch_launch.py` | 0 | 33 passed in 435.86s (0:07:15) | None | 0 | [] | None | 213 | 1142 | 442.1 |
| `tests/test_dispatch_own_record.py` | 0 | 14 passed in 394.73s (0:06:34) | None | 0 | [] | None | 223 | 979 | 401.4 |
| `tests/test_hooks.py` | 0 | 23 passed in 184.02s (0:03:04) | None | 0 | [] | None | 191 | 260 | 189.9 |
| `tests/test_models.py` | 0 | 31 passed in 21.01s | None | 0 | [] | None | 48 | 159 | 27.0 |
| `tests/test_no_gate_runs_under_the_filing_lock.py` | 0 | 23 passed in 629.57s (0:10:29) | None | 0 | [] | None | 896 | 1129 | 635.6 |
| `tests/test_review001_fixes.py` | 0 | 11 passed in 43.36s | None | 0 | [] | None | 5 | 340 | 49.1 |
| `tests/test_review016_the_operators_word_and_a_lost_holders_session.py` | 0 | 16 passed in 141.63s (0:02:21) | None | 0 | [] | None | 122 | 1126 | 148.4 |
| `tests/test_sel014r_replay_overnight_chain.py` | 0 | 2 passed in 16.79s | None | 0 | [] | None | 7 | 260 | 22.7 |
| `tests/test_sel018_relative_dispatch_paths.py` | 0 | 13 passed in 43.45s | None | 0 | [] | None | 6 | 381 | 48.2 |
| `tests/test_sel019_project_new.py` | 0 | 15 passed, 1 skipped in 70.09s (0:01:10) | None | 0 | [] | None | 63 | 363 | 75.1 |
| `tests/test_sel020_project_new_state_and_commit_paths.py` | 0 | 16 passed in 84.38s (0:01:24) | None | 0 | [] | None | 84 | 498 | 89.4 |
| `tests/test_sel052_hook_path.py` | 0 | 5 passed in 14.66s | None | 0 | [] | None | 12 | 134 | 20.2 |
| `tests/test_sel055_scheduled_gate.py` | 0 | 22 passed in 93.17s (0:01:33) | None | 0 | [] | None | 113 | 1065 | 97.8 |
| `tests/test_sel078_store_lock.py` | 0 | 4 passed in 53.50s | None | 0 | [] | None | 34 | 830 | 57.3 |
| `tests/test_sel107_part_a.py` | 0 | 107 passed in 163.71s (0:02:43) | None | 0 | [] | None | 36 | 308 | 167.5 |
| `tests/test_sel114_release_pin.py` | 0 | 18 passed in 15.90s | None | 0 | [] | None | 19 | 242 | 19.9 |
| `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py` | 0 | 18 passed in 181.04s (0:03:01) | None | 0 | [] | None | 5 | 256 | 185.0 |
| `tests/test_sel266_a_gate_record_project_runs_the_scoped_gate_at_merge.py` | 0 | 15 passed in 15.05s | None | 0 | [] | None | 13 | 364 | 19.3 |
| `tests/test_sel267_the_recorder_runs_under_the_declared_interpreter.py` | 0 | 6 passed in 53.33s | None | 0 | [] | None | 3 | 224 | 57.3 |
| `tests/test_sel268_a_re_record_keeps_reach_a_faster_run_dropped.py` | 0 | 5 passed in 152.07s (0:02:32) | None | 0 | [] | None | 3 | 228 | 156.1 |
| `tests/test_sel273_re_merges_holds_and_release_links_keep_their_bounds.py` | 0 | 41 passed in 188.87s (0:03:08) | None | 0 | [] | None | 275 | 1116 | 195.1 |
| `tests/test_sel274_a_gate_counts_only_what_ran.py` | 0 | 85 passed in 86.44s (0:01:26) | None | 0 | [] | None | 3 | 520 | 92.1 |
| `tests/test_station001_project_interpreter.py` | 0 | 20 passed in 10.95s | None | 0 | [] | None | 11 | 246 | 15.0 |

31 rows, 0 refused by table_from_checkpoint, 2 with failing tests

## The same two blocking units, recorded by the recorder as it was before the fix (9f6f123f) over the fixed tree

The nested recorder is the recorded tree's, so the fix works from the merge on, even if the dispatcher's own release is
older.

| unit | exit | tests | error | hook_errors | no_coverage | unmeasured | processes | (file, function) pairs | s |
|---|---:|---|---|---:|---|---|---:|---:|---:|
| `tests/test_sel267_the_recorder_runs_under_the_declared_interpreter.py` | 0 | 6 passed in 71.16s (0:01:11) | None | 0 | [] | None | 3 | 224 | 77.1 |
| `tests/test_sel274_a_gate_counts_only_what_ran.py` | 0 | 85 passed in 111.15s (0:01:51) | None | 0 | [] | None | 3 | 520 | 118.5 |

2 rows, 0 refused by table_from_checkpoint, 0 with failing tests
