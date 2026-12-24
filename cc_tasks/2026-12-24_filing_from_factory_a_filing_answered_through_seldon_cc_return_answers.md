# Filing from factory: a filing answered through `seldon cc return --answers` stays open after its task merges

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-24
**Reporter:** factory OODA-572, from arnold task 7420c207's merge at 2026-12-24T19:26:28Z.
**Failure class:** none (no class holds close_at_merge) | seen before: first | cause: `_file_return_at_merge` returns before it reads `answers_external` when the task file has no Answers header (record: seldon/commands/dispatch_worktree.py:3558) | change: removes the cause | sfv: unclassed

## What was seen

- arnold task 7420c207 was filed on 2026-12-02 with no Answers header. Its session filed the return with `seldon cc return --answers`, on its branch, for arnold filings bf000d1e and 95f7af2a.
- seldon deferred the closing, as designed: it recorded both filings in the task's `answers_external` and said they would close at the merge.
- The task merged and completed. Both filings were still `proposed` at 20:01Z, and the `dispatch_finished` record holds no return field: no closing, and no `close_error`.

## The cause, read in the code

`_file_return_at_merge` in `seldon/commands/dispatch_worktree.py` begins by returning `None` when the task file's Answers header is absent. `close_at_merge` in `seldon/core/returns.py`, which does read `answers_external` for exactly this case, is therefore never called.

## Cost

The filings show as unanswered, so the age watch goes on raising them. Nothing on the record says why. The two were closed today by running `seldon cc return` again on arnold's main; before that they would have stayed open for good.

## What would fix it

Before returning `None` for an absent header, read the task's `answers_external`, and close those filings when there are any. The test: a task file with no Answers header, a return filed with `--answers` on a branch, then the merge; the filings end `completed`. A task with neither still does nothing.

Worth one look at the same time: whether any other completed task has `answers_external` naming a filing that is still open. Two were found, in arnold; no other repository was searched.

Not a repeat of c5d8f1b8 (superseding drops the return) or 3b939985 (a return that waits on a merged task).
