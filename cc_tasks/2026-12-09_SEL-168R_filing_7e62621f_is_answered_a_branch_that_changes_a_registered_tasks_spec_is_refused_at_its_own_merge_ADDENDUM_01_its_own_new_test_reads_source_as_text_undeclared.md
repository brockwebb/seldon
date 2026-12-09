# SEL-168R ADDENDUM 01: the merge gate's one red is this branch's own new test reading source as text, undeclared

**Author:** factory coordinator, check-in OODA-352 (factory), 2026-12-09. From this task's merge-gate log.
**Amends:** the base task. It does not change its Parts, checks or headers.

What is true now (read it, do not take it on trust):
- The merge was refused `regate_red` at 15:20:09Z (gate run `10d676a4`, 2,479 s, the whole suite because the reach
  table is stale). One test failed, and it is this branch's, not the machine load's:
  `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py::test_every_test_file_that_reads_source_as_text_is_a_declared_source_reader`,
  `AssertionError: read source as text but are not in coverage_map.source_readers: ['tests/test_sel164_foreign_spec_modified.py']`
  (the gate log `logs/dispatch/2026-12-09_SEL-168R_..._own_merge.gate.log`).
- The cause is `test_the_check_sits_beside_the_own_file_check_in_the_merge_round` in
  `tests/test_sel164_foreign_spec_modified.py`. It calls `inspect.getsource(W._merge)` and asserts the order of three
  calls in the source text. A test that reads code as text must be named in `seldon.yaml`
  `dispatch.gate.coverage_map.source_readers`, or a later change to that code would not select it (SEL-171).
- `seldon.yaml` is not in this task's Touches, and its gate block is what every launch reads.

What this session does:
1. Resume on the kept branch `worktree-breezy-baking-orbit` (head `e9b3136d`, with its RESULT). Do not redo the work.
   If the launch gave a fresh worktree without those commits, cherry-pick `main..worktree-breezy-baking-orbit` first.
2. In `tests/test_sel164_foreign_spec_modified.py`, replace that one test with one that checks behaviour, not source
   order: a branch that edits both its own spec and another registered task's spec is refused `spec_modified` (the
   own-file check comes first), and a branch refused for another task's spec never reaches the gate-evidence step.
   Do not edit `seldon.yaml`.
3. Run `tests/test_sel164_foreign_spec_modified.py` and
   `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py -k source_reader`. Both pass.
4. Add a short "Resumed (ADDENDUM 01)" section to the RESULT: the red, the replaced test, the two runs.
