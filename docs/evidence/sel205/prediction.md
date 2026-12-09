# SEL-205 Part A: count and predict (written and committed before the first code change)

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-09_SEL-205_seam_7_finish_classification_is_extracted_as_a_rule_and_tested_in_process.md`
(no addenda; globbed). **Governing:** AD-041-R1, R5, R7, R8; plan item 7; SEL-188R `plan_extension.md` R4.
**Newest whole-suite JUnit:** `logs/dispatch/2026-12-09_DIAG-008_…gate.20261209T125157Z-7ecb5c50.p37877.junit.xml`
(5,698 tests; called "newest" below). **SEL-186's terms:** the seconds of SEL-186's merge-gate JUnit, as SEL-188R
classed them.

## 1. The count (step 1)

Tools: `tools/part_a_count.py` (output `data/part_a_count.md`), `tools/outcome_asserts.py` (output
`data/outcome_asserts_base.md`).

- **SEL-188R classed 54 tests "finish classification":** 30 one-claim (21.0 s in SEL-186's terms, 23.5 s newest) and
  24 two-claim (425.0 s; 557.8 s newest), in 20 files.
- **The plan's three tests** (`tests/test_dispatch_launch.py`), all of which reach the cascade's one `session_failed`
  branch (`code != 0 or not committed or graph_state not in (…)`):

  | test | SEL-188R | SEL-186 s | newest s | claims, read here |
  |---|---|---:|---:|---|
  | `test_a_failing_session_blocks_the_task_and_is_never_retried` | R2, one-claim, moves | 10.70 | 9.33 | rule (exit 3 blocks); wiring (exit code and log path on the finish record, the graph walked to `blocked`, a second pass does not relaunch it) |
  | `test_a_zero_exit_with_no_result_file_still_blocks` | R2, one-claim, moves | 7.76 | 7.93 | rule (exit 0 without a RESULT blocks); wiring (graph `blocked`, `result_present` on the record) |
  | `test_a_result_not_committed_on_the_branch_still_blocks` | R2 + W, two-claim | 7.43 | 8.32 | rule (an uncommitted RESULT blocks); wiring (the RESULT is read from the *branch*, not the worktree's disk; the worktree is kept) |
  | **total** | | **25.89** | **25.58** | |

- **Correction to SEL-188R, SEL-196's way:** the first two are not one-claim. Each also asserts the graph walk to
  `blocked` and fields of the finish record, which a pure rule test cannot show. All three are decided here as
  two-claim tests by hand-made breaks (as SEL-195 and SEL-196 did after finding "moves" tests that were sole carriers).
- **`EVENT_FINISHED` / `dispatch_finished` is named in 51 test files** (the filing said 37; the count grew with
  SEL-1xx tests since). Of those, **22 files hold 50 assertion statements that name one of the cascade's outcome
  words** (`session_failed` 10, `interrupted` 11, `stop_gate_unpassed` 8, `classifier_breaker` 5, `hard_stopped` 4,
  `launch_failed` 3, `breaker_tripped_merged` 3, `model_substituted` 2, `database_unavailable` 2, `session_stopped`
  2, `interrupted_thrice` 1). The three plan tests assert `ok is False` and the graph state, not an outcome word, so
  they are not in that count. Those 50 are classed by outcome in `data/outcome_asserts_base.md` and are listed for a
  later task in `before_after.md`; this task does not edit those files (task step B4).
- **SEL-114's three planted controls** (classed "finish classification") reach the finish through
  `lost_landing` (a reaped supervisor), not through `finish_session`'s cascade. A break of the cascade cannot reach
  them; they are not this seam's.

## 2. What will be extracted

`classify_finish(facts) -> outcome` in `seldon/core/finish_rule.py`: the order of the cascade (breaker not green,
database unreadable, terminal task, hard stop, andon, interruption, Stop gate unpassed, failed session, model
substituted, merge). Three facts are read today only when the cascade reaches them: the hard stops and the andon
(each a full read of the event store) and the interruption reading (`interruption_reading`, which also stamps
`ended_at` from the clock). Reading them first would add two store reads to every finish and move `ended_at`; so, as
SEL-196 did for `coverage_decision`, the rule takes those three as zero-argument readers and asks them only when the
cascade reaches them. The rule tests pass constants.

## 3. Hypotheses, each with its refutation

- **H1 (the rule is cheap).** The rule tests' call times sum to under 0.5 s, and every call is under 0.05 s run
  alone. *Refuted if* either bound is passed (as SEL-196 found, the first test on an xdist worker may pass the
  per-call bound under load; that is reported, not explained away).
- **H2 (which tests go).** Wiring breaks, each run over the finish set (the files that drive `finish_session`, below):
  - **WB1, the RESULT read from the worktree's disk instead of the branch:** caught by
    `test_a_result_not_committed_on_the_branch_still_blocks` **alone**. So that test is **kept**.
  - **WB2, `committed` always true; WB3, the `session_failed` branch merges instead of blocking; WB4, the exit code
    recorded as 0:** each caught by both cases of `test_dispatch_serial_transcript.py` (its t2 is a failing session
    with exit 1 and no RESULT, recorded byte for byte, over several passes).
  - **WB5, a blocked task relaunched by the next pass** (`DISPATCHABLE_STATES` widened to `blocked`): caught by the
    transcript and by other files, not by `test_a_failing_session…` alone.
  - So **`test_a_failing_session_blocks_the_task_and_is_never_retried` and
    `test_a_zero_exit_with_no_result_file_still_blocks` are retired**, and `test_a_result_not_committed…` kept.
  - *Refuted if* any break is caught only by one of the two tests predicted retired (then it is kept), or WB1 is
    caught by another test (then the third is retired).
- **H3 (the saving).** About **18.5 test-s in SEL-186's terms** (10.70 + 7.76; newest 17.3 s), less the rule file's
  cost (about 1 s, xdist setup, as SEL-196's 22-test file cost 1.1 s). **Band: 0 to 26 s** (none to all three
  retired). The plan's 80 to 110 s is in SEL-172's terms, before seams 1 and 2 cut every scaffold test; in SEL-186's
  terms the three tests hold 25.9 s, so **the plan's figure cannot be reached** and is refuted on its face.
  *Refuted if* the retired tests' own seconds, less the rule file's, fall outside 0 to 26 s.
- **H4 (the rule tests are stronger).** Rule breaks on the branch, each in the rule module: RB1 drop the exit-code
  test from the failed-session branch; RB2 let a terminal task through; RB3 swap the order of the hard stop and the
  andon; RB4 let the third interruption through as `interrupted`; RB5 let an unverified model merge. Each is caught by
  `tests/test_finish_rule.py`. On the base, RB1 (a session with a committed RESULT and a non-zero exit) is expected to
  be caught by no test in the finish set except the transcript-free ones that exit non-zero with a RESULT, which I
  expect to be none. *Refuted if* a rule break is missed by the rule tests.
- **H5 (no behaviour changed, AD-041-R8).** On the branch every test of the finish set passes, and both serial
  transcript cases pass unedited. The seeds (S01, S04, S11, S13, S14, S15, S17, S21, each alone) fail on the branch
  exactly the tests they fail on the base over the touched files; S11 (`qc.parallel_opt_ins`) and S01
  (`adopt._kit_dir`) fail nothing in them. *Refuted if* any test changes verdict or a seed's catch differs.

## 4. The finish set (the files the breaks run over)

`test_dispatch_launch.py`, `test_dispatch_serial_transcript.py`, `test_friction002_worktree_only.py`,
`test_sel042_stopped_session_never_merges.py`, `test_friction002_stop_hook_gate.py`,
`test_sel040_interrupted_session_resumed.py`, `test_disp002_breaker.py`, `test_dispatch_model_receipt.py`,
`test_friction002_auto_mode.py`, `test_disp001_launch.py`, `test_dispatch_notify.py`,
`test_disp004r_cross_repo_push.py` (1,447 s in the newest JUnit). `test_sel065_seven_filings.py` (1,212 s) is run
only for its andon tests (`-k andon`). The claims "caught by no other test" are claims over this set.
