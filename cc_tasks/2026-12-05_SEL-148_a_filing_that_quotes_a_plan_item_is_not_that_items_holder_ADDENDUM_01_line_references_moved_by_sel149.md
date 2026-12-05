# ADDENDUM 01 to 2026-12-05_SEL-148_a_filing_that_quotes_a_plan_item_is_not_that_items_holder: line references moved by SEL-149

**Author:** OODA knowledge source on cb65b632 (AD-038-R16)
**Date:** 2026-12-05.

SEL-149 (task cb65b632, merged at `535afb34`) added the index-lock wait and the `require_commit` path to
`seldon/core/filing.py` (114 lines changed) and to `seldon/commands/cc.py` (60 lines changed). Every line this task cites in those
two files has moved. The code itself is unchanged: the holder query, the filing kind tag and the registration-side
skip read exactly as the task quotes them. Only the line numbers are out of date.

| Task cites | Now (at `515b63b7`) | What it is |
|---|---|---|
| `seldon/core/filing.py:187` | `seldon/core/filing.py:210` | `out["task_kind"] = D.KIND_FILING` |
| `seldon/core/filing.py:288` | `seldon/core/filing.py:311` | `def plan_item_refusal(...)` |
| `seldon/core/filing.py:312` | `seldon/core/filing.py:335` | the holder query `MATCH (t:Artifact:ResearchTask) ... AND NOT coalesce(t.state, '') IN $free` |
| `seldon/commands/cc.py:1594-1597` | `seldon/commands/cc.py:1638-1645` | the SEL-133 comment and `if not is_filing:` before `plan_item_refusal` |

Read the code by these names, not by number. The Failure class header's `record: seldon/core/filing.py:312` is to
be read as `:335`.

Nothing else in this task changes. SEL-149's changes to `file_task`, `file_addendum` and `register_task_file`
(`require_commit`, `git_index_waiting`) are outside `plan_item_refusal`, and Part A's fix (exclude
`coalesce(t.task_kind, 'task') = D.KIND_FILING` from the holder query) and its tests stand as written.
