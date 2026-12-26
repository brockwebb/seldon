# What new test files were charged, and what they took (SEL-329 step 1)

factory, its 21 budgeted gates of 2026-12-26 10:08Z to 14:06Z. Each gate charged every file below **37.8 test-seconds**, the mean of all
files, when it had no table row and no whole-run time; that was so for all 447 cases (`replay.md`, "never timed"). A time is the sum of the
file's tests in one scoped gate that ran to its end, from the order files the `gate_run` events name. Script: `read_times.py`.

Gates read: 21. New files in them: 22. With no recorded run at all: 0.

| new test file | gates that left it out | scoped runs on record | first s | newest s | median s | largest s |
|---|---|---|---|---|---|---|
| `tests/test_a_dated_wait_does_not_name_an_idle_slot_beside_a_running_task.py` | 19 | 15 | 9.4 | 12.0 | 29.6 | 54.7 |
| `tests/test_a_filing_that_names_a_kept_branch_joins_no_line.py` | 20 | 21 | 1.0 | 2.3 | 1.8 | 3.1 |
| `tests/test_a_gate_that_ended_after_the_ticks_clock_reading_is_read_as_running_at_that_reading.py` | 15 | 23 | 1.3 | 1.0 | 1.8 | 10.5 |
| `tests/test_a_pass_that_was_running_is_not_time_with_no_pass.py` | 16 | 6 | 6.8 | 1.5 | 2.6 | 6.8 |
| `tests/test_a_repository_that_enters_needs_no_row.py` | 3 | 13 | 4.9 | 1.3 | 1.8 | 4.9 |
| `tests/test_a_task_held_by_a_running_tasks_files_is_not_work_waiting_with_a_slot_free.py` | 15 | 32 | 0.7 | 1.0 | 1.5 | 7.8 |
| `tests/test_a_task_seldons_planner_holds_behind_a_running_build_is_not_work_waiting.py` | 0 | 29 | 4.4 | 1.7 | 3.5 | 10.4 |
| `tests/test_a_wait_a_lifted_stop_ended_names_the_stop.py` | 8 | 7 | 3.1 | 1.4 | 2.3 | 3.1 |
| `tests/test_a_wait_that_changes_its_name_has_not_ended.py` | 18 | 12 | 20.0 | 16.2 | 43.4 | 79.9 |
| `tests/test_authoring_absence.py` | 15 | 27 | 16.5 | 8.4 | 14.4 | 93.5 |
| `tests/test_lessons_database_unavailable_disposition.py` | 15 | 4 | 0.4 | 0.1 | 0.2 | 0.4 |
| `tests/test_quiet_window_over_several_repositories.py` | 17 | 14 | 29.9 | 14.1 | 35.0 | 78.5 |
| `tests/test_review020_tick_disk_and_bank_findings.py` | 18 | 24 | 9.9 | 12.5 | 12.9 | 66.2 |
| `tests/test_review021_runner_library_and_router_findings.py` | 16 | 20 | 37.5 | 25.5 | 26.7 | 55.9 |
| `tests/test_review022_password_night_findings.py` | 17 | 7 | 11.0 | 2.7 | 9.0 | 13.5 |
| `tests/test_review022_queued_findings.py` | 18 | 5 | 16.8 | 7.2 | 16.8 | 28.8 |
| `tests/test_review023_planner_and_copies_findings.py` | 15 | 4 | 4.3 | 2.7 | 3.5 | 6.8 |
| `tests/test_review023_queued_findings.py` | 19 | 3 | 2.7 | 1.8 | 1.8 | 2.7 |
| `tests/test_secrets_in_tracked_files.py` | 16 | 13 | 5.4 | 5.7 | 14.3 | 36.0 |
| `tests/test_shared_settings.py` | 19 | 19 | 1.1 | 0.8 | 1.4 | 2.7 |
| `tests/test_shared_settings_password_change.py` | 16 | 15 | 4.4 | 1.9 | 4.7 | 10.0 |
| `tests/test_the_live_watch_dates_a_wait_from_a_builds_first_closing_event.py` | 19 | 12 | 0.1 | 0.4 | 0.4 | 1.2 |

Median of the medians: 3.5 s; their mean: 10.4 s; largest: 43.4 s.
