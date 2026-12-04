# SEL-134: filing bc29d19c is answered: the Stop gate judges the tree's dirt after its checks have run, and names the check that wrote it

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-257 (the coordinator's check-in), answering filing `bc29d19c`, which had waited 47.8 h with no answering task.
**Answers:** seldon:2026-12-02_filing_from_factory_the_stop_gate_judges_the_tree_before_its_checks_run
**Filing answered:** `bc29d19c`, `cc_tasks/2026-12-02_filing_from_factory_the_stop_gate_judges_the_tree_before_its_checks_run.md`. squiddy's filing `cc_tasks/2026-12-03_filing_from_squiddy_registration_should_refuse_a_task_whose_check_runs.md` names this one as either of two fixes for its open case; this task closes that case too and says so in its `## For squiddy` section.
**Governing:** SEL-052 (the Stop gate hands the merge round's `uncommitted_changes` predicate back to the live session); AD-034-R26 (merge evidence); AD-036-R16 and R17 (an answer files its own return).
**Prior art:** the filing's own reading (`seldon/commands/dispatch_stations.py` line 543 evaluates `dirt=_session_dirt(...)` before `S.stop_gate` runs the Part checks); a post-condition is checked after the action it guards, not before (Hoare triples; Meyer, design by contract); git's own `git status --porcelain` before and after a command is how build systems detect a step that writes its sources (Bazel's sandbox, Nix's pure builds).
**Failure class:** kind:merge_blocked:uncommitted_changes | seen before: 10 (hazbrief-mcp:HB-72, squiddy:SQ-114, squiddy:SQ-114R, squiddy:SQ-131, factory:FAC-06, hazbrief-mcp:HB-203, critical-thinking-ai:CTAI-006R, squiddy:REVIEW-006-F1, ...) | cause: the Stop gate reads the tree's dirt before its Part checks run, so a check that writes a tracked file is first seen by the merge round (record: seldon/commands/dispatch_stations.py:543) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: one Stop-gate change with its test, the SEL-126 build class (actual median 226k, 80th percentile 351k), plus the full seldon suite.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch_stations.py, seldon/core/stations.py, tests/test_stop_gate_dirt_after_checks.py, docs/evidence/stop_gate_dirt_after_checks/

Read first: the filing in full; squiddy's filing named above; `seldon/commands/dispatch_stations.py`
(`_session_dirt`, `stop_gate_command`); `seldon/core/stations.py` `stop_gate` (the `dirt` argument, its docstring from
SEL-052, and where the Part checks run). Glob and read every sibling `*SEL-134*ADDENDUM*.md`.

## Part A: the tree is judged after the checks

1. Write the test first (`tests/test_stop_gate_dirt_after_checks.py`) and see it fail: in a dispatched branch
   worktree whose tree is clean when the session ends, a Part `check:` that passes but appends a line to a tracked
   file makes the Stop gate fail, under the same ceiling as a failing check, with a reason that names that check and
   the path it dirtied; a check that writes nothing leaves the gate's answer unchanged; dirt already present before
   the checks is reported as today (SEL-052), without naming a check; outside a dispatched worktree dirt is still not
   judged (`None`).
2. Change the Stop gate so the dirt is read after the Part checks have run (and before, so a path that was clean
   before and dirty after is attributed to the checks; read after each check if that is what naming the check
   needs). Keep `worktree.dirty_paths` with the launch's linked paths excluded as the one predicate: the merge round's
   own. Record the attributed check in the `stop_gate` record beside `dirt`.
3. Run the full suite. Write `## For factory` and `## For squiddy` sections in the RESULT, each with what the consumer
   does with what landed (factory: nothing to build unless it says otherwise; squiddy: the case SQ-177 left open is
   closed, and whether its registration ask is still wanted), and file the returns with `seldon cc return`.

Acceptance:
- `check: python -m pytest tests/test_stop_gate_dirt_after_checks.py -q` passes.
