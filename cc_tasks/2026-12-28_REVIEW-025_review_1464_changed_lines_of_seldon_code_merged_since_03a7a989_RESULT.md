10 findings (2 major, 5 minor, 3 note; no blocker); 2 fixed, 5 queued (SEL-355, SEL-356), 3 declined (1 wont_fix, 2 duplicate).

# RESULT: REVIEW-025, 1464 changed lines of seldon's code merged since 03a7a989

**Task:** `cc_tasks/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989.md` (no addenda). **Date:** 2026-12-28.
**Record:** `docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147_RESULT

**A pass could merge or relaunch a task over a person's hold. It no longer can.**

## Fixed here: the operator's authority (both major)

A person holds a task with `seldon task update <id> --state blocked --reason "..."`, and only a hand lifts that (AD-038 ADDENDUM 27, section 3).
The passes asked only whether the task was `blocked`, not who had blocked it.

- **F-01:** after a redrive of a merge-blocked task, a hold set before the next pass was ignored and the branch reached `main`. SEL-344, in this
  range, made this possible.
- **F-02:** five more paths had the same fault. I found them by looking for it beside F-01:
  - the re-gate of a red that was main's, which since SEL-339 needs no green main;
  - the regate of a Stop gate that did not pass;
  - the re-merge after the classifier breaker;
  - the landing of a dead supervisor's branch;
  - the automatic redrive.

All six now ask one function, `redrive.held_by_hand`. A held task keeps its one automatic re-gate for later.

**What changes for a person:** replacing the reason of a blocked task now stops the pass from lifting it, even if the new words were only a note.
`seldon dispatch redrive <id>` or `seldon dispatch regate <id>` lifts it. In the stores of seldon, factory and squiddy no such lift had yet
gone through these six paths.

**Tests:** `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py`, 19 cases: 16 red before the fix, all green after. The other 3 are what must still
go through. F-01's record names `test_a_hold_set_after_a_redrive_stops_the_merge_and_a_new_redrive_asks_for_it_again`; F-02's names
`test_a_repair_of_mains_red_is_not_regated_over_a_hold_and_its_one_regate_is_not_spent`.

## Follow-up tasks (two, both after this one, test-first)

- **SEL-355** (`da629bb6`):
  - **F-03:** one failed git read is recorded as "main does not hold the base" and spends the task's only automatic re-gate.
  - **F-05:** after a relaunch that did no work, `--fresh` and `--regate` are refused although the merge block still stands.
  - **F-07:** the stuck alarm prints names (`no_header`, `model_not_in_lock`) that its threshold setting refuses.
- **SEL-356** (`77a08a75`):
  - **F-04:** a cut-over commit git cannot show is read as "no cut-over", so a new empty event store may be made.
  - **F-06:** `bash -rcfile FILE` and `-init-file FILE`, with one dash, hide a `pkill` from the signal guard.

Ten cases in `red_tests_queued.py` show the five, each red for its own fault. Both tasks passed `part_criteria` (`section_found: True`) and
`touches_lint.py`. No failure class holds any of these faults.

## Declined

- **F-08, `wont_fix`:** a comment in `seldon.yaml` says a `must_run` file always runs. It can be left out of the budget. No test shows a comment.
- **F-09 and F-10, duplicates** of REVIEW-019 F-10 (`max_age_s` is read by nothing) and REVIEW-021 F-09 (the guard is a list of spellings).

## Coverage

- **Range:** `03a7a989..d74f8e5e`, an ancestor of `main` (exit 0). 18 files and 1464 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported all 17 changed modules alone
  and ran most of their changed functions on made-up cases. It ran neither the suite nor subagents.
- **Read and not run by it:** the write paths that need Neo4j, the launch paths and the MCP functions.
- **Checking:** every finding was read at its live lines. F-06 was major in the report and is minor here, as REVIEW-024 F-05 was for the same guard.

## Orphans (`review_findings.py orphans`)

7 of 10: F-01 and F-02 until this task completes, F-03 to F-07 until SEL-355 and SEL-356 do. `review_findings.py check`: OK.

## Tests run

The files that drive the changed paths, with the serial transcript and the source-reader check: 358 passed in 709 s. The whole suite was not run.

## Departures

- `issues` ran once, after both tasks were filed, so it already carried every final disposition and Part B's re-run was not needed (10 created, 0
  failed).
- Filing the two tasks ran past a two-minute shell limit. SEL-355 had registered; nothing of SEL-356 had been written, and it was filed again.

## Left outside the worktree

Nothing. `/tmp/seldon_span_r10`, which held the diff, the reviewer's work directory and this task's scripts, was removed by exact path. No tree was
copied.

## Spend

501,231 tokens at `part_complete` for Part A, already over the estimate of 450k for the whole task. The reviewer accounts for 277,447 of it. Most
of Part B's work was done by then too. The final figure is on Part B's own `part_complete` record.
