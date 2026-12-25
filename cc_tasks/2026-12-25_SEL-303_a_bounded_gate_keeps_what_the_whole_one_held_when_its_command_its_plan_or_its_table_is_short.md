# SEL-303: a bounded gate keeps what the whole one held when its command, its plan or its table falls short

**Status:** proposed
**Author:** REVIEW-019 (a dispatched session that did not write the reviewed code), 2026-12-25, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47
**Found in:** seldon:docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/review.md#F-02
**Failure class:** none (no class holds plan_failed; seldon/core/gate_plan.py and seldon/core/gate_budget.py returned only a candidate group) | seen before: first | cause: ADDENDUM 51 replaced the whole suite with a chosen part, and five places still assume the whole (record: docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/findings.yaml F-02 to F-06) | change: removes the cause | sfv: unclassed
**Governing:** AD-034 ADDENDUM 51 (Amendments 51.1, 51.2, 51.4, 51.5 and 51.8), AD-034 ADDENDUM 50 (Amendment 50.1: a refused row, `held_reach`), AD-034-R32, R37, R39 and R56.
**Prior art:** Elbaum, Rothermel and Penix 2014 (`elbaum2014cirts`), which ADDENDUM 51 follows: a part of the suite before the merge, the rest after it. No departure.
**Spend:** est. 600k tokens. Basis: five findings, four of them a few lines each with the red test already written, at SEL-290's estimate for three findings.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/gate_plan.py, seldon/core/gate_budget.py, seldon/core/gate_reach.py, seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, docs/design/AD-034_ADDENDUM_55_a_bounded_gate_keeps_what_the_whole_one_held.md, tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py, docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/findings.yaml` (F-02 to F-06), `red_tests_queued.py` beside it, which holds a red test for each, and
`reviewer.md`. The line numbers are those of 2026-12-25; read each live line again before changing it. Follow the
fixing-a-fault skill.

## Part A: five places that still assume the whole suite

Move the tests of `red_tests_queued.py` into `tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py`, run
them red, then fix. Change a test only where the decision below calls for another reading, and say so in the RESULT.

1. F-02: `gate_plan.derive_test_command` keeps every option of the gate command. Read pytest's own documentation for each
   option whose meaning depends on the whole suite (`--ignore`, `--ignore-glob`, `--deselect`, `--cov-fail-under`, `--lf`,
   `--ff`, `--sw` and their long forms at least). Do not derive a command from a gate that carries one: the gate command
   then runs as it is and `unbounded` names the option. The options named once in one place, both `--x=v` and `--x v`.
2. F-03: `gate_plan.unplanned` gets the task's text, `full` and `closure` from `dispatch_worktree._gate`. A header that
   asks for the whole suite gets it; under a red main the files that run failed always run and `main_red` is recorded.
   Use the code `plan` uses for both, not a second copy. Read what the Stop gate does with a
   plan that cannot be made (it defers it to the merge round) and leave that as it is.
3. F-04: a test file whose row was refused and whose `held_reach` names what changed is chosen as a file the table
   selected, ahead of refused files that nothing connects to the change. Amendment 50.1 says `held_reach` selects nothing
   and gives its reason for no limit on refused rows; both no longer hold under ADDENDUM 51, so amend it in an ADDENDUM
   (the next free number when you write it; 55 on 2026-12-25), and correct `table_from_checkpoint`'s docstring. Take the
   order inside the budget from ADDENDUM 51 and depart from it only with the reason written.
4. F-05: a declared `budget` mapping is laid over the default one before it is validated; an unknown key is still refused.
5. F-06: `full_gate_age` and the status line carry `unbounded`'s reason. Correct the comments that still say a cause makes
   the gate full or that an unheld file always runs (the places are in `reviewer.md`, L6-2).
6. Run the tests the changes touch.
7. Set the rows of F-02 to F-06 in `docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/findings.yaml` to `disposition: fixed` with their new `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep their `task:`, remove `red_tests_queued.py`, and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py -q -p no:cacheprovider` passes.

**This task may not:** make a merge gate run the whole suite where no header asked for it and the gate can be planned, let
a merge through on a gate that ran nothing, change the budget's values, or edit a file in another repository.
