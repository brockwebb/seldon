# How many task files carry a `**Plan:**` header (SEL-133 Part B)

**Date:** 2026-12-04. **Produced by** (from this checkout; reads only):

```
PYTHONPATH=. /opt/anaconda3/bin/python docs/evidence/plan_items/count_plan_headers.py --project-dir /Users/brock/GitHub/seldon
```

What it reads: every registered repository (seldon.yaml `recall.audit.repositories_from`, factory's portfolio list),
and in each one its tracked `cc_tasks/*.md` (tasks, addenda and RESULTs) at the time of the run. Each header block is
parsed by `seldon.core.filing.plan_item_of`, the function registration uses. An item is keyed with its plan's home
repository spelled out, so `factory:<path>#W3` filed elsewhere and `<path>#W3` filed in factory are one item.

## Reading

- **12** task files carry a parsable header: critical-thinking-ai 8, factory 3, seldon 1. seldon's one is a filing
  (`2026-12-03_filing_from_factory_registration_recall_prints_a_failure_class_arm_above_its_hits.md`,
  `factory:...#W3`). Part A does not check a filing's headers.
- **1** item is named by two task files: the book's W7, by CTAI-065 and CTAI-066. W7 is a fan-out item ("two
  chapters a task"). CTAI-066 added its own amendment row, W13 (Filed as CTAI-066), but its header names W7, "the item
  the pair belongs to". Under SEL-133 Part A that second registration would be refused, because CTAI-065 (completed)
  holds W7. The form that registers names `#W13` (AD-029 ADDENDUM plan items, question 2, "Fan-out items").
- hazbrief-mcp's HB-230 RESULT has a `**Plan:** full. ...` line, but it sits below the header block. It is neither
  counted nor read as a holder.
- The SEL-090 and SEL-091 pair the filing names carries no header: both were filed on 2026-12-01, before the header
  existed (DN-017, 2026-12-02). FAC-168's own count did not find that pair as a duplicate either. Its after-action
  page says "SEL-090 and SEL-091 are not found by Part A as a duplicate".

## Output

| Repository | Tracked task-directory files | Task files with a `**Plan:**` header |
|---|---|---|
| aacps-ai-policy | 30 | 0 |
| ai-readiness-kg | 492 | 0 |
| arnold | 226 | 0 |
| critical-thinking-ai | 260 | 8 |
| factory | 1158 | 3 |
| hazbrief-mcp | 776 | 0 |
| icsp_notebook | 308 | 0 |
| seldon | 582 | 1 |
| squiddy | 609 | 0 |

Task files carrying a parsable `**Plan:**` header: **12**, naming **11** distinct items.

Items named by two or more task files: **1**.

- `critical-thinking-ai:cc_tasks/plans/2026-12-02_the_book.md#W7`:
  - `critical-thinking-ai:cc_tasks/2026-12-02_CTAI-065_chapters_1_and_9_get_their_points_listed_and_rated_by_ctai015s_rule.md`
  - `critical-thinking-ai:cc_tasks/2026-12-03_CTAI-066_chapters_14_and_3_get_their_points_listed_and_rated_by_ctai015s_rule.md`

Task files whose `**Plan:**` line does not parse: **0**.

Addenda or RESULTs with a `**Plan:**` line (never a filing): **0**.
