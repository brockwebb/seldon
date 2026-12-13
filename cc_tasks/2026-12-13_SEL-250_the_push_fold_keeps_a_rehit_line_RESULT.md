# RESULT: SEL-250, the push fold keeps a `record: rehit` line

New `recall_pushed` payload keys: `rehits` (int, count of `record: rehit` lines) and `rehit` (list of those lines'
`PUSH_FIELDS`: `lesson_id`, `at`, `hook_event`, `key`, `session_id`, `tool_name`, `tool_use_id`, in file order).

For factory (W19): write each re-hit as one push-file line with `"record": "rehit"` and the same fields as a push line;
seldon folds it into `recall_pushed.rehits` and `recall_pushed.rehit`, no longer into `failures.unknown_record`.

## Part A: done

- `seldon/core/recall.py` `fold_pushes`: a `record == "rehit"` branch keeps the push fields; the payload carries
  `rehits` and `rehit` beside `pushed` and `lessons`. `push`, `read_failure` and unknown records fold as before;
  `parse_used` is unchanged (its pushed set reads `lessons`, where a re-hit's lesson already is).
- `tests/test_the_push_fold_keeps_a_rehit_line.py` (3 tests), written first: red `3 failed` (`KeyError: 'rehits'`),
  then green `3 passed`. One push + two rehits + one unknown record folds to `pushed: 1`, `rehits: 2`, the two rehit
  rows, and one `unknown_record`; a file with no rehit line folds as before with `rehits: 0`, `rehit: []`.
- `tests/test_the_context_managers_thin_callers_in_seldon.py`: `22 passed`.
- Evidence: `docs/evidence/push_fold_rehit/notes.md`.

Acceptance:
- `test -f docs/evidence/push_fold_rehit/notes.md`: passes.
- `/opt/anaconda3/bin/python -m pytest tests/test_the_push_fold_keeps_a_rehit_line.py -q`: `3 passed`.

Not done, per the task: factory's reader is unedited (W19 is factory's), `parse_used` untouched (W18).

Recall used: seldon:2026-12-13_SEL-246_the_context_managers_thin_callers_in_seldon_RESULT
