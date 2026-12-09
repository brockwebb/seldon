# SEL-205 before and after: seam 7, finish classification

**Date:** 2026-12-09. **Base:** main at `8203eaa2`. **Branch:** this task's branch (module and wiring `f319112c`,
retirement `0aefc55b`). Prediction: `prediction.md` (committed before the first code change, Part A `a07683f6`,
cherry-picked here as `21f56f37`; ADDENDUM 01). Breaks: `hand_made_breaks.txt`. Tools: `tools/`.

**Load.** Every run here shared the machine with other dispatched sessions: the 1-minute load average read 38 to 190
on 10 cores while they ran. The verdicts (which tests fail) do not depend on load; the seconds do, by up to 2x
between two runs of the same tree. Seconds below are JUnit test-seconds (`tools/file_seconds.py`), with `-n 4`.

## 1. What moved and what was kept (task steps B1 to B3)

| test (`tests/test_dispatch_launch.py`) | SEL-186 s | newest s | verdict | why (`hand_made_breaks.txt`) |
|---|---:|---:|---|---|
| `test_a_failing_session_blocks_the_task_and_is_never_retried` | 10.70 | 9.33 | **retired** | every wiring break it catches (WB2, WB3, WB4, WB6, WB7) is also caught by both serial transcript cases; it did not catch WB5 (a blocked task relaunched) at all |
| `test_a_zero_exit_with_no_result_file_still_blocks` | 7.76 | 7.93 | **retired** | WB2, WB3 only, each also caught by the transcript and others |
| `test_a_result_not_committed_on_the_branch_still_blocks` | 7.43 | 8.32 | **kept** | WB1 (the RESULT read from the worktree's disk, not the branch) is caught by it alone |

Their rule claims are in `tests/test_finish_rule.py` (37 tests, one or more per outcome of the cascade:
`merge`, `database_unavailable`, `classifier_breaker`, `session_failed` (terminal task, failed session, uncommitted
RESULT, other graph states), `hard_stopped`, `session_stopped`, `interrupted`, `interrupted_thrice`,
`stop_gate_unpassed`, `model_substituted`; the cascade's order; which readers are asked; the names shared with
`interruption`, `models`, `stations` and `dispatch_worktree`; standard-library imports only). Seen red before the
module existed: `data/red_before_module.txt`.

## 2. Seconds, base and branch (task step B6)

Touched files and the serial transcript, each run alone (no other run of mine in flight), base then branch:

| run | tree | load at end | `test_dispatch_launch.py` | `test_dispatch_serial_transcript.py` | `test_finish_rule.py` | total |
|---|---|---:|---:|---:|---:|---:|
| NONE_base | base | ~50 | 226.4 (35 tests) | 83.5 (2) | – | 309.9 |
| NONE_branch | branch before retirement | 50 | 438.9 (35) | 186.1 (2) | 1.9 (37) | 626.9 |
| NONE_base2 | base | 38.5 | 409.2 (35) | 126.7 (2) | – | 536.0 |
| NONE_branch2t | branch | 72.6 | 364.0 (33) | 107.5 (2) | 0.8 (37) | 472.3 |

The pair to compare is `NONE_base2` then `NONE_branch2t`, run back to back: **536.0 -> 472.3 test-s**. The two retired
tests held 23.0 s of `NONE_base2` (13.85 + 9.13) and 12.1 s of `NONE_base` (8.03 + 4.07); the rest of the
difference is load, which is why the saving is stated in SEL-186's terms below and not from these runs.

Finish set on the branch with no break (`NONE_branch2`): **168 passed, 1 skipped, EXIT=0** (the skip is the base's
too). Both serial transcript cases pass unedited in every no-break run.

## 3. Predicted against actual

| | predicted | actual | verdict |
|---|---|---|---|
| **H1** the rule is cheap | rule tests' sum under 0.5 s, every call under 0.05 s | sum 0.80 s (`-n 4`, load 73) and 1.95 s (load 50); 19.6 s serial at load 190. Without the two pin tests (which import `seldon.commands.dispatch_worktree` and parse the module) the sum is 0.12 s and 0.66 s, with one test over 0.05 s in each (the first on its worker) | **refuted as stated.** The cost is the name-pin test's import of `dispatch_worktree` and the first-test setup on each worker, not the rule; in a whole-suite worker that import is already paid. Reported, not explained away |
| **H2** which tests go | the first two retired, the third kept (WB1 alone) | exactly so; WB6 and WB7 added on resume did not change it | **holds** |
| **H3** the saving | about 18.5 test-s in SEL-186's terms (17.3 newest), less about 1 s for the rule file; band 0 to 26 s. The plan's 80 to 110 s cannot be reached | **18.46 s retired in SEL-186's terms (17.26 newest), less 0.8 to 1.9 s for the rule file: about 16.6 to 17.7 s.** The plan's 80 to 110 s is refuted (in SEL-186's terms the three tests hold 25.9 s) | **holds** |
| **H4** rule tests stronger | each rule break RB1 to RB6 caught in process; RB1 on the base caught by no test in the finish set | branch: all six caught by `test_finish_rule.py`. Base: RB1 caught by three whole-pass tests (`test_sel042_…rebase_restores_reconciled_lines…`, `test_friction002_worktree_only::test_an_unmerged_task_keeps_its_worktree…`, `test_disp004r_cross_repo_push::test_an_unmerged_finish_pushes_nothing…`) | **branch half holds; base half refuted.** The claim was carried, by tests about other things |
| **H5** no behaviour changed | finish set green on the branch; transcript unedited; seeds catch the same tests; S11 and S01 catch nothing | finish set green; transcript unedited and green; every seed fails exactly the same tests on base and branch over the 35 shared tests (`tools/seed_compare.py`); S01 catches nothing, **S11 catches 5 on both trees** | **holds** for behaviour; the side claim about S11 was wrong (it fails 5 tests of `test_dispatch_launch.py` on base and branch alike) |

Seeds, each alone (`hand_made_breaks.txt`, last section):

| seed | function | failing of the 35 shared tests, base / branch | differ | retired tests on base |
|---|---|---|---:|---|
| S01 | `adopt._kit_dir` | 0 / 0 | 0 | pass |
| S04 | `dispatch.read_stuck_state` | 33 / 33 | 0 | both fail |
| S11 | `qc.parallel_opt_ins` | 5 / 5 | 0 | pass |
| S13 | `hooks_pre_commit` | 35 / 35 | 0 | both fail |
| S14 | `hooks_commit_msg` | 35 / 35 | 0 | both fail |
| S15 | `hooks_prepare_commit_msg` | 35 / 35 | 0 | both fail |
| S17 | `tool_gate_command` | 11 / 11 | 0 | both fail |
| S21 | `dispatch_scaffold.install_commit_gate` | 35 / 35 | 0 | both fail |

No seed that caught a retired test is left uncaught: each also fails 11 to 35 other tests. The rule file fails
nothing under any seed (it touches none of the seeded functions).

## 4. Finish-outcome assertions left for a later task (task step B4)

Not edited here. 22 test files hold 50 assertion statements that name an outcome the cascade gives (Part A,
`tools/outcome_asserts.py`, `data/outcome_asserts_base.md`). Each outcome now has an in-process test in
`tests/test_finish_rule.py`; a later task can judge each assertion below as a rule claim (retire by a wiring break)
or a wiring claim (keep).

| file | statements | outcomes named |
|---|---:|---|
| tests/test_disp001_launch.py | 3 | launch_failed 3 (decided before the cascade, stays in `finish_session`) |
| tests/test_disp002_breaker.py | 6 | breaker_tripped_merged 3, classifier_breaker 3 |
| tests/test_disp003_regate.py | 2 | stop_gate_unpassed 2 |
| tests/test_disp004r_cross_repo_push.py | 1 | session_failed 1 |
| tests/test_dispatch_model_receipt.py | 1 | model_substituted 1 |
| tests/test_dispatch_notify.py | 1 | session_failed 1 |
| tests/test_friction001_registration_premises.py | 2 | database_unavailable 2 |
| tests/test_friction002_auto_mode.py | 2 | classifier_breaker 2 |
| tests/test_friction002_stop_hook_gate.py | 2 | stop_gate_unpassed 2 |
| tests/test_friction002_worktree_only.py | 1 | session_failed 1 |
| tests/test_models.py | 1 | model_substituted 1 |
| tests/test_recall001_registration.py | 1 | session_failed 1 |
| tests/test_sel008_cross_project_waits_and_block_reason.py | 1 | session_failed 1 |
| tests/test_sel024_gate_record.py | 1 | stop_gate_unpassed 1 |
| tests/test_sel034_kept_worktree_events.py | 2 | session_failed 2 |
| tests/test_sel040_interrupted_session_resumed.py | 12 | interrupted 11, interrupted_thrice 1, stop_gate_unpassed 1 |
| tests/test_sel042_stopped_session_never_merges.py | 3 | hard_stopped 2, session_failed 1 |
| tests/test_sel052_held_alarm.py | 1 | stop_gate_unpassed 1 |
| tests/test_sel065_seven_filings.py | 2 | session_stopped 2 |
| tests/test_sel074_four_filings.py | 1 | stop_gate_unpassed 1 |
| tests/test_sel096_withdrawn_lines.py | 2 | session_failed 2 |
| tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py | 2 | hard_stopped 2 |

Also for that task: SEL-188R classed 54 tests "finish classification" (`data/part_a_count.md`). SEL-114's three
planted controls reach the finish through `lost_landing`, not this cascade, and are not this seam's. The RB1 finding
(three whole-pass tests carry "a non-zero exit with a committed RESULT blocks" as a side claim) is worth checking
there: each of those three is about something else, so none is a candidate to retire on this claim alone.
