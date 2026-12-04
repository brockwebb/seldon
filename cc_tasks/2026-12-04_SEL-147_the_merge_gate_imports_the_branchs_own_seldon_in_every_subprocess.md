# SEL-147: the merge gate imports the branch's own seldon in every subprocess, so a branch that changes the hooks is not tested against main's

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-279 (the coordinator's check-in), from SEL-136's red merge gate.
**Governing:** AD-034 (the merge gate and `gate_command`); AD-034-R42 (a re-gate red because main is red); factory FAC-183 and DIAG-001 (a red gate is redriven only after naming what changed).
**Prior art:** SEL-136's own RESULT, section "Finding" (branch `worktree-abundant-churning-wozniak`, commit after `ea45040d`), which found and stated this cause; SEL-094's prior-art task and `tests/test_gate_commands_load_the_recorder.py` (why `.` comes first and the runner's PYTHONPATH is kept after it). Outside: Python's documentation of `PYTHONPATH` and `sys.path` (a relative entry is resolved against the importing process's current directory, so it names a different directory in a subprocess started elsewhere) and of `-P` (the script's directory is not prepended). The session verifies both against the Python 3 docs and records the verdict.
**Failure class:** kind:merge_blocked:regate_red | seen before: 31 instances in 26 tasks (hazbrief-mcp:HB-217, seldon:SEL-041, seldon:SEL-043, seldon:SEL-045, seldon:SEL-051, seldon:SEL-065, seldon:SEL-076, seldon:SEL-136, ...); the 52 test files of this red: 4 instances in 4 tasks (SEL-043, SEL-065, SEL-076, SEL-136) | cause: `gate_command` and the scoped tier's `test_command` put a relative `PYTHONPATH="."` before pytest; the launch line's hooks run `python -P -m seldon` in each scenario's own directory, where `.` names nothing, so they import the primary's installed seldon (main) and not the branch; SEL-136's new plant `none_mcp_resource` therefore went through main's gate and every test launch was refused `limit_control_failed` (record: seldon logs/dispatch/2026-12-04_SEL-136_the_network_header_holds_the_mcp_resource_tools.gate.log, 28 lines `refused: limit_control_failed ... ReadMcpResourceTool ... went through`; 154 failed, 5121 passed in 1926.87 s; the same tip passed 5275 with an absolute PYTHONPATH in the session, SEL-136 RESULT "Verification") | change: removes the cause | sfv: none (an import path resolved to main's code in the gate's subprocesses; a test-environment defect, not degraded pipeline state)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: one Part of the SEL-126 build class (actual median 226k, 80th percentile 351k), one config change with a pinning test, plus two full seldon suite runs (the reproduction on SEL-136's tip and the suite on this branch).
**Parts:** A 1.0.
**Network:** none
**Exclusive:** yes
**Touches:** seldon.yaml, tests/test_gate_pythonpath_is_absolute.py, docs/evidence/gate_pythonpath/

Exclusive because it rewrites the gate command every launch's merge reads.

Read first: SEL-136's RESULT on branch `worktree-abundant-churning-wozniak`
(`git show worktree-abundant-churning-wozniak:cc_tasks/2026-12-04_SEL-136_the_network_header_holds_the_mcp_resource_tools_RESULT.md`),
the comments above `gate_command` and `test_command` in `seldon.yaml`, `tests/test_gate_commands_load_the_recorder.py`,
and how the runner executes `gate_command` (shell or not; whether `$PWD` or another variable naming the worktree
expands there). Glob and read every sibling `*SEL-147*ADDENDUM*.md`.

## Part A: the gate's PYTHONPATH names the worktree by an absolute path

1. Reproduce, read-only, before changing anything. In a scratch worktree of SEL-136's branch tip (outside this
   task's worktree; remove it after), run `tests/test_dispatch_serial_transcript.py` and
   `tests/test_sel114_supervisor_lost.py` twice: once with the gate's own relative `PYTHONPATH=".:..."`, once with an
   absolute path to that worktree first. Record both outcomes and their command lines in
   `docs/evidence/gate_pythonpath/reproduction.md`. Expected: red with the relative path (refused
   `limit_control_failed` on `none_mcp_resource`), green with the absolute. If the relative run is green, stop, say so
   in the RESULT, and do not change the gate.
2. Test first (`tests/test_gate_pythonpath_is_absolute.py`) and see it fail on main: the PYTHONPATH that
   `gate_command` and `test_command` set, once expanded as the runner expands it in a given worktree, starts with that
   worktree's absolute path and still keeps the runner's PYTHONPATH after it (so `test_gate_commands_load_the_recorder`
   still holds); and a subprocess started in another directory under that environment imports `seldon` from the
   worktree, not from the installed copy.
3. Change `gate_command` and `test_command` in `seldon.yaml` so the first PYTHONPATH entry is the worktree's absolute
   path (the form chosen from what the runner expands; no path is hardcoded). Update the comment above each with this
   task's id, the cause and the record above.
4. Run the full seldon suite once on this branch with the new `gate_command` as the gate runs it.
5. In the RESULT, name this task's merge as what has changed for SEL-136's red gate (task `f3515640`), so the next
   check-in can redrive SEL-136 on it. Do not redrive SEL-136 from this session.

Do not: touch SEL-136's branch; change any test SEL-136 changed; change `-n`, timeouts or any other part of the gate.

Acceptance:
- `check: python -m pytest -q -p no:cacheprovider tests/test_gate_pythonpath_is_absolute.py tests/test_gate_commands_load_the_recorder.py` passes.
- `check: test -f docs/evidence/gate_pythonpath/reproduction.md` passes.
