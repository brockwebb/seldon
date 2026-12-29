# SEL-374: an amendment and a closing of one record do not pass each other between checkouts

**Status:** proposed
**Author:** REVIEW-028 (a dispatched session that did not write the reviewed code), 2026-12-29, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82
**Found in:** seldon:docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/review.md#F-02
**Failure class:** none (no class holds seldon/core/decisions.py) | seen before: first | cause: the look over every checkout skips amendments, and reads files it listed earlier without allowing for their removal (record: docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/findings.yaml F-02, F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-033-R17 (an id and a status change are refused at the write when another checkout holds one); AD-034-R80 (two tasks that share only the pending directory run together); AD-033-R3 and R8 (amendments).
**Prior art:** optimistic concurrency control: a write is checked against what others wrote since it was read; internal: SEL-359's `_ids_held` and `_refuse_taken`. No departure.
**Spend:** est. 250k tokens. Basis: judgment: two small findings with red tests written, and one amendment of a ruling.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/decisions.py, tests/test_sel373_an_amendment_and_a_closing_between_checkouts.py, docs/design/AD-033_ADDENDUM_06_an_amendment_and_a_closing_do_not_pass_each_other.md, docs/decisions/register/pending/, docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`. The line numbers are those of 2026-12-29; read
each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: the look over every checkout sees amendments, and survives a removed worktree

Move the tests of F-02 and F-05 from `docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/red_tests_queued.py` into `tests/test_sel373_an_amendment_and_a_closing_between_checkouts.py`, run them red, then fix.

1. F-02 (`decisions.amend`, `transition`, `create`): `amend` takes the ids lock and is refused when another checkout holds a closing of the
   record that this one does not. The same for the targets a new record names in `amends`. Two amendments of one record are both kept, as now.
2. The other order needs a decision: a branch closes a record that another has amended. The red test asks for a refusal, because the
   merge order may put the closing first. If a report at the merge (`Register._verify_pending`) serves better, take it, change that test and say why.
3. Say it in AD-033 ADDENDUM 06, as an amendment of AD-033-R17 with its register record, in the form of ADDENDUM 05.
4. F-05 (`next_id`, `_load_quiet` as `_refuse_taken` uses it): a file that is gone when it is read is skipped when its checkout is gone, and
   listed again when the checkout still stands (a pending record that was just numbered has a new name). An id is never offered because a
   file could not be read for another reason. Add a case for the numbered record.
5. Run the tests the changes touch, with `tests/test_two_tasks_that_each_add_a_decision_record_run_side_by_side.py` and
   `tests/test_loop001_register_seq.py`.
6. Set the rows of F-02 and F-05 in `docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with
   `evidence:`), keep `task:`, remove this task's tests from `red_tests_queued.py` (the file itself when none is left), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel373_an_amendment_and_a_closing_between_checkouts.py -q -p no:cacheprovider` passes.

**This task may not:** hold two tasks apart again on the pending directory, renumber or edit a record already written, or edit a file in another
repository.
