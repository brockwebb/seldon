16 findings (6 major, 8 minor, 2 note); 5 fixed, 3 queued (SEL-279), 8 declined (6 wont_fix, 2 duplicate).

# RESULT: REVIEW-017, 1313 changed lines of seldon's code merged since 7a7edf85

**Task:** `cc_tasks/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85.md` (no addenda). **Date:** 2026-12-23.
**Record:** `docs/reviews/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85/`: `review.md` (the findings table),
`findings.yaml`, `reviewer.md` (the report, verbatim), `red_before_fix.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c_RESULT, seldon:LESSON-004

## What was wrong and is fixed

SEL-273 and SEL-276 moved the gates a pass runs out of the filing lock. A person can now write while they run, for up to two
hours, and the pass then acted on what it had read before. The scheduled gate already had this fault; the move spread it to
every merge a pass makes.

| Id | Severity, class | What happened | What happens now |
|----|----|----|----|
| F-01 | major, operator_authority | A task withdrawn or blocked while the pass gated was put in progress and launched | The claim reads the task's state again and refuses (`claim_failed`, naming both states) |
| F-02 | major, operator_authority | Kept work withdrawn while its checks ran was merged into main | The regate reads the state again after the checks and leaves the work alone |
| F-03 | major, operator_authority | A stop file placed while the pass gated did not stop the launch that followed | The claim reads both stop files again, the project's and the machine's |
| F-04 | minor, unbounded_spend | If the dispatcher failed just after starting a session, the session ran on with nothing watching it | The session is ended before the failure is raised |
| F-05 | minor, unbounded_spend | Above one lane, a dead in-place holder's session was never ended and its claim held the queue | The parallel pass ends it, as the serial pass does |

Tests are in `tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py`, one per finding (10 cases): all 10 failed
on the base code and pass now. They are:

- F-01: `test_a_task_withdrawn_while_the_pass_gated_is_not_launched`
- F-02: `test_kept_work_withdrawn_while_its_checks_ran_is_not_merged`
- F-03: `test_a_stop_file_placed_while_the_pass_gated_stops_the_launch`
- F-04: `test_a_session_whose_holder_fails_after_the_spawn_is_ended`
- F-05: `test_above_one_lane_a_dead_in_place_holders_session_is_ended_and_its_task_blocked`

**What the fixes do not cover:**

- F-01 and F-02 read the state and then write it, in two statements. A change in the instant between them is still lost.
- A task withdrawn while the merge round's own gate runs is not covered.
- A Network header amended while the pass gates still launches under its old value (F-09, declined).

No ruling changed: AD-038-R57 already has every pass obey the stop file.

## Coverage

- **Range:** `7a7edf85..f7ae1c87`, an ancestor of `main` (exit 0). 27 files and 1,313 lines, re-counted by script.
- **How it ran:** one diff, `/tmp/seldon_dec_span2/change.diff`, read by one fresh general-purpose subagent with the
  three-part prompt. It used 347,797 tokens, and ran neither the suite nor subagents.
- **Checking:** the report's 18 findings became 16 rows. F-01 to F-05 and F-08 were run here; the rest were read at their
  live lines, and the reviewer had reproduced F-06 and F-07. `review.md` says which.
- **Duplicates:** F-15 and F-16 repeat REVIEW-016 F-58 and F-59.

## Follow-up task (one, after this task, test-first)

**SEL-279** (`568b53a7`), F-06 to F-08, all major and of class `other`:

- **F-06:** one registry value that only newer code accepts makes the running release refuse every pass, including the
  one that would promote the newer code.
- **F-07:** a file added in a new directory does not select the tests that walk the tree above it, so the merge gate can
  miss them.
- **F-08:** under `Network: none` the tool gate admits a Monitor WebSocket to any host and a remote Agent, and Monitor's
  commands are not in the egress record.

It passed `part_criteria` (`section_found: True`) and `touches_lint.py`. The failure-class lookups offered only a candidate
group, so its line says `none`. The filing look's graph search timed out at 60 s; its six hits were unrelated.

## Orphans (`review_findings.py orphans`)

8 of 16: F-01 to F-05 until this task completes, F-06 to F-08 until SEL-279 does. `review_findings.py check`: OK.

## Suite

The full suite passes on this branch with the fixes in: **6,734 passed, 8 skipped, no failures**. It ran at `ea54924e`'s code
(nothing under `seldon/`, `tests/` or `scripts/` changed after it) in two halves at once, every second test file in each, 4
workers per half: 3,574 passed (30 min), and 3,160 passed with 8 skipped (33 min), both EXIT=0. `seldon verify` was not run.

## Departures

- `issues` ran once, after the fixes were made and the follow-up filed, so it already carried every final disposition and
  Part B's re-run was not needed (16 created, 0 failed).
- `part-complete --part A` was run after Part B's fixes for the same reason, so its token figure covers both.

## Left outside the worktree

Nothing. `/tmp/seldon_dec_span2`, `/tmp/REVIEW-017_base` and this task's `/tmp/r17_*` files were removed by exact path.

## Spend

583,671 tokens at `part_complete` for Part A, against an estimate of 400k for the whole task: over the estimate. The
reviewer accounts for 347,797 of it, against the 230k to 250k a pass was estimated at. Part B's figure is on its own
`part_complete` record.
