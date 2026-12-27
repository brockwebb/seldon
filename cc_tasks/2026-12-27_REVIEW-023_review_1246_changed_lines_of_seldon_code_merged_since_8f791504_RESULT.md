12 findings (7 minor, 5 note; no blocker, no major); 0 fixed, 5 queued (SEL-331, SEL-332), 7 declined (5 wont_fix, 2 duplicate).

# RESULT: REVIEW-023, 1246 changed lines of seldon's code merged since 8f791504

**Task:** `cc_tasks/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504.md` (no addenda). **Date:** 2026-12-27.
**Record:** `docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/`: `review.md` (the findings table),
`findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red_queued.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802_RESULT, seldon:2026-12-26_SEL-327_the_signal_guard_reads_three_more_spellings_one_of_them_its_own_start_line_RESULT, seldon:LESSON-004

**Nothing here can lose data, spend without bound or take the operator's authority.** So this review changed no code.

## Follow-up tasks (two, both after this one, test-first)

- **SEL-331** (`cec5c0c0`), four findings:
  - **F-01:** a merged task held for its return can have the same block reason written again on every pass, because a text cut at 400
    characters is compared with its stripped copy.
  - **F-03:** a consumer whose checkout is missing overwrites a held task's true block reason. The ruling's notes say it changes nothing.
  - **F-04:** a finish that names a `gate_recorded` event the store lacks is accepted as evidence.
  - **F-05:** a tracked event store that an ignore rule also matches comes back untracked from `seldon events cut-over --back`.
- **SEL-332** (`01b0bd77`), one finding:
  - **F-02:** a `pkill` still passes the signal guard behind an option after `-c` (`bash -c -x '...'`), and behind the recommended
    start line followed by `--`. SEL-327 closed one spelling at each place.

All five are shown by failing tests in `red_tests_queued.py` (9 cases, all red, each for its own fault). Both tasks passed
`part_criteria` (`section_found: True`) and `touches_lint.py`. No failure class holds these faults, so their lines say `none`.

## Declined

- **F-06, `wont_fix`:** the completion guard does not ask for the return when a held merge has a full gate. ADDENDUM 59 section 5 says so
  on purpose, though the ruling's own sentence reads otherwise. Making the two agree is a decision, not a fix.
- **F-07, `wont_fix`:** nothing reports that git ignores a project's event store. No ruling asks for the report. SEL-323's RESULT names the
  one project known to stand so.
- **F-08, `wont_fix`:** an unbounded search in the gate budget. Measured on seldon's store: 0.4 s at worst.
- **F-09 and F-10, `wont_fix`:** notes that no test shows.
- **F-11 and F-12, duplicates** of REVIEW-021 F-12 (the README has no first project) and F-09 (the guard is a list of spellings).

## Coverage

- **Range:** `8f791504..63b6a147`, an ancestor of `main` (exit 0). 20 files and 1,246 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It used 312,914 tokens and ran neither
  the suite nor subagents.
- **Checking:** the report's 14 findings became 12 rows. Every row was read at its live lines.
- **Two severities changed:** F-01 from major to minor (it loses nothing, and ADDENDUM 59 says no task is held for that refusal now), and
  F-05 from note to minor (a test shows it).

## Orphans (`review_findings.py orphans`)

5 of 12: F-01 to F-05, until SEL-331 and SEL-332 complete. `review_findings.py check`: OK.

## Tests run

The 9 queued cases, red as intended (36 s). No code was changed, so no other test was run.

## Departures

- `issues` ran once, after both tasks were filed, so it already carried every final disposition and Part B's re-run was not needed
  (12 created, 0 failed).
- **A password was printed in this session's transcript.** To check that a shell takes options after `-c`, I ran `zsh -c -x`, which traced
  `~/.zshenv` and with it the Neo4j password set there. It is in the local transcript only, and in no file of this repository. The same
  account serves every graph on this machine.

## Left outside the worktree

Nothing. `/tmp/seldon_span_r8`, which held the diff and this task's scripts and logs, was removed by exact path. No tree was copied.

## Spend

499,693 tokens at `part_complete` for Part A, against an estimate of 450k for the whole task: over the estimate. The reviewer accounts for
312,914 of it. Part B's figure is on its own `part_complete` record.
