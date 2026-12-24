# SEL-291: the tool gate refuses when it fails, and an unwatched child refuses its reach row

**Status:** proposed
**Author:** REVIEW-018 (a dispatched session that did not write the reviewed code), 2026-12-24, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87
**Found in:** seldon:docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/review.md#F-05
**Failure class:** none (the lookups of tool_gate, seldon/commands/dispatch_stations.py and seldon/core/gate_reach_hook/sitecustomize.py returned no class) | seen before: first | cause: a case the check did not foresee is read as permission (record: docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/findings.yaml F-05 and F-06) | change: removes the cause | sfv: unclassed
**Governing:** AD-038-R44 and R45 as amended by AD-038 ADDENDUM 31 (the tool gate and its planted controls); AD-034-R30 as amended by AD-034 ADDENDUM 47 (which processes spoil a reach row).
**Prior art:** fail-safe defaults (Saltzer and Schroeder 1975): what is not shown to be allowed is refused. It departs from nothing.
**Spend:** est. 400k tokens. Basis: two findings at the 150k to 200k each SEL-279's estimate used, plus the planted controls.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_stations.py, seldon/core/controls.py, seldon/core/gate_reach_hook/sitecustomize.py, tests/test_sel291_a_gate_that_fails_refuses.py, docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/findings.yaml` (F-05 and F-06) and `reviewer.md` beside it, whose line numbers are at seldon `0f209f89`;
read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: two checks that read their own failure as a pass

Write each red test in `tests/test_sel291_a_gate_that_fails_refuses.py`, run it red, then fix.

1. F-05: the CLI lets a tool call through when its PreToolUse hook exits with any code but 0 or 2, and `tool-gate` exits 1 on
   an exception in the session guard or the network gate. One input that does it today is a `Workflow` call whose
   `scriptPath` is `~nosuchuser/x.js` (`Path.expanduser` raises `RuntimeError`, which `_workflow_scripts` does not catch).
   Make any exception while the guard or the network gate decides, and hook input that is not JSON, a refusal that names
   the error. Catch `RuntimeError` in `_workflow_scripts` too, so that call gets its own reason. A failure after both have
   decided (reading the store for a hard stop) is a different question: say in the RESULT what it does today, and change
   nothing there.
   Tests: that `Workflow` call is refused, through the command itself; a guard and a network gate made to raise are each
   refused; unreadable input is refused; an ordinary call under each is still admitted. Add the `Workflow` form to the
   network's planted controls.
2. F-06: in a process without coverage.py, `started` reads a child's environment and not its arguments. A Python child
   started with `-E` or `-I` ignores `PYTHONPATH`, so nothing watches it and the row is accepted without the project code
   it ran; the merge gate can then leave that test out. Read the arguments the audit event carries and call `unknown`
   for a Python child given `-E`, `-I` or `-S` (alone or joined, as `-IS`). Check what a child started that way from a
   process that has coverage.py does, and treat it the same if it is unseen too.
   Tests: a helper without coverage.py that starts `python -E` and `python -I` on a project file refuses the row, for each
   way of starting a process the hook reads; the plain form still names the file; a non-Python child with an `-E`
   argument does not refuse it.
   Record how many of the tests' own subprocess calls use these flags, so the RESULT says whether seldon's next table
   refuses rows it accepts today.
3. Run the tests the changes touch.
4. Set the rows of F-05 and F-06 in `docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/findings.yaml` to `disposition: fixed` with their `test:` (or `rejected` or `wont_fix` with
   `evidence:`), keep their `task:`, and re-run `/opt/anaconda3/bin/python
   /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel291_a_gate_that_fails_refuses.py -q -p no:cacheprovider` passes.

**This task may not:** admit a call the gate refuses today, accept a reach row it refuses today, or edit a file in another
repository.
