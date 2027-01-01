# SEL-396: a dirty pass, an unreadable record or a red that cannot be placed settles nothing, and two messages say why

**Status:** proposed
**Author:** REVIEW-032 (a dispatched session that did not write the reviewed code), 2027-01-01, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2
**Found in:** seldon:docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/review.md#F-01
**Failure class:** none (no failure is recorded; a red test shows each fault) | seen before: first | cause: each new reading passes over a record it cannot rely on (a pass on a dirty tree, a pending record that is no YAML, a closure with no commit on main) as if it said nothing was wrong (record: docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/findings.yaml F-01 to F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R31 as Amendment 72.1 left it, AD-034-R34 and AD-034-R42 as Amendment 71.1 left it; AD-033-R18. F-01 narrows one sentence of Amendment 72.1: see step 1.
**Prior art:** this repository's own: AD-034-R34 (a run on a dirty tree is not evidence) and AD-033-R18 (a file that is listed and cannot be read refuses the write). Both followed; no departure.
**Spend:** est. 300k tokens. Basis: judgment: five small changes with their red tests written; the ruling's amendment and the files' existing tests are most of it.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/gate_plan.py, seldon/core/decisions.py, seldon/core/completion_gate.py, seldon/commands/gate.py, tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py, docs/design/AD-034_ADDENDUM_72_a_branchs_own_red_stays_a_candidate_until_that_branch_has_passed_it.md, docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/
**Parts:** A 1.0.

Read first: `findings.yaml`, `red_tests_queued.py` and `reviewer.md` in `docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/`. Find each function by its name: line numbers are those of `ec7196ee`.
Follow the fixing-a-fault skill.

## Part A: five readings, each test-first

Move the tests `test_f01_` to `test_f05_` of `red_tests_queued.py` into `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py` and run them red: six cases fail.

1. F-01 (`gate_plan.own_reds`): a passing gate recorded `dirty: true` answers the branch's own red. The session can discard what made it pass, and its
   next clean gate then passes without the file. A run on a dirty tree, or a red one's rows from a dirty tree, answers nothing; a dirty red still
   opens one. Say so in Amendment 72.1, by the form the governed documents ask.
2. F-02 (`decisions._amended_elsewhere`): a pending record of another checkout that is not a mapping is skipped, so a record it amends can be closed.
   AD-033-R18 says such a file refuses the write. Use one loader with `_events_under`.
3. F-03 (`gate_plan.reds_answered`): a standing closure whose commit is missing, or is not on main, is passed over by `_main_reds`, and the block's one
   re-gate is spent while main is recorded red. Before SEL-390 any standing closure held it. While `main_red` names such a run, the block waits.
4. F-04 (`completion_gate.merged_finish`): a merge that is short because the session's scoped gate was red (SEL-392) is refused with the words that the
   Stop gate had deferred the gate. Let the refusal name the cause that applied. The merge round reads `ruled_short` too: its verdicts do not change.
5. F-05 (`commands/gate._print_plan`): `seldon gate plan` prints why a file is run for a changed test and for the last failure, and not for
   `always.own_red`. Print it.
6. Run the tests the changes touch, with `tests/test_a_gate_runs_the_file_its_own_branch_was_last_red_on.py`,
   `tests/test_a_block_on_mains_red_is_regated_when_the_red_files_pass.py`, `tests/test_sel373_an_amendment_and_a_closing_between_checkouts.py` and
   `tests/test_a_stop_round_that_changed_nothing_is_told_whatever_its_checks_print.py`.
7. Set the rows of F-01 to F-05 in `findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with `evidence:`), keep
   `task:`, and take the moved tests out of `red_tests_queued.py` (remove the file when none is left). Then re-run `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py -q -p no:cacheprovider` passes.

**This task may not:** let a branch merge on less than it does today, or edit a file in another repository.
