# SEL-250: the push fold keeps a `record: rehit` line

Task: `cc_tasks/2026-12-13_SEL-250_the_push_fold_keeps_a_rehit_line.md` (plan item W20 of factory's
`cc_tasks/plans/2026-12-13_the_context_manager_is_built_in_dn_029s_order.md`).

## The payload's new keys

`fold_pushes` in `seldon/core/recall.py` (the `recall_pushed` record) now carries, beside `pushed` and `lessons`:

- `rehits`: int, the number of `record: rehit` lines in the session's push file (0 when there is none or no file).
- `rehit`: list, one object per rehit line in file order, holding that line's `PUSH_FIELDS`
  (`lesson_id`, `at`, `hook_event`, `key`, `session_id`, `tool_name`, `tool_use_id`), the same fields a push keeps.

No other record kind changed: `push` lines still go to `lessons`/`pushed`, `read_failure` lines to `failures[what]`,
and any other record to `failures.unknown_record`. A rehit line is no longer an `unknown_record`. `parse_used`'s
pushed set still reads `lessons` only (a re-hit's lesson was pushed first, so it is already in that set).

## Runs (2026-12-13, this worktree)

Red first, before the change (`/opt/anaconda3/bin/python -m pytest tests/test_the_push_fold_keeps_a_rehit_line.py -q`):
`3 failed in 2.02s`, each `KeyError: 'rehits'`.

After the change:

- `/opt/anaconda3/bin/python -m pytest tests/test_the_push_fold_keeps_a_rehit_line.py -q`: `3 passed in 1.51s`.
- `python -m dotenv -f .env run -- /opt/anaconda3/bin/python -m pytest tests/test_the_context_managers_thin_callers_in_seldon.py -q`:
  `22 passed in 21.39s` (the SEL-246 fold tests unchanged and green).
