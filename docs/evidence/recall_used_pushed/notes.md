# SEL-249 evidence: `Recall used:` may name a pushed lesson (`used_pushed`)

Date: 2026-12-13. Task: `cc_tasks/2026-12-13_SEL-249_recall_used_may_name_a_lesson_the_context_manager_pushed.md`.

## The field

`recall_used.used_pushed`: the lesson ids the `Recall used:` line names among those the context manager pushed to the
task (`seldon.core.recall.pushed_ids`: `dispatch_launched.context.source_ids` ∪ `recall_pushed.lessons[].lesson_id`,
for that `task_id`). It is present only when the task had at least one pushed id; a task with no pushes gets exactly
the record it got before (no `used_pushed` key). When the line is missing or refused at merge it is `null`, like
`used`. An id both listed and pushed is in both fields. `used` is unchanged: listed recall hits only.

## Call sites changed

| Where | Change |
|---|---|
| `seldon/core/recall.py` `pushed_ids` (new) | the one reader of the two push records |
| `seldon/core/recall.py` `parse_used` | signature `(value, allowed, pushed=frozenset()) -> dict` (`{used}` or `{used, used_pushed}`); was `-> list`. The refusal names the pushed ids beside the listed ones when there are any; with none it is word for word the old refusal |
| `seldon/core/recall.py` `used_for_completion` | passes `pushed_ids`; adds `used_pushed` when pushed |
| `seldon/core/recall.py` `used_at_merge` | passes `pushed_ids`; adds `used_pushed` when pushed |
| `seldon/core/recall_audit.py` `_used_from_result` | new `pushed` argument, passed by `audit_repository` from `RC.pushed_ids(events, tid)` |
| `seldon/commands/cc.py` (complete's echo) | prints `recall used (pushed): ...` when the field is present |
| `tests/test_recall001_measure.py` | the two `parse_used` equality asserts read the dict return |

The task allowed either keeping `parse_used`'s return or changing it and every caller. It needs to return two lists
from one refusal decision, so the return changed; every caller was updated. A grep of the sibling repositories found
no other caller: factory's `scripts/context_manager.py` names `recall.parse_used` only in the `RECORD_USED`
description string.

## Readers of `recall_used.used`, checked

Did any reader of `recall_used.used` need to count pushes? No. `recall.chart` (RECALL-001 series) and
`recall_audit` (per-hit `used`, the session's `result` class) read `used` as "a listed hit was used". That is the
meaning this task keeps, so they are not changed. A session whose line names only a pushed lesson is classed `none`
by the audit's hit table, because it used no listed hit. Factory reads `used_pushed` in its own task.

## Runs

- New test before the change (HEAD f5c59de4): `tests/test_recall_used_names_a_pushed_lesson.py`: 6 failed, 1 passed.
  The passing one is `test_a_task_with_no_pushes_behaves_exactly_as_before`, which guards against regressions.
  The failures were `AttributeError: module 'seldon.core.recall' has no attribute 'pushed_ids'` and the related errors.
- After: `python -m pytest tests/test_recall_used_names_a_pushed_lesson.py -q`: 7 passed.
- After (via `python -m dotenv -f .env run --`): `tests/test_recall_used_names_a_pushed_lesson.py
  tests/test_recall001_measure.py tests/test_the_context_managers_thin_callers_in_seldon.py`: 35 passed.
- After: `tests/test_sel060_recall_audit.py tests/test_recall001_registration.py tests/test_recall001_operator_catch.py`:
  29 passed.
