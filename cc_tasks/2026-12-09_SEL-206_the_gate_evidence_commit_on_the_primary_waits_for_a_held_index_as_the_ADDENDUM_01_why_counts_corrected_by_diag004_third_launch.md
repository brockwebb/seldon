# ADDENDUM 01 to 2026-12-09_SEL-206_the_gate_evidence_commit_on_the_primary_waits_for_a_held_index_as_the: the Why's counts, as DIAG-004's final RESULT corrected them

**Author:** OODA knowledge source on 398f9a95 (AD-038-R16)
**Date:** 2026-12-09.
**Source:** `cc_tasks/2026-12-08_DIAG-004_why_the_failure_class_kind_refused_dirty_tree_recurs_diagnosed_read_only_RESULT.md`,
sections "The episodes" and "What the third launch changed".

## What changes

This task was written from DIAG-004's second launch. Its `## Why` says the diagnosis found "eight episodes, five
writers. Seven cleared with no hand." DIAG-004's third launch, whose RESULT is the one merged, corrected both:

- There are **nine** episodes and **six** writers. The ninth (E9, squiddy, 2026-12-09) is a dead serial supervisor's
  uncommitted launch lines; it is SEL-211's cause, not this task's.
- **Six of nine** cleared with no hand, not seven of eight: E8 (`.DS_Store`, critical-thinking-ai) was ended by
  `.git/info/exclude` lines a person added. Three needed a person: E5 (this task's cause, the staged file, 653 s),
  E8 and E9.

Read the Why with those counts, and do not repeat "seven cleared with no hand" in this task's RESULT. Nothing else
changes: E5 is still the one episode this cause produced, `commit_paths_on_main` is still the one unrouted committer
(confirmed at HEAD: `seldon/commands/dispatch_worktree.py` `commit_paths_on_main` exists and does not call
`git_index_waiting`; `core/dispatch.py` `commit_paths` does), and Part A, its prediction, its acceptance check and
its "What not to do" stand as written.
