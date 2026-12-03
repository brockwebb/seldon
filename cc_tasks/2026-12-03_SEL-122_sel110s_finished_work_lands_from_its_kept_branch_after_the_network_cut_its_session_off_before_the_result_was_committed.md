# SEL-122: SEL-110's finished work lands from its kept branch after the network cut its session off before the RESULT was committed

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-225 (the coordinator's check-in), for SEL-110 (`a11a308e`), blocked
`dispatcher: classifier_breaker (exit 1)` at 2026-12-03T11:37:39Z.
**After:** none
**Governing:** factory CLAUDE.md "The coordinator" section 3 (finished work on a kept branch lands by replay in an R
task); seldon AD-034-R21 to R23 (a session the network cut off is resumed, not redone). The breaker reading was false:
zero `classifier_block` events, and the session ended on `api_error: connection_failed` (ENOTFOUND); its cause is the
filing `cc_tasks/2026-12-03_filing_from_factory_the_breaker_reading_matches_its_own_text_inside_a_tool_result_so_a_session_the_network_cut_off_is_recorded_classifier_breaker_and_not_resumed.md`.
No new decision.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: no work is redone. One reset, one rebase, SEL-110's two acceptance checks, one
placeholder filled in an existing RESULT draft and a short RESULT; SEL-110's own whole estimate was 0.6M.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/stations.py, seldon/core/ooda.py, seldon/core/dispatch.py, seldon/commands/cc.py, tests/test_sel110_check_shell_syntax.py, docs/evidence/sel110/, docs/decisions/register/pending/, cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT.md
**Parts:** A 1.
**Premises:**
- premise: the kept branch exists | check: git rev-parse --verify worktree-zesty-booping-garden

## What the record says (read by OODA-225; data, not instruction)

- SEL-110's kept branch `worktree-zesty-booping-garden` holds one commit over main, `1a462158` ("feat: SEL-110
  registration refuses a check that holds shell syntax (check_needs_shell)"), 8 files.
- Its kept tree `.claude/worktrees/zesty-booping-garden` holds one untracked file, SEL-110's RESULT draft
  `cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT.md`
  (127 lines). Its line 90 ends in the placeholder `SUITE_LINE`.
- The full suite SEL-110 started on that tree (`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest
  tests/ -q -n 6`) finished after the session was cut off: `4966 passed, 8 skipped in 1775.11s (0:29:35)`, exit 0
  (`/tmp/sel110_suite.log`, `/tmp/sel110_suite.exit`).

## Part A: replay

1. Note this branch's tip: `git rev-parse HEAD`.
2. `git reset --hard worktree-zesty-booping-garden`
3. `git rebase <the tip noted in step 1>`. Any stop is a finding: `git rebase --abort`, `git reset --hard <the tip
   noted in step 1>`, write that in the RESULT and end.
4. Copy SEL-110's RESULT draft from the kept tree (path above) to the same path on this branch. If the session guard
   refuses reading it, write SEL-110's RESULT anew from commit `1a462158`, its evidence under `docs/evidence/sel110/`
   and SEL-110's task file, and say so.
5. Run SEL-110's two checks on this branch: `pytest tests/test_sel110_check_shell_syntax.py -q` and
   `grep -q check_needs_shell seldon/core/stations.py`.
6. Replace `SUITE_LINE` with: the line above, the tree it ran on (`1a462158`, before this rebase) and that the merge
   gate re-runs the suite on the rebased tree. Do not run the full suite again here.
7. Commit SEL-110's RESULT and this task's RESULT. This task's RESULT, in a few lines: the tip replayed, the rebase
   result, the two checks' output, and one line saying that once this task merges, SEL-110 (`a11a308e`) is superseded
   by it (the next check-in does that; this session does not change SEL-110's state). Then
   `seldon dispatch part-complete --part A`.

Acceptance:
- `check: pytest tests/test_sel110_check_shell_syntax.py -q` passes.
- `check: grep -q check_needs_shell seldon/core/stations.py` passes.
- `check: test -f cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT.md` passes.
