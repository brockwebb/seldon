# SEL-255 decision: the launch prompt names the RESULT path the finish reads

**Answers:** filing `99290a06` (`cc_tasks/2026-12-13_filing_from_factory_the_launch_prompt_does_not_name_the_result_path.md`),
which repeats ask (a) of factory's `cc_tasks/2026-11-02_FAC-03_filing_result_filename_convention_mismatch.md`.
**Date:** 2026-12-15.

## What was found

- The finish's `result_present` is `WT.show(project_dir, branch, f"cc_tasks/{stem}_RESULT.md") is not None`
  (`seldon/commands/dispatch_worktree.py`, in the ordinary finish and in `lost_landing`). It is not
  `ooda.result_path`; that is the OODA brief's path to a predecessor's RESULT, and it is the task file's own
  directory, not `cc_tasks/`. The same path was spelled out by hand at eight places in `dispatch_worktree.py`:
  both `result_present` readings, five `finish["result_path"]` records and the two RESULT exemptions in the
  Touches audits.
- The launch prompt (`worktree_prompt`) was the Recall block, then `DISPATCH_LINE` (only `{rel}` and `{stem}`),
  then `WORKTREE_CLAUSE`, which says "commit everything on this branch, including the RESULT" and never gives the
  path. A session whose task file named no path had nothing to go on but a convention it had to know already.
  That is what happened in icsp_notebook ICSP-013 (`dispatch_finished` 27c30ef1, 2026-12-13T20:53:09Z, exit 0,
  every Stop-gate check passed, `result_present: false`) and in factory FAC-01 and FAC-02.

## Decision

1. **One function holds the path.** `seldon.commands.dispatch.finish_result_rel(stem)` returns
   `RESULT_REL_TEMPLATE.format(stem=stem)`, where `RESULT_REL_TEMPLATE = "cc_tasks/{stem}_RESULT.md"`. All eight
   sites in `dispatch_worktree.py` now call it. What `result_present` reads is unchanged, byte for byte. It is a
   named constant, not configuration. It is the protocol's RESULT convention (LESSON-003), which other code reads
   too (`returns.py`, `stations.py`, `cc complete`). Making it tunable here alone would open the drift this task
   closes.
2. **The prompt gets the path from that function.** A new `RESULT_CLAUSE`, filled by `result_clause(rel)` through
   `finish_result_rel`, goes right after the dispatch line and before the worktree clause:
   "Write this task's RESULT at cc_tasks/<stem>_RESULT.md and commit it: the finish reads that path and no other,
   whatever name the task file gives it."
3. **`DISPATCH_LINE` stays verbatim.** Its comment says it is the operator's dispatch line, quoted rather than
   paraphrased. Two existing tests pin it byte for byte (`tests/test_dispatch.py`,
   `tests/test_recall001_registration.py`). The RESULT sentence is a separate clause, added the same way
   `HEADLESS_CLAUSE` and `WORKTREE_CLAUSE` are: text that is true of a dispatched session and that the operator's
   line does not carry.
4. **The OODA check-in prompt** (`dispatch_ooda.py`, `O.prompt(b) + HEADLESS_CLAUSE`) is out of scope. A check-in's
   output is its verdict envelope, not a `_RESULT.md`, and its finish has no `result_present`.

## Prior art: what this implements

- **Design by Contract** (Meyer, "Applying Design by Contract", IEEE Computer 25(10), 1992). The postcondition the
  caller checks, "a RESULT is committed at P", is now stated in the interface the callee is given (the launch
  prompt), and P comes from the same definition the caller's check uses. **Implemented.**
- **CI output paths in the job definition** (GitHub Actions `actions/upload-artifact` `path:`, GitLab CI
  `artifacts:paths`). The runner is handed the output path; the job's script does not have to guess it.
  **Implemented in spirit.** The path is in what the session is handed. Unlike CI, the path is fixed by the
  protocol rather than declared per job, because every reader of RESULTs depends on the convention.

## Evidence

- Red: `docs/evidence/launch_prompt_result_path/red.txt`. The test, run against HEAD's code before the change,
  had 4 failures (`finish_result_rel` and `RESULT_REL_TEMPLATE` were absent).
- Green: `tests/test_the_launch_prompt_names_the_result_path.py`, 4 passed. These tests check that the rendered
  prompt names the exact path; that changing `finish_result_rel` changes the prompt; that changing it also changes
  what `lost_landing`'s `result_present` reads; and, by AST scan, that no other place in `dispatch.py` or
  `dispatch_worktree.py` builds a `_RESULT.md` path, so a second spelling fails the test.
- The existing launch-prompt and finish tests passed unchanged: 186 passed across `test_dispatch.py`,
  `test_dispatch_launch.py`, `test_recall001_registration.py`, `test_the_context_managers_thin_callers_in_seldon.py`,
  `test_sel114_supervisor_lost.py`, `test_disp002_breaker.py`, `test_disp003_regate.py`,
  `test_review003_session_pgid.py`, `test_a_key_under_another_name_is_not_inherited.py` and the new file.

## What would show it is gone (the filing's §2)

A dispatched session whose task file names no RESULT path writes `cc_tasks/<full stem>_RESULT.md`. In the record,
`kind:session_failed:no_result` gets no new instance with `exit_code: 0` and every Stop-gate check passed.
