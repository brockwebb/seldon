# ADDENDUM 01 to 2026-12-01_SEL-089_the_design_notes_with_no_passing_verdict_get_one_recorded_and_the_failing_ones_are_listed: the census argument from a worktree

**Author:** OODA knowledge source on 36b028f5 (AD-038-R16)

## What the predecessor's RESULT leaves wrong in this task

The task says to re-read the list at launch with `python scripts/sel084/census.py ..`. The script's one argument is
"the directory holding the primary checkouts" (`scripts/sel084/census.py`, line 14), and it joins each repository
name onto it. SEL-084 ran it from the primary checkout, where `..` is that directory. This task is dispatched into a
worktree, `<seldon>/.claude/worktrees/<name>/`, where `..` is `.claude/worktrees/`.

Observed in this worktree on 2026-12-01:

- `PYTHONPATH=. python scripts/sel084/census.py ..` exits 0 and reports **0 refusals and 0 unverified notes**. Every
  one of the nine repositories lands in `no_gate`. It fails silently: the empty list looks like "R37 already verified
  everything".
- `PYTHONPATH=. python scripts/sel084/census.py ../../../..` reports 14 refusals and **140** unverified notes: seldon
  57, squiddy 32, hazbrief-mcp 26, ai-readiness-kg 13, critical-thinking-ai 6, factory 6, and 0 in icsp_notebook,
  arnold and aacps-ai-policy. That is down from the RESULT's 142, as the task expected.

## Amendment

1. At launch, run the census against the directory that holds the primary checkouts, which is four levels up from
   the worktree root: `PYTHONPATH=. python scripts/sel084/census.py ../../../..`. Do not run it with `..`.
2. Before using the census, check that its `no_gate` list does not name all nine repositories. If it does, the path
   is wrong. Stop and fix the path. Do not read that output as "nothing to verify".
3. `scripts/sel089/verify_all.py` resolves repositories the same way, so it takes the same directory as an argument.
   It must fail loudly, exit non-zero and name the path when a listed repository's checkout does not exist there
   (CLAUDE.md section 4). A missing repository must not become zero units.
4. Size the run from the census it reads at launch. Today that is 140 units, and the pilot and ETA are measured on
   those, not on the RESULT's 142.

Nothing else in the task changes. AD-036-R37 and the checkpoint plan stand as written.
