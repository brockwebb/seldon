# RESULT: SEL-354, the note given when a task is closed is kept

**A closing note is now stored on the task as `closing_note`, in the event store and the graph; read it with `seldon task show <id>`.**

It holds from the first seldon release built from a commit that contains this merge. The release in use while this ran, `3a026776`, does not have it.

**Date:** 2026-12-28. **Outcome:** done, Part A.

**Failure class:** none (no class holds close_note)

Recall used: none

## What changed

- **Closing a task:** `seldon task close --note` and the MCP `seldon_task_close` store the note in the same write as the close. A refused close leaves no note.
- **No note:** the events written are the same as before.
- **A task already completed:** the note is stored on it. If it held a different note, the answer shows the one replaced, and the event log keeps both.
- **Reading it:** `seldon task show` prints it as `closed:`. So does the MCP task list when asked for full detail.
- **Also fixed, as the same small change:** the MCP `seldon_task_update` stores its note when it moves a task to `completed`. For any other state its answer now says `note (not stored)`.

**Why not `terminal_reason`:** it is declared as why a task was withdrawn or superseded, and seldon refuses it for any other state. On a completed task it would say something false.

## Two other places still drop a reason in silence

Neither is the same small change, so I left both.

1. `seldon task update --kind` or `--dispatch` without `--state` accepts `--reason` and `--claimed-by`, succeeds, and stores neither.
2. `seldon task precede` and `chain`, and their MCP tools, drop `--reason` when the edge already exists. They say "already recorded" but not that the reason was lost.

Every option is listed in `docs/evidence/closing_note_kept/options.md`.

## Filed

- Issue `1fc745fe`: the two silent drops above.

## Checked

- **Before the change,** 8 of the 12 new tests failed. The 4 that passed cover a close with no note and a refused close, which must not change.
- **After it,** the new tests and five related test files: 206 passed. Eight more test files on the domain model, documents and other ways of completing a task: 108 passed.
- The whole suite was not run, as the task asks. No notes were written back onto tasks already closed.

## Files outside Touches

- `seldon/domain/research.yaml`: declares `closing_note`, beside the other task properties.
