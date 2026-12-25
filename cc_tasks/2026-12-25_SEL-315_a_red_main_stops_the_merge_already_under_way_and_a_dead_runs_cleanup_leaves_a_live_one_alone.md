# SEL-315: a red main stops the merge already under way, and a dead run's cleanup leaves a live one alone

**Status:** proposed
**Author:** REVIEW-020 (a dispatched session that did not write the reviewed code), 2026-12-25, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed
**Found in:** seldon:docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/review.md#F-04
**Failure class:** none (no class holds main_run_died; seldon/commands/dispatch_worktree.py and seldon/commands/dispatch_main_run.py returned only a candidate group) | seen before: first | cause: SEL-294 let main's run go on beside merges and runs by hand, and two places still assume it is alone (record: docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/findings.yaml F-04 and F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R39 (a red main closes merges), AD-034-R72 and Amendments 53.1 and 53.2 (main's run beside the queue), AD-037-R16 as SEL-271 applies it before the fast-forward.
**Prior art:** Kung and Robinson 1981 (validate what was read before writing), and check and use as one step under the lock (CWE-367), both already cited by this code. No departure.
**Spend:** est. 400k tokens. Basis: two findings, one with its red test written, against SEL-303's 600k for five.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/dispatch_main_run.py, seldon/commands/dispatch_gate.py, tests/test_sel315_a_red_main_stops_the_merge_under_way.py, docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/findings.yaml` (F-04 and F-05), `red_tests_queued.py` beside it, and `reviewer.md` (L1-1, L2-1,
L4-1). The line numbers are those of 2026-12-25; read each live line again before changing it. Follow the
fixing-a-fault skill.

## Part A: two places that still assume main's run is alone

Write F-04's test and move F-05's from `red_tests_queued.py`, both into
`tests/test_sel315_a_red_main_stops_the_merge_under_way.py`, run them red, then fix.

1. F-04, the test: a merge round whose gate command appends a red scheduled `gate_run` while it runs. The branch must
   not reach main on evidence made without that closure.
2. F-04, the fix: read `gate_plan.main_red` again under the pass lease, before the fast-forward, beside SEL-271's
   reading of the task's own state. When it is a red the round did not start from, the evidence was made without the
   closure: give the locks back and take the next attempt under the new one. `closure_admits` admits any gate of the
   round's own (`regate`, `merge_gate`) because the round is taken to have applied the closure, so it cannot decide this
   as it stands. A closure lifted meanwhile needs no new attempt. Decide what a round does on its last attempt, and
   block with a reason that names the red run. Correct the comment that says no run on main is made while a session is
   in flight. Read what `red_shared` does with the closure, which it takes from the same reading.
3. F-05, the fix: `dispatch_main_run._died` signals only what the dead child started. Hold the scratch checkout's lock
   (`dispatch_gate._main_lock`, not waited for) while signalling, and signal nothing when another run holds it; or
   record the gate's process group when it starts and signal that one. A child that died waiting for the slot started
   nothing. Keep `test_a_killed_run_is_recorded_once_its_gate_is_stopped_and_it_runs_again` green as it is.
4. Run the tests the changes touch.
5. Set the rows of F-04 and F-05 in `docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/findings.yaml` to `disposition: fixed` with their new `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep their `task:`, remove `red_tests_queued.py`, and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel315_a_red_main_stops_the_merge_under_way.py -q -p no:cacheprovider` passes.

**This task may not:** make main's run hold the queue again, let a merge through under a red main on evidence made
without its closure, or edit a file in another repository.
