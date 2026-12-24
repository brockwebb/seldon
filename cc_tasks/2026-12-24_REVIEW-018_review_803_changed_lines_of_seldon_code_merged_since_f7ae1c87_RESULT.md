16 findings (6 major, 8 minor, 2 note); 1 fixed, 5 queued (SEL-290, SEL-291), 10 declined (9 wont_fix, 1 duplicate).

# RESULT: REVIEW-018, 803 changed lines of seldon's code merged since f7ae1c87

**Task:** `cc_tasks/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87.md` (no addenda). **Date:** 2026-12-24.
**Record:** `docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/`: `review.md` (the findings table),
`findings.yaml`, `reviewer.md` (the report, verbatim), `red_before_fix.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85_RESULT, seldon:LESSON-004

## What was wrong and is fixed

**F-01 (major, operator_authority): a withdrawal could still be written over.** REVIEW-017 had the claim and the regate read a
task's state again just before writing it. The write then waits for the event store's lock, up to 300 seconds while a merge
round holds it. If the operator's withdrawal got the lock first, the dispatcher wrote `in_progress` over it and launched or
merged the work.

The check and the write are now one step under that lock (`commit_writes(expect=...)` in `seldon/core/artifacts.py`). If the
task's last state in the event log is not the one the dispatcher read, nothing is written. It covers:

- the claim, both of its steps;
- the four places that reopen a blocked task to merge its kept work (now one function, `_reopen`);
- the redrive, automatic or by hand.

Tests: `tests/test_review018_a_withdrawal_is_never_written_over.py`, six cases. Five were red on the base code; the sixth was red on this fix's
first form (see Suite). All pass now:

- `test_a_task_withdrawn_after_the_claims_last_read_is_not_launched` (serial and parallel)
- `test_kept_work_withdrawn_after_the_regates_last_read_is_not_merged`
- `test_a_task_withdrawn_after_the_redrives_read_is_not_redriven`
- `test_a_change_the_graph_does_not_show_yet_is_read_from_the_log`
- `test_every_event_that_sets_a_state_is_read`

**Checked on the live logs, read-only:**

- Across the 22 repositories, 4,539 tasks were compared. No open task has a different state in its log, so the check should
  refuse no launch that is good today. An open task with no state in the log at all (`91323c0a` in ai-readiness-kg) is not
  checked.
- One reading took at most 0.21 s, in a log of up to 56 MB. It is made while the store's lock is held.

**What the fix does not cover:** other callers of `transition_task` (the CLI, the block after a failed session) still write
the state they were handed.

## Coverage

- **Range:** `f7ae1c87..303e2d47`, an ancestor of `main` (exit 0). 12 files and 803 lines, re-counted.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It used 334,611 tokens,
  and ran neither the suite nor subagents.
- **Checking:** the report's 18 findings became 16 rows. F-01, F-02, F-04, F-05, F-06 and F-09 were run here; the rest were
  read at their live lines. `review.md` says which.
- **Duplicate:** F-13 repeats REVIEW-016 F-58.

## Follow-up tasks (two, after this task, test-first)

**SEL-290** (`963e74d0`), all major, class `other`:

- **F-02:** a session is killed when a record about it cannot be written. REVIEW-017's F-04 fix introduced this.
- **F-03:** a claim that is refused still uses up the machine's one usage-limit trial, so every repository waits another hour.
- **F-04:** when a parallel or lane supervisor dies, its worktree and scratch folder are never removed. Two such trees are
  on disk in seldon now.

**SEL-291** (`61f817b8`), both major, class `other`:

- **F-05:** the tool gate lets a call through when the gate itself fails. One `Workflow` input does this today.
- **F-06:** a Python child started with `-E` or `-I` can run unseen while the reach table is recorded, so a scoped merge gate
  can miss a test. The report called this minor; it is major here, as REVIEW-017 F-07 was.

Both passed `part_criteria` (`section_found: True`) and `touches_lint.py`. The failure-class lookups returned no class, so each
line says `none`.

## Orphans (`review_findings.py orphans`)

6 of 16: F-01 until this task completes, F-02 to F-06 until SEL-290 and SEL-291 do. `review_findings.py check`: OK.

## Suite

**No single run of the full suite passed on the final code.** What ran:

1. The full suite at `7d947d69` (the first form of the fix), in two halves at once, 4 workers each: 7,081 passed, 8 skipped,
   **1 failed**. The failure, `tests/test_no_write_defaults_to_human.py::test_a_redrive_with_no_actor_stamps_the_sessions_actor`,
   was a fault in this fix: a state set through `artifact_updated` (how a graph repair sets one) was not read from the log.
2. The fault got its own red test (`test_every_event_that_sets_a_state_is_read`) and was fixed in `b8a623c0`, which changes
   one function, `events.last_state`.
3. At `b8a623c0`: the failing file passes (20 passed), and so do the 165 test files that name the dispatcher scaffold, the
   redrive, the regate or the task-transition functions: 2,802 passed, 1 skipped. The files were chosen by a text search,
   so the merge gate's own selection is the check on it.

The runs took 81 and 43 minutes, at a machine load of 45 to 184. `seldon verify` was not run.

## Departures

- `issues` ran once, after the fix was made and the follow-ups filed, so it already carried every final disposition and
  Part B's re-run was not needed (16 created, 0 failed).
- `part-complete --part A` was run after Part B's fix for the same reason, so its token figure covers both.

## Left outside the worktree

Nothing. `/tmp/seldon_dec_span3` (the diff), this task's `/tmp/r18_*` files and the six `r18_*` probe folders in the task's own
scratch folder were removed by exact path. No tree was copied.

## Spend

565,582 tokens at `part_complete` for Part A, against an estimate of 400k for the whole task: over the estimate. The
reviewer accounts for 334,611 of it. Part B's figure is on its own `part_complete` record.
