# SEL-368: one bad setting, one odd path and one held task each stop only themselves

**Status:** proposed
**Author:** REVIEW-027 (a dispatched session that did not write the reviewed code), 2026-12-29, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de
**Found in:** seldon:docs/reviews/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de/review.md#F-01
**Failure class:** none (no class holds seldon/core/cadence.py, regate_unreadable or automatic_redrive) | seen before: first | cause: an error or a refusal that belongs to one item is raised past the loop or the reader that handles the others' (record: docs/reviews/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de/findings.yaml F-01, F-02, F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R79 (main's settings that do not load leave the gate on the session's); SEL-349's rule that one unreadable candidate stops only itself; REVIEW-026 F-01 (a hold refuses the write).
**Prior art:** fault isolation per work item (the bulkhead pattern) and one error type at a module's boundary; the internal precedents are the three rulings above. No departure.
**Spend:** est. 250k tokens. Basis: three small findings with their red tests written, the same as SEL-360's estimate.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, seldon/core/redrive.py, seldon/core/worktree.py, seldon/commands/dispatch_worktree.py, tests/test_sel368_one_bad_item_stops_only_itself.py, docs/reviews/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md` (L2-1, L2-2, L2-4). The line numbers are those of
2026-12-29; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: three faults that reach past the item they belong to

Move the tests from `docs/reviews/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de/red_tests_queued.py` into `tests/test_sel368_one_bad_item_stops_only_itself.py`, run them red, then fix.

1. F-01 (`dispatch.load_dispatch_config`): raise `DispatchConfigError` for a `cadence` that `validate_cadence` refuses, with its words kept, as
   the neighbouring blocks do. Check each other loader the function calls for an error type it lets through, and add a case for each one
   found. Search for callers that catch `CadenceConfigError` from this function first. A `dispatch` that is no mapping is SEL-360's.
2. F-02 (`dispatch_worktree.regate`, `_merge`): a path list that goes into an event is spelled as `_error_text` spells a message, by one helper
   used at every place a path list becomes record data. The reading itself keeps the bytes, so a path still opens. Add a case for the merge
   round's `uncommitted_changes` block. Look for other events that hold paths read with `WT.git`, and say in the RESULT which were found.
3. F-05 (`redrive.auto_redrive`, `dispatch_worktree.merge_redriven`): a `RedriveRefused` for one task is said for that task, and the step goes on
   to the next, as `lift_satisfied_waits` does since REVIEW-027. Add a case for `merge_redriven`.
4. Run the tests the changes touch, with `tests/test_a_merge_gate_runs_under_mains_settings_now.py`,
   `tests/test_a_kept_branch_with_bytes_that_are_not_utf8_is_read.py`, `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py` and
   `tests/test_cadence.py`.
5. Set the rows of F-01, F-02 and F-05 in `docs/reviews/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de/findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with
   `evidence:`), keep `task:`, remove `red_tests_queued.py`, and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel368_one_bad_item_stops_only_itself.py -q -p no:cacheprovider` passes.

**This task may not:** loosen what a hold stops, change which settings a gate runs under, or edit a file in another repository.
