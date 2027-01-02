# SEL-401: a gate on a tree with uncommitted files is no proof that main is green

**Status:** proposed
**Author:** REVIEW-033 (a dispatched session that did not write the reviewed code), 2027-01-02, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee
**Found in:** seldon:docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/review.md#F-03
**Failure class:** none (no failure is recorded; a red test shows the fault) | seen before: first | cause: each reader of a passing gate states for itself what counts as proof, and two of them do not ask whether the tree had uncommitted files (record: docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/findings.yaml F-03) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R34 (a run on a dirty tree is not evidence), AD-034-R38, AD-034-R39 and AD-034-R42. R38, R39 and R42 do not say it of their own readings: see step 3.
**Prior art:** this repository's own: AD-034-R34 and Amendment 72.2 of AD-034-R31, which took such a gate out of `own_reds`. Followed; no departure.
**Spend:** est. 200k tokens. Basis: judgment: one shared reading and its callers, with the red tests written; the ruling's amendment is most of it.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/gate_plan.py, tests/test_a_dirty_whole_pass_says_nothing_of_main.py, docs/design/AD-034_ADDENDUM_72_a_branchs_own_red_stays_a_candidate_until_that_branch_has_passed_it.md, docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/
**Parts:** A 1.0.

Read first: `findings.yaml`, `red_tests_queued.py` and `reviewer.md` (L2-3, L7-2) in `docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/`. Find each function by its name: line numbers are those of `324aa6a4`.
Follow the fixing-a-fault skill.

## Part A: one reading of a clean pass

Move the three `test_f03_` tests of `red_tests_queued.py` into `tests/test_a_dirty_whole_pass_says_nothing_of_main.py` and run them red.

1. F-03 (`gate_plan._green_reading`, `gate_plan.last_full_pass`): both ask a gate's tier, outcome and commit, and not `dirty`. A session that has not
   committed has main's commit as its HEAD, so its whole pass over an uncommitted repair makes main read green. That answers main's red, spends a
   blocked branch's one re-gate (R42), and moves the anchor of the scheduled run (R38). hazbrief-mcp recorded three such passes, the last on 2026-12-02; what
   they answered was not worked out.
2. Write the condition once and let every reader that takes a pass as proof use it, `own_reds` among them. Look for the others: `full_gate_age`, the reading by
   tree hash near the end of `gate_plan.py`, `completion_gate._record_refusal`. A dirty gate that was red still opens a red.
3. Say it in the governing note, by the form the governed documents ask; Amendment 72.2 is the pattern.
4. Count, in the event stores of the repositories beside this one, what the change alters in past readings, and put the count in the RESULT.
   `docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/count_dirty_and_unplaced.py` is a start.
5. Run the tests the change touches, with `tests/test_a_block_on_mains_red_is_regated_when_the_red_files_pass.py`, `tests/test_sel055_scheduled_gate.py`
   and `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py`.
6. Set the rows of F-03 in `findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with `evidence:`), keep
   `task:`, and take the moved tests out of `red_tests_queued.py` (remove the file when none is left). Then re-run `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_dirty_whole_pass_says_nothing_of_main.py -q -p no:cacheprovider` passes.

**This task may not:** let a branch merge on less than it does today, or edit a file in another repository.
