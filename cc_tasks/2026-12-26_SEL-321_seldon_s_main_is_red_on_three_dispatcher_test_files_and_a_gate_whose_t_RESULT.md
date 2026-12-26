# RESULT: SEL-321, main's three red dispatcher test files, and a gate that was red with no failed test

**Main is green.** Its newest full run passed all 7,619 tests (event `c19a6e88`, 09:50Z, on `9e1a4c1e`), before any of this work.
The three files could still fail on a busy machine. That is what is fixed here.

**A gate whose tests all pass is no longer red because a finish is still deleting its tree.** One case stays red on purpose: a
folder that truly cannot be removed. The error now says what is still working in it.

**Done: Parts A and B.** Only tests and evidence changed. No dispatcher code did.

**SEL-314 cannot be redriven unchanged.** Its branch conflicts with this one in one place, the settings at the top of
`tests/test_sel098_optimistic_launch.py`: it raised a limit there that no longer exists. Take main's version of that file.
Nothing else conflicts.

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-26_SEL-321_seldon_s_main_is_red_on_three_dispatcher_test_files_and_a_gate_whose_t.md`. No addendum.
**Failure class:** test:seldon:tests/test_sel098_optimistic_launch.py | seen before: 3 (seldon:SEL-155, seldon:SEL-292, seldon:e3af2f69) | cause: the tests gave a finish fixed times (90 s or 120 s to settle, 60 s to get the dispatcher's lock) that a loaded machine outlasts while the work goes on, and ended while a finish was still deleting its tree (record: docs/evidence/red_main_dispatcher_waits/waits.md, before.txt, after.txt; cleanup.md, red_cleanup.txt) | change: removes the cause | sfv: unclassed
Recall used: seldon:2026-12-25_SEL-313_a_finish_gives_the_dispatch_lock_back_before_it_removes_the_merged_tre_RESULT, seldon:AD-034-R76, seldon:2026-12-06_SEL-166_filing_cdeb2ec7_is_answered_a_seldon_test_session_takes_a_private_basetemp_and_removes_only_that_RESULT, seldon:2026-11-30_SEL-079_a_second_parallel_dispatch_test_fails_the_merge_gate_under_load_and_the_files_other_timed_waits_are_read_RESULT, seldon:LESSON-004

## Part A: the gate with no failed test

**Hypothesis A holds.** Reproduced with a finish whose deletion is held open: on main's tests, 1 passed and exit 1 with the same
`Directory not empty`; on this branch, 1 passed and exit 0.

- **Each test now ends after the supervisors it started.** This is in the shared scaffold, so no file has to ask for it. SEL-217
  had met the same fault and corrected it in one file.
- **A supervisor that stops moving is ended and named,** and its own test fails.
- **At the session's end, anything else still working in the folder is named** and waited for, up to 120 s.
- SEL-166's rule stands, with a test. The list of files that start a supervisor is in `cleanup.md`.

## Part B: the four failures

**Hypothesis B holds.** No process was dead or stuck, and no state was wrong.

| Failure | Cause |
|---|---|
| The `KeyError` | Its own cause: a session that slept 12 s had ended before the test's second question |
| One task, not settled in 90 s | It had merged. Only its last commit and push were left |
| The other two | A finish waited 60 s for the lock, gave up, and left its task to the next pass, which a waiting test never runs |

- **The 60 s is the tests' own setting.** A project has 600 s. The tests now use the project's.
- **All files share one wait.** It lasts while the project moves, and fails after 180 s of stillness, at 900 s, or at once when
  nothing can finish the work. The longest stillness measured was 45 s.
- **Shown:** main's version failed 1 of 45 at a load of 90 to 147. This branch passed 49 of 49 five times in a row, at loads
  from 36 to 234. In two of those runs a finish outlasted the old limits and still merged.
- I added 30 busy processes for 17 minutes, when the load was 78, and stopped them when it passed 200. That is more than a small
  load, and it slowed other sessions for that time.

## For its own task: a slow read in the dispatcher

With `concurrency: optimistic`, each load of the dispatch config parses seldon's whole decision register four times: 4.7 s of
processor, and 29 s to 41 s on the clock at a load of 212. A finish does this while it holds the lock. It grows with the register.
No project runs `optimistic` today, so it costs only the tests. Where: `seldon/core/optimistic.py` `load_settings` and
`seldon/core/qc.py` `parallel_records`. Record: `docs/evidence/red_main_dispatcher_waits/config_load.txt`. SEL-155 met it too.

## Tests

- The three files: 49 passed, five times. The 16 other files that use the changed waits or settings: 223 passed.
- 20 more files, among them SEL-166's, the lanes, releases and the serial transcript: 373 passed.
- The whole suite was not run.

**Files outside Touches:** the shared wait or the lock setting reached `test_dispatch_parallel_held.py`,
`test_sel096_store_placement.py`, `test_sel097_writes_edge_dispatch.py`, `test_sel103_cut_over.py`,
`test_sel113_held_to_one_lane.py`, `test_the_context_managers_thin_callers_in_seldon.py`, `test_disp004r_cross_repo_push.py`,
`test_a_finish_names_the_addenda_its_session_was_not_given.py`, `test_a_finish_gives_the_lock_back_before_it_removes_the_merged_tree.py`,
`test_a_usage_limit_hold_is_tried_and_retired.py`, `test_usage_limit_stop_is_redriven_at_its_reset.py`,
`test_premise_wait_releases_parallel_slot.py` and `test_no_gate_runs_under_the_filing_lock.py`.
`tests/sel098_scaffold.py` needed no change.

## Still open

- **Six files still wait a fixed 120 s** for one finish's record (named in `waits.md`). They passed here at a load of up to 228.
- **The number to read afterwards:** red gates with no failed file in the event store. There was one between 2026-12-20 and this
  change; the next should name a folder that cannot be removed, or not exist.
- No published source was read. No new mechanism was chosen: waiting on progress is SEL-079's and SEL-049's approach carried further.
