# SEL-148: a filing that quotes a plan item is not that item's holder

**Status:** proposed
**Author:** REVIEW-014 (a dispatched session that did not write the reviewed code), 2026-12-05, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-05_REVIEW-014_review_1183_changed_lines_of_seldon_code_merged_since_3a927a6b
**Found in:** seldon:docs/reviews/2026-12-05_REVIEW-014_review_1183_changed_lines_of_seldon_code_merged_since_3a927a6b/review.md#F-02
**Failure class:** none (the lookup of seldon/core/filing.py returned paths:seldon:seldon.yaml, which this defect is not in; tests/test_plan_item_filed_once.py: no class) | seen before: first | cause: SEL-133's holder query reads every registered task, filings included (record: seldon/core/filing.py:312) | change: removes the cause | sfv: unclassed
**Governing:** AD-029 ADDENDUM plan items (R1, SEL-133: one plan item is one task) and AD-036-R17 (a filing's headers are not read).
**Prior art:** unique-key constraints (one key, one row) as SEL-133 already cites; the key's scope is the rows that are tasks, the way AD-038-R13's `number_taken` reads task numbers.
**Spend:** est. 150k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/filing.py, tests/test_sel148_filing_is_no_plan_holder.py, docs/reviews/2026-12-05_REVIEW-014_review_1183_changed_lines_of_seldon_code_merged_since_3a927a6b/
**Parts:** A 1.

REVIEW-014 F-02 (major, CONFIRMED on reading). `plan_item_refusal` (`seldon/core/filing.py:288`) reads its holders
with `MATCH (t:Artifact:ResearchTask) WHERE t.source_file IS NOT NULL AND t.source_file <> $own AND NOT
coalesce(t.state,'') IN $free` (`:312`). Nothing excludes a filing (`task_kind: filing`, `filing.py:187`). The
registration side skips the check for a filing (`seldon/commands/cc.py:1594-1597`: "A filing names no plan item of
its own (its headers are not read, AD-036-R17)"), but the holder side does not. So a filing from another repository
whose header block quotes `**Plan:** <path>#<item>` holds that item: the real task filed to answer it is refused
`plan_item_taken`, and the filing closes only when that task is answered.

## Part A: a filing holds no plan item

1. Write the red test first in `tests/test_sel148_filing_is_no_plan_holder.py`, using the fixtures of
   `tests/test_plan_item_filed_once.py`, and run it red on this code: a registered filing (`task_kind: filing`, open)
   whose header block carries `**Plan:** <the plan>#W3`, then a task registered with the same `**Plan:**` line,
   registers (no `plan_item_taken`). Also assert that an ordinary open task carrying the same line still refuses it.
2. Fix: the holder query excludes `coalesce(t.task_kind, 'task') = 'filing'` (use the constant `D.KIND_FILING`, passed
   as a parameter). Change nothing else in `plan_item_refusal`.
3. Run the new test and `tests/test_plan_item_filed_once.py` green, then the full suite.

**This task may not:** change SEL-138's `work_refusal` or any other refusal, re-read registered tasks, or edit a file
in another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel148_filing_is_no_plan_holder.py tests/test_plan_item_filed_once.py -q -p no:cacheprovider` passes.
