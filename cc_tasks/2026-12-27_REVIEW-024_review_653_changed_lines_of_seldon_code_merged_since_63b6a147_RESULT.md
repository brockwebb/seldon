8 findings (1 major, 4 minor, 3 note; no blocker); 0 fixed, 5 queued (SEL-340, SEL-341), 3 declined (1 wont_fix, 2 duplicate).

# RESULT: REVIEW-024, 653 changed lines of seldon's code merged since 63b6a147

**Task:** `cc_tasks/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147.md` (no addenda). **Date:** 2026-12-27.
**Record:** `docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/`: `review.md` (the findings table),
`findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red_queued.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504_RESULT

**Nothing here can lose data, spend without bound or take the operator's authority.** So this review changed no code.

## The one major finding

**F-01:** when a seldon task merges but still owes a return or a Part, a task in another repository that needs it is held as if it had never
merged. The reader keeps its own list of what counts as a merge, and that list lacks two of the three landed outcomes.

- While the seldon task is blocked, the hold is now called a wait, so it does not ring. Once that task completes, nothing ends the hold.
- Eight of seldon's 458 recorded finishes are of these two kinds, and seven are still read as unmerged. I did not look for a task held by one.

## Follow-up tasks (two, both after this one, test-first)

- **SEL-340** (`9ba6fcf9`):
  - **F-01**, above.
  - **F-03:** after a by-hand rollback of `current`, a held task's line still says `current` has held the change, and names a trial that
    would not bring it.
- **SEL-341** (`731430de`):
  - **F-02:** a return section that sets `**Kind:** filing` passes the Stop gate with its other headers unchecked. By reading, the
    consumer then refuses it late, or registers a return that is never launched.
  - **F-04:** `seldon events cut-over --back` leaves a formerly tracked store out of its commit when a later commit quotes the
    cut-over's subject and an ignore rule also matches the store.
  - **F-05:** a `pkill` in a script on stdin passes the signal guard behind `bash --rcfile FILE`, `bash --init-file FILE` or `zsh --emulate sh`.

All five are shown by failing tests in `red_tests_queued.py`: 11 cases, all red, each for its own fault. Two more cases, F-01's controls, pass.
Both tasks passed `part_criteria` (`section_found: True`) and `touches_lint.py`.

SEL-340's failure-class line carries `kind:stuck:release_lacks_change`, seen five times before, so it launches ahead of other work. No class
holds SEL-341's faults, so its line says `none`.

## Declined

- **F-06, `wont_fix`:** the README calls a file that stops at AD-028 the full registry of decisions. No test shows it, and it predates this change.
- **F-07 and F-08, duplicates** of REVIEW-021 F-12 (the README has no first project) and F-09 (the guard is a list of spellings).

## Coverage

- **Range:** `63b6a147..03a7a989`, an ancestor of `main` (exit 0). 13 files and 653 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It used 240,750 tokens. It imported all 13
  modules alone and ran their changed functions on made-up cases; it ran neither the suite nor subagents.
- **Read and not run by it:** `write_return` past the draft, `complete_returned`, `stop_gate`, `_stuck` and the real `_back`. The tests here run
  `_back`, and the Stop gate's reading of a section on Neo4j.
- **Checking:** the report's 11 findings became 8 rows. Every row was read at its live lines. No severity was changed.

## Orphans (`review_findings.py orphans`)

5 of 8: F-01 to F-05, until SEL-340 and SEL-341 complete. `review_findings.py check`: OK.

## Tests run

The 13 cases of `red_tests_queued.py`: 11 red as intended, 2 controls green. They ran in three parallel parts, the longest 52 s. No code was
changed, so no other test was run.

## Departure

`issues` ran once, after both tasks were filed, so it already carried every final disposition and Part B's re-run was not needed (8 created,
0 failed).

## Left outside the worktree

Nothing. `/tmp/seldon_span_r9`, which held the diff, the reviewer's work directory and this task's scripts, was removed by exact path. No tree was
copied.

## Spend

423,791 tokens at `part_complete` for Part A, against an estimate of 450k for the whole task. The reviewer accounts for 240,750 of it. Part B's
figure is on its own `part_complete` record.
