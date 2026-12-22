72 findings (23 major, 36 minor, 13 note); 4 fixed, 19 queued (SEL-273, SEL-274), 49 declined (48 wont_fix, 1 duplicate).

# RESULT: REVIEW-016, 14948 changed lines of seldon's code merged since 25072c8c

**Task:** `cc_tasks/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c.md` (no addenda). **Date:** 2026-12-22.
**Record:** `docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/`: `review.md` (the findings table),
`findings.yaml`, the five reviewers' reports and `issues.jsonl`.

Recall used: seldon:2026-12-05_REVIEW-014_review_1183_changed_lines_of_seldon_code_merged_since_3a927a6b_RESULT, seldon:LESSON-002, seldon:LESSON-004

## What was wrong and is fixed

Three of the four let the machine go past something the operator had said; the fourth left a session spending unwatched.
Each was major, was confirmed by a test that failed on the base code, and passes now. The tests are in
`tests/test_review016_the_operators_word_and_a_lost_holders_session.py`; the red run is `docs/evidence/review016/red_before_fix.txt`.

| Id | Class | What happened | What happens now | Test |
|----|----|----|----|----|
| F-01 | operator_authority | If the model registry did not load, the machine-wide stop file was ignored without a word, and the pass claimed a task | The pass refuses with `machine_stop_unread` and rings once at the streak's threshold; `status`, `seldon go` and the release step say it | `test_a_pass_that_cannot_look_for_the_machine_stop_evaluates_nothing` |
| F-02 | operator_authority | A block reading "waits on SEL-158, and on the operator's word" was lifted once SEL-158 landed | Any words beyond the waited tasks make it a hold | `test_a_block_that_adds_anything_to_its_wait_is_a_hold` |
| F-03 | operator_authority | A release rolled back by hand was put back by the next promotion or trial | It is passed over until a newer commit, or until a person promotes it | `test_a_consumer_rolled_back_by_hand_is_not_moved_again_by_its_trial`, `test_a_current_rolled_back_by_hand_is_not_promoted_again_until_a_newer_commit` |
| F-04 | unbounded_spend | When an in-place holder died alone, its session kept running and spending, and another could be launched beside it | The launch records the session's process, and the next pass ends it before blocking the task | `test_the_session_a_dead_in_place_holder_left_is_ended_before_its_task_is_blocked` |

**One effect to expect from F-02:** a block already in the graph that adds words to its wait now stays blocked until a
person lifts it.

**Rulings amended to match, each a pending register record decided by this task:** AD-038-R57 (F-01), AD-038-R55 (F-02),
AD-037-R34 and AD-037-R27 (F-03).

## Coverage

- **Range:** `25072c8c..7a7edf85`, an ancestor of `main` (exit 0). 75 files and 14,948 lines, re-counted by script.
- REVIEW-015 was filed over the same base and has no RESULT, so nothing in this range had been reviewed before.
- **How it ran:** five diffs in `/tmp/seldon_dec_span`, each at most 2,998 lines, each read by one fresh general-purpose
  subagent with the three-part prompt. Together they used 1,502,258 tokens. None ran subagents or the suite.
- **Checking:** the five reports hold 105 findings, merged into 72. `review.md` says which claims were run here, which
  were confirmed on reading, and which are still the reviewer's reading (PLAUSIBLE).
- **Duplicate:** F-56 repeats REVIEW-011 F-14.

## Follow-up tasks (two, both after this task, test-first)

- **SEL-273** (`3dac52f4`), F-05 to F-12. A re-merge skips the coordination lane's write check; a gate runs under the filing
  lock; a repository that cannot launch uses up the machine's usage-limit trial; a broken scheduled run holds launches
  without ringing; a non-UTF-8 file, a malformed register or a dead release link raises. It also brings two rulings and
  the README into line with the spend stop, which is off by the operator's decision. It may not turn the stop on.
- **SEL-274** (`9029db54`), F-13 to F-23. The merge gate can miss tests a change needs, or count a timed-out gate as having
  run them; `ReadMcpResourceDirTool` passes a `**Network:** none` header; a printed receipt template counts as rows read;
  a clean install lacks `coverage`.

Both passed `part_criteria` (`section_found: True` for A and B) and `touches_lint.py`. The failure-class lookup offered
only candidate groups, so their lines say `none`.

## Orphans (`review_findings.py orphans`)

23 of 72: F-01 to F-04 until this task completes, F-05 to F-23 until SEL-273 and SEL-274 do. `review_findings.py check`: OK.

## Suite

The full suite passes on this branch with the fixes in: **6,506 passed, 8 skipped, no failures**. It ran at `3174cb37`'s
code (nothing under `seldon/`, `tests/` or `scripts/` changed after it) in two halves at once, every second test file in
each, 4 workers per half: 3,253 passed and 1 skipped (37 min), 3,253 passed and 7 skipped (37 min), both EXIT=0.

`seldon verify --strict` exits 2 on two issues in files this task did not touch: three documents whose hashes moved, and
1,066 governed documents never cataloged (that count includes task files from October).

## Departures

- `issues` ran once, after the fixes were made and the follow-ups filed, so it already carried every final disposition and
  Part B's re-run was not needed (72 created, 0 failed).
- It still reads `<repo>/seldon_events.jsonl`, so it ran with a temporary link to the sealed store, removed afterwards.

## Left outside the worktree

Nothing. `/tmp/seldon_dec_span`, `/tmp/REVIEW-016_base` and this task's `/tmp/r16_*` files were removed by exact path.

## Spend

1,942,254 tokens at Part A's boundary (`part_complete`), against an estimate of 1.4M for the whole task: over the
estimate. The five reviewers account for 1,502,258 of it. Part B's figure is on its own `part_complete` record.
