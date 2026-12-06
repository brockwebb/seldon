# RESULT: SEL-148, a filing that quotes a plan item is not that item's holder

**Done.** `plan_item_refusal`'s holder query (`seldon/core/filing.py`, the `MATCH (t:Artifact:ResearchTask) ...`
in `plan_item_refusal`) now also requires `coalesce(t.task_kind, 'task') <> $filing`, with `$filing` bound to
`D.KIND_FILING`. An open filing whose header block quotes `**Plan:** <path>#<item>` no longer holds that item. The
task filed to answer it registers. An ordinary open task that carries the same line still refuses a second one by
name. This closes REVIEW-014 F-02.

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-05_SEL-148_a_filing_that_quotes_a_plan_item_is_not_that_items_holder.md`,
with ADDENDUM 01, which moved the line references after SEL-149. I read the code by name, as the addendum says. The
holder query now sits at `filing.py:335` and the filing tag at `:210`, as the addendum's table gives them.
**Recall used:** none. SEL-133's RESULT and AD-036-R17 are the rules the task file already quotes. The hits did not
change the approach.
**Spend:** 80,946 tokens at `part_complete` Part A (est. 150k), wall 2,523 s.

## Part A

1. **Red first** (`bfa26457`): `tests/test_sel148_filing_is_no_plan_holder.py` uses `_register`, `_text`, `PLAN` and
   `neo4j` from `tests/test_plan_item_filed_once.py`, and the `repo` fixture that file uses. The filing it registers
   is `**Kind:** filing`, open (`proposed`), and its header block carries `**Plan:** factory:<PLAN>#W3`. The
   factory-qualified line is the case F-02 describes, a filing from another repository.
   - `test_an_open_filing_quoting_a_plan_item_does_not_hold_it`: a task with the same `**Plan:**` line registers.
   - `test_an_open_task_quoting_the_same_line_still_holds_it`: with the filing present, `SEL-500` registers, and
     `SEL-501` with the same line is refused `plan_item_taken`, naming `SEL-500` and its id.

   On the base, both tests failed (2 failed). Each failed with the defect's own message:
   `plan_item_taken: plan item factory:cc_tasks/plans/2026-12-02_the_book.md#W3 is already filed as unnumbered
   ce57583e (proposed, cc_tasks/2026-12-05_factory_filing_w3.md)`. The filing was the holder.
2. **Fix** (`255162c1`): one added condition and one added parameter in the holder query. The docstring now says
   that a filing is not a holder, and why (AD-036-R17). Nothing else in `plan_item_refusal` changed.
   `work_refusal` (SEL-138) and every other refusal are untouched.
3. **Record** (`84bebec6`): the F-02 row of REVIEW-014's `review.md` now reads `fixed by SEL-148` and names both
   tests. `findings.yaml` is left as the reviewer wrote it, following SEL-135's and SEL-145's precedent. F-02's
   Issue (`22c13ee6-72d0-465b-9ced-13c2c27ddd13`) now has `disposition: fixed` and `VERIFIED_BY` links to both test
   node ids, recorded with `seldon issue update`. Its existing `REMEDIATED_BY` link to SEL-148 stays.

### Not done (per the task)

This task did not change `work_refusal` or any other refusal, did not re-read registered tasks, and did not edit
another repository. No decision changed: AD-036-R17 already says a filing's headers are not read, and the holder
side now follows it.

## Checks

- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel148_filing_is_no_plan_holder.py tests/test_plan_item_filed_once.py -q -p no:cacheprovider`:
  **19 passed in 17.38 s** after the fix.
- Full suite (`python -m dotenv -f .env run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -p no:cacheprovider -n auto`,
  at `255162c1`, the fix commit; the later commit changes only the review row): **5476 passed, 8 skipped, 1 failed in
  2306.31 s (38:26), EXIT 1**. The one red is
  `tests/test_worktree_shared_state.py::test_the_ledger_lock_holds_under_two_processes_in_two_worktrees`, which
  asserts `all(g > 0 for g in granted)` and got `[0, 30]`: under load, one of the two processes took all 30 grants.
  That is a fairness assertion, and it does not read `filing.py`. Run alone 5 times on this branch, it passed 5 of
  5. SEL-066's RESULT (`:72`) already records this test as red under load and green alone.
