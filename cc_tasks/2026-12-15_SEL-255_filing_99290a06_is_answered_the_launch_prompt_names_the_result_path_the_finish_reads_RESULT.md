# RESULT: SEL-255, the launch prompt names the RESULT path the finish reads

**The prompt's new text** comes right after the verbatim dispatch line and before the worktree clause:
"Write this task's RESULT at cc_tasks/<full stem>_RESULT.md and commit it: the finish reads that path and no other,
whatever name the task file gives it."

**Where the path comes from:** `seldon.commands.dispatch.finish_result_rel(stem)`, which is
`RESULT_REL_TEMPLATE = "cc_tasks/{stem}_RESULT.md"`. `result_clause(rel)` fills the prompt from it.
`dispatch_worktree.py` reads it at every finish site: both `result_present` readings (the ordinary finish and
`lost_landing`), the five `finish["result_path"]` records and the two Touches-audit exemptions. The prompt and the
finish cannot drift.

Answers filing `99290a06` (`cc_tasks/2026-12-13_filing_from_factory_the_launch_prompt_does_not_name_the_result_path.md`)
and, with it, ask (a) of factory's `cc_tasks/2026-11-02_FAC-03_filing_result_filename_convention_mismatch.md`.
Return filed by `seldon cc return`: factory FAC-461 (task a3c349f6); the filing closes when this task merges.
Part A was declared with `seldon dispatch part-complete --part A`.

**Failure class:** kind:session_failed:no_result | seen before: 48 | cause: confirmed: `worktree_prompt` sent the Recall block, `DISPATCH_LINE` (only `{rel}` and `{stem}`) and `WORKTREE_CLAUSE` ("commit everything on this branch, including the RESULT", with no path). The one path the finish's `result_present` reads, `cc_tasks/<stem>_RESULT.md`, was hand-spelled at eight places in `dispatch_worktree.py` and never given to the session, so a session whose task file named no path wrote its RESULT elsewhere, as ICSP-013 did (record: seldon/commands/dispatch.py:81) | change: removes the cause

Recall used: seldon:LESSON-003, seldon:LESSON-004, seldon:2026-12-14_SEL-254_filing_531b869c_is_answered_a_key_under_a_name_seldon_does_not_list_is_not_inherited_by_a_dispatched_session_RESULT

- LESSON-003 is the convention the new clause states. This RESULT is named with the task file's full stem.
- LESSON-004: one git call per command; the call-site rewrite and the red re-run were /tmp scripts.
- SEL-254's RESULT: the form of this RESULT and its `## For factory` section.

## What changed

- **`seldon/commands/dispatch.py`**
  - New: `RESULT_REL_TEMPLATE`, `finish_result_rel(stem)`, `RESULT_CLAUSE` and `result_clause(rel)`.
  - `DISPATCH_LINE` is unchanged. It is the operator's line, quoted word for word, and two existing tests pin it
    byte for byte. The RESULT sentence is a clause of its own, as `HEADLESS_CLAUSE` and `WORKTREE_CLAUSE` are.
- **`seldon/commands/dispatch_worktree.py`**
  - `worktree_prompt` adds `S.result_clause(rel)`.
  - All eight hand-spelled `f"cc_tasks/{...}_RESULT.md"` became `S.finish_result_rel(...)`.
  - What `result_present` reads is unchanged.
- **`docs/evidence/launch_prompt_result_path/`**: `decision.md` (Design by Contract implemented; CI output paths
  implemented in spirit, and why the path stays a protocol constant) and `red.txt`.

## Tests

`tests/test_the_launch_prompt_names_the_result_path.py` has 4 tests. I wrote it first. Its red run, against HEAD
`ad8af56d`'s code, is `red.txt`: 4 failed. All 4 pass now. They check:

- The rendered prompt contains the exact path, in its clause between the dispatch line and the worktree clause.
- If `finish_result_rel` is monkeypatched, the prompt changes with it.
- If it is monkeypatched, `lost_landing`'s `result_present` reading asks for the patched path.
- An AST scan finds that nothing else in `dispatch.py` or `dispatch_worktree.py` builds a `_RESULT.md` path, so a
  second spelling at a finish site fails.

Existing tests, run with Neo4j: 186 passed. The files were `test_dispatch.py` (it still pins `DISPATCH_LINE` byte for
byte), `test_dispatch_launch.py`, `test_recall001_registration.py`,
`test_the_context_managers_thin_callers_in_seldon.py`, `test_sel114_supervisor_lost.py`, `test_disp002_breaker.py`,
`test_disp003_regate.py`, `test_review003_session_pgid.py`, `test_a_key_under_another_name_is_not_inherited.py` and
the new file.

## Departures

- None from Touches. Keeping `DISPATCH_LINE` verbatim meant no existing test had to change.
- The OODA check-in prompt is not changed. A check-in's output is its verdict envelope, and its finish reads no
  `_RESULT.md` (decision, item 4).

## For factory

0. Before acting on this, check that the code is merged: `grep -q "def finish_result_rel"
   ../seldon/seldon/commands/dispatch.py`. That checks a function name, never a commit sha, because the dispatcher
   rebases.
1. Ask (a) of FAC-03 and filing 99290a06 are answered. Every dispatched worktree session's launch prompt now says
   "Write this task's RESULT at cc_tasks/<full stem>_RESULT.md and commit it: the finish reads that path and no
   other, whatever name the task file gives it." The path comes from the same function the finish's
   `result_present` reads, so the two cannot drift.
2. Nothing is asked of factory or of the other consumers. No `CLAUDE.md` or task file needs a new rule. factory's
   existing `CLAUDE.md` rule still holds and is now redundant with the prompt.
3. The filing's §2 says how to see it is gone: no new `kind:session_failed:no_result` instance with `exit_code: 0`
   and every Stop-gate check passed. A RESULT a session leaves at some other path is still not read. The finish was
   left as it was, per the task's "do not change what `result_present` reads".
