# SEL-355: a failed git read spends no re-gate, and a redrive and the stuck alarm use the readings their neighbours use

**Status:** proposed
**Author:** REVIEW-025 (a dispatched session that did not write the reviewed code), 2026-12-28, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989
**Found in:** seldon:docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/review.md#F-03
**Failure class:** base_not_on_main | seen before: first | cause: git's error exit is read as its answer no, and two pairs of functions each keep their own copy of one reading (record: docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/findings.yaml F-03, F-05, F-07) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R42 as amended by ADDENDUM 63 (one re-gate per task, and which re-gate can never come), AD-034-R23 and AD-038-R2 as amended by ADDENDUM 64 (a launch that did no work is passed over; a person may name the route), DN-006 decision 6b (the stuck thresholds).
**Prior art:** `seldon/release.py:519` already separates git's exit 1 (no) from an error, which it raises. One definition of a state, as SEL-135 applied it to the landed outcomes. No departure.
**Spend:** est. 300k tokens. Basis: three small findings with their red tests written, against SEL-331's 350k for four.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/core/redrive.py, seldon/core/interruption.py, seldon/core/dispatch.py, tests/test_sel355_a_reading_agrees_with_the_one_beside_it.py, docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`. The line
numbers are those of 2026-12-28; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: three readings that disagree with the one beside them

Move the tests of F-03, F-05 and F-07 from `docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/red_tests_queued.py` into
`tests/test_sel355_a_reading_agrees_with_the_one_beside_it.py`, run them red, then fix.

1. F-03 (`is_ancestor` in `dispatch_worktree.regate_main_red`): `git merge-base --is-ancestor` exits 1 for no and 128 for an error, and
   both are read as no. The task's one re-gate is then recorded `refused: base_not_on_main`, which is false, and never comes. Raise on any
   other exit code; `dispatch._main_red_regate` reports an exception and the next pass asks again. Two cases to settle and test: one
   task's unreadable commit must not keep the pass from the other tasks, and a base commit that is truly gone from the repository also
   exits 128, on every pass, so say what ends that one.
2. F-05 (`redrive.kept_route`, `redrive.route_of`): both take the newest finish, while the relaunch passes over a launch that did no work
   (`interruption._redriven_finish`). After a `launch_failed` or `usage_limit` that followed a redriven merge block, `--fresh` and `--regate`
   are refused although the relaunch would go on in the kept tree. Read the finish in one place, for all three. Check what the automatic
   redrive of a `usage_limit` stop then does: its route is now read too, and it must not turn into a merge nobody asked for.
3. F-07 (`dispatch.load_dispatch_config`): the stuck alarm counts a file's static-check failures under their codes (SEL-343), and
   `stuck_after_passes_by_criterion` refuses those codes. Name the codes once, where `static_checks` writes them, and accept them. Add a test
   that a code `static_checks` can return and the setting refuses is red.
4. Run the tests the changes touch.
5. Set the rows of F-03, F-05 and F-07 in `docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/findings.yaml` to `disposition: fixed` with the new `test:` (or
   `rejected` or `wont_fix` with `evidence:`), keep `task:`, remove the moved tests from `red_tests_queued.py` (and the file when it
   is empty; the other follow-up holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel355_a_reading_agrees_with_the_one_beside_it.py -q -p no:cacheprovider` passes.

**This task may not:** change when R42 is due, how many re-gates a task gets, or a threshold's default; or edit a file in another repository.
