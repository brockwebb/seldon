# SEL-331: a held task's reason is written once, its evidence is looked up, and a store comes back as it was

**Status:** proposed
**Author:** REVIEW-023 (a dispatched session that did not write the reviewed code), 2026-12-27, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504
**Found in:** seldon:docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/review.md#F-01
**Failure class:** none (no class holds seldon/core/event_ref.py; completion_gate.py, dispatch_worktree.py and returns.py returned only a candidate group) | seen before: first | cause: a cut reason is compared with its stripped copy; a missing consumer checkout is returned as a refusal and not raised; one kind of stored gate record is not looked up; the reversal asks HEAD about a file the cut-over removed from it (record: docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/findings.yaml F-01, F-03, F-04, F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R41 as amended by ADDENDUM 59 (Amendment 59.1 and section 5), AD-038-R7 (a block's stored reason), AD-040-R5 and section 8 (the cut-over and its reversal).
**Prior art:** the commit record (Gray and Reuter 1993), as ADDENDUM 59 section 2 cites it: what a record names is read before it is relied on. No departure.
**Spend:** est. 350k tokens. Basis: four small findings with their red tests written, against SEL-326's 350k for three.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/events.py, seldon/core/completion_gate.py, seldon/core/event_ref.py, seldon/core/returns.py, seldon/core/cross_project.py, tests/test_sel331_a_held_tasks_reason_and_evidence.py, docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/findings.yaml` (F-01, F-03, F-04, F-05), `red_tests_queued.py` beside it, and `reviewer.md` (L1-2, L2-1, L2-2, L2-3, L4-1, L4-2). The line numbers
are those of 2026-12-27; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: four places where the code does less than its ruling says

Move the tests named below from `docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/red_tests_queued.py` into `tests/test_sel331_a_held_tasks_reason_and_evidence.py`, run them red, then fix.

1. F-01 (`dispatch_worktree.unfiled_block_reason`): the text is cut at 400 characters and may end in a space, while
   `set_block_reason` stores it stripped, so `complete_returned` finds a difference on every pass and writes again. Return
   exactly the text that is stored.
2. F-03 (`returns._resolve_one`, `completion_refusal`, `complete_returned`): a consumer whose checkout is not there comes
   back as a refusal text, which replaces the block's true reason. ADDENDUM 59 section 5 says it changes nothing: say it on
   the pass's output, as a graph that is down is said, and write nothing. Tell it apart from a header that does not
   resolve, which stays a refusal. `seldon cc complete` and `seldon_task_complete` must still refuse, with a message and no
   traceback; read every caller of `completion_refusal`.
3. F-04 (`completion_gate._record_refusal`): look up a `gate_recorded` event as the other stored records are, and refuse a
   finish that names one the store lacks or one that did not pass. Read what a real payload holds
   (`dispatch_worktree.record_pass`), and test a real passing one too. A ledger's line stays as it is.
4. F-05 (`event_ref._back`, `cut_over_plan`): decide from what the store was before the cut-over, not from HEAD after it, and
   add a tracked one although an ignore rule matches it. An ignored store still comes back ignored (SEL-323's tests stay
   green unedited). Say both cases in the help of `--back` (`seldon/commands/events.py`).
5. Run the tests the changes touch.
6. Set the rows of F-01, F-03, F-04 and F-05 in `docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep `task:`, remove the moved tests from `red_tests_queued.py` (and the file when it is
   empty; SEL-332 holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel331_a_held_tasks_reason_and_evidence.py -q -p no:cacheprovider` passes.

**This task may not:** ask for the return on a merge with a full gate (F-06, declined), widen what R41 admits, run a cut-over on a real project, or edit a file in another repository.
