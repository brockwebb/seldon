# SEL-354: the note given when a task is closed is kept, not only printed

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-27. **Authored by:** factory OODA-634 (the coordinator's check-in; F-044), read in seldon's code on main at `fbabb177`.
**Governing:** AD-028 (the CLI and the MCP tool emit the same events for a close); the tdd and fixing-a-fault skills.
**Prior art:** internal: `task withdraw` and `task supersede` already store their reason as `terminal_reason` through `transition_task`. This gives a close the same treatment, so no outside search was made.
**Failure class:** none (no class holds close_note) | seen before: first | cause: `task_close` and `seldon_task_close` take a note, print it, and never pass it to `walk_to_completed` (record: seldon/commands/task.py `task_close`; seldon/mcp_server.py `seldon_task_close`) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the task record).
**Model:** primary
**Spend:** est. 0.25M tokens. A reading, not a stop. Basis: judgment: one property carried through one shared function and two callers, with its tests.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/task.py, seldon/mcp_server.py, seldon/core/artifacts.py, tests/test_a_closing_note_is_kept.py, docs/evidence/closing_note_kept/
**Premises:**
- premise: the close still only prints its note | check: grep -qF 'click.echo(f"  note: {note}")' seldon/commands/task.py

Glob and read every sibling ADDENDUM of this file's own stem first. A file outside Touches that the work needs is named in the RESULT.

## Why, in plain words

`seldon task close <id> --note "..."` is described as "Note explaining why the task is closed". The note is printed to the terminal and then lost. Nothing says so.

On 2026-12-27 factory's OODA-627 closed four seldon filings and two squiddy filings (`3b939985`, `cca0dbbd`, `cf8ad351`, `39b75131`; squiddy `2f8d6ab1`, `ced73abf`), and gave each a note naming the tasks that had answered it. Neither store holds any of that text. The next check-in saw six filings finished with no reason and had to look for the reasons elsewhere.

## Part A: the note goes into the record

1. **Red first,** through both surfaces: close a task with a note, then read the note back from the event store and from the graph after a rebuild. Both fail today.
2. **Store it** in the same ledger append as the close, so a refused close leaves no note. Choose between `terminal_reason` and a property of its own. Read who uses `terminal_reason` first: a reader that takes its presence to mean withdrawn or superseded would misread a completed task. Give the reason for the choice.
3. **A close with no note** writes exactly the events it writes today.
4. **A task that is already completed** returns early today, and a note given then is dropped too. Store it, or say plainly that it was not stored. Never drop it in silence.
5. **Show it:** `seldon task show` prints the note.
6. **Look for the same fault once:** list every option of `seldon task` and every MCP task tool that takes a reason, note or description, and say for each whether it reaches the store. Fix one only if it is the same small change; name the rest in the RESULT. Write the list to `docs/evidence/closing_note_kept/options.md`.

Acceptance:
- `check: python -m pytest tests/test_a_closing_note_is_kept.py tests/test_task_lifecycle.py -q -p no:cacheprovider` passes.
- `check: test -s docs/evidence/closing_note_kept/options.md` passes.

## What not to do

- Do not write notes back onto tasks already closed. OODA-627's reasons are in its RESULT in factory.
- Do not make the note required.
- Edit no other repository and do not run the whole suite.

## The RESULT

- First lines: where a closing note is now kept and how to read it, in one sentence.
- Say from which release it holds.
- `Recall used:` as the dispatcher requires.
