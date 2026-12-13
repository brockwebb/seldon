# RESULT: SEL-249, `Recall used:` may name a lesson the context manager pushed, kept in `used_pushed`

**The field:** `recall_used.used_pushed` is the list of pushed lesson ids the `Recall used:` line names. "Pushed"
means `dispatch_launched.context.source_ids` ∪ `recall_pushed.lessons[].lesson_id` for the task, read by the new
`seldon.core.recall.pushed_ids(events, task_id)`. The field is present only when the task had a pushed id, so a task
with no pushes gets exactly the record it got before. It is `null` when the line is missing or refused at merge. An
id that is both listed and pushed is in both fields. `used` is unchanged: listed recall hits only.

**Call sites changed:**
- `recall.parse_used`: now `(value, allowed, pushed=frozenset()) -> {used[, used_pushed]}`. It returned a list
  before, and every caller was changed.
- `recall.used_for_completion` and `recall.used_at_merge`: pass `pushed_ids`.
- `recall_audit._used_from_result`: takes a new `pushed` argument, which `audit_repository` passes.
- `commands/cc.py`: complete's echo prints the field.
- `tests/test_recall001_measure.py`: its two equality asserts read the dict return.

**For factory:** read `recall_used.used_pushed` (absent means no push was recorded for the task) for "use after
push" in `scripts/context_manager.py` `RECORD_USED`. `recall_used.used` still names listed hits only. The
`RECORD_USED` description string now overstates the limit: since this change, seldon records pushed ids, in
`used_pushed`.

## What was done

Part A, in the task's order:
- Wrote `tests/test_recall_used_names_a_pushed_lesson.py` first. Before the change it gave 6 failed and 1 passed;
  the one that passed is the no-pushes regression guard.
- Added `pushed_ids` and threaded it through every call site.
- The refusal now names the pushed ids beside the listed ones when there are any. With none, it is word for word
  the old refusal.

Runs are in `docs/evidence/recall_used_pushed/notes.md`:
- new test: 7 passed;
- new test + `test_recall001_measure.py` + `test_the_context_managers_thin_callers_in_seldon.py`: 35 passed;
- `test_sel060_recall_audit.py`, `test_recall001_registration.py` and `test_recall001_operator_catch.py`: 29 passed.

Checked whether any reader of `recall_used.used` should count pushes. None should. `recall.chart` and the audit's
per-hit `used` both mean "a listed hit was used", so `used` was left as it was, as the task decided. The audit
classes a session that named only a pushed lesson as `none`.

## Deviations

- **Touches.** The task's Touches line omits two files that changed: `seldon/commands/cc.py` (one echo line) and
  `tests/test_recall001_measure.py` (two asserts). Step 3 told the session to change `parse_used`'s signature "and
  every caller" if it changed the return, and these are callers.
- **Not changed:** `fold_pushes`, factory's page, and past records.

Spend: about 0.09M tokens at part-complete (estimate 0.4M).

Recall used: none (SEL-246's RESULT and the task's own pointers were enough; no listed hit changed the approach)
