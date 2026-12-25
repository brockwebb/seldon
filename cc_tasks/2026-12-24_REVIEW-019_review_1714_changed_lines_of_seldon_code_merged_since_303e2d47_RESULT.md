10 findings (2 major, 6 minor, 2 note); 1 fixed, 5 queued (SEL-303), 4 declined (4 wont_fix).

# RESULT: REVIEW-019, 1714 changed lines of seldon's code merged since 303e2d47

**Task:** `cc_tasks/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47.md` (no addenda). **Date:** 2026-12-25.
**Record:** `docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/`: `review.md` (the findings table),
`findings.yaml`, `reviewer.md` (the report, verbatim), `red_before_fix.txt`, `red_tests_queued.py`, `red_queued.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87_RESULT

## What was wrong and is fixed

**F-01 (major, operator_authority): the end of a session could still write over a withdrawal.** REVIEW-018 closed this for the
start of a task. At the end of one, the dispatcher read the task's state, wrote its records, and only then set the task to
`blocked` or `completed`. Each of those writes can wait up to 300 seconds for the event store's lock. If the operator
withdrew the task in between, the withdrawal was lost. A `blocked` task is one the dispatcher may launch or merge again.

Both moves now go through only if the task is still `in_progress` in the event log:

- **Blocking** (`_block` in `seldon/commands/dispatch.py`, which every unmerged finish uses): the task stays withdrawn, and the
  dispatcher says so.
- **Completing after a merge** (`_finish_merged` in `seldon/commands/dispatch_worktree.py`): the merge is already on main and is
  still recorded as `merged`, but the task stays withdrawn and gets no completion time.

Tests: `tests/test_review019_a_finish_never_writes_over_a_withdrawal.py`, two cases, both red on the reviewed code and green now:

- `test_a_task_withdrawn_while_its_failed_finish_is_written_stays_withdrawn`
- `test_a_task_withdrawn_while_its_merge_is_recorded_stays_withdrawn`

**What the fix does not cover:** a session's own `seldon cc complete`, the pruner's withdrawal of old proposals, and the step
that closes an answered filing still write without comparing.

## Coverage

- **Range:** `303e2d47..5e118bed`, an ancestor of `main` (exit 0). 26 files and 1,714 lines, re-counted.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It used 314,228 tokens,
  and ran neither the suite nor subagents.
- **Checking:** the report's 12 findings became 10 rows. F-01 to F-06 were each shown by a failing test here; F-07 to F-10
  were read at their live lines.
- **Two severities were lowered** from the report's major to minor, F-04 and F-07; `review.md` gives the reasons.

## Follow-up task (one, after this task, test-first)

**SEL-303** (`9af0f0d4`), all class `other`. The merge gate now runs a chosen part of the suite (SEL-293), and five places still
assume the whole:

- **F-02 (major):** when a project declares no test command, the one derived keeps options such as `--ignore` and
  `--cov-fail-under`. A file the project excludes can then run, and a passing gate can fail on coverage. No project on this
  machine is affected today.
- **F-03 (minor):** when the plan cannot be made, the fallback forgets a `**Gate:** full` header and main's failed files.
- **F-04 (minor):** when many files are missing from the reach table, they crowd out the tests known to reach the change.
- **F-05 (minor):** changing only `budget.seconds` is refused until four other values are copied.
- **F-06 (minor):** `seldon dispatch status` gives the wrong reason for a gate that is not planned.

Their red tests are written, in `red_tests_queued.py`; SEL-303 moves them into `tests/`. The task passed `part_criteria`
(`section_found: True`) and `touches_lint.py`. The failure-class lookups returned no class, so its line says `none`.

## Orphans (`review_findings.py orphans`)

6 of 10: F-01 until this task completes, F-02 to F-06 until SEL-303 does. `review_findings.py check`: OK.

## Suite

**The full suite is not all green: 7,349 passed, 8 skipped, 2 failed**, at the final code (`36117eb8`), in two halves at
once with 4 workers each. The halves took 93 and 88 minutes, at a machine load of 84 to 233 on 10 cores. Neither failure
comes from this change:

- `tests/test_dispatch_parallel_held.py::test_every_dispatch_block_in_the_portfolio_is_held_at_one` is already red on main, and
  SEL-300 is filed to fix it. It reads the other projects' configuration files.
- `tests/test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py::test_the_wait_is_bounded_by_filings_index_lock_wait_s_and_the_index_is_left_as_found`
  counts how many tries fit in a timed wait and saw one where it wants two. Its file passed when run alone afterwards (5 passed).
  The likely cause is the load; that was not shown.

`seldon verify` was not run.

## Departures

- `issues` ran once, after the fix was made and SEL-303 filed, so it already carried every final disposition and Part B's
  re-run was not needed (10 created, 0 failed).
- `part-complete --part A` was run after Part B's fix for the same reason, so its token figure covers both.

## Left outside the worktree

Nothing. `/tmp/seldon_span_k4`, which held the diff and this task's scripts and logs, was removed by exact path. No tree was
copied.

## Spend

536,946 tokens at `part_complete` for Part A, against an estimate of 400k for the whole task: over the estimate. The
reviewer accounts for 314,228 of it. Part B's figure is on its own `part_complete` record.
