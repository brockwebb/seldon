# SEL-259 ADDENDUM 01: the merge met SEL-260's edit of the same `source_readers` block in seldon.yaml; land the kept branch on main with main's SEL-258 line and this task's own reader line

**Author:** factory OODA-459 (the coordinator's check-in; F-044, DN-003), 2026-12-15.
**Amends:** Part A: adds step 0 (before every other step). The other steps, the Acceptance list and "What not to do" stand.

## Why

This task's first session finished its work and its RESULT on branch `worktree-dynamic-munching-tiger` (commits
`dd124a54` fix and `8fe89b1e` RESULT; worktree `.claude/worktrees/dynamic-munching-tiger`, kept). The dispatcher's
merge stopped at 2026-12-15T16:03:28Z `rebase_conflict`, files: `seldon.yaml` (Issue `52f4d487`).

Read on 2026-12-15 from the merge base `9e630b23`: SEL-260 (`3036310d`, `6f88f815`) merged to main after this
branch forked. In `seldon.yaml` `dispatch.gate.coverage_map.source_readers`, both sides appended at the same place,
after the SEL-254 entry:

- main (SEL-260) added the declaration of SEL-258's reader,
  `tests/test_a_return_is_not_sequenced_after_a_dated_wait.py: [seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py]`,
  with its own comment, and added `dispatch.gate.budget.must_run` higher up (no conflict there);
- this branch added the same SEL-258 line under a SEL-259 comment, and the new line
  `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py: [tests/test_*.py]`.

SEL-260 does not replace this task. Its `must_run` "never adds a file the selection did not hold"; this task is
what makes a changed test file select the declaration check at all, so SEL-260's `when_changed: ["tests/**/test_*.py"]`
entry for that check only acts once this task lands. No other file this branch changed was touched on main since
the merge base (`seldon/core/gate_plan.py`, `seldon/core/gate_reach.py` and
`tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py` have no commits in `9e630b23..main`).

## Step 0 (new, first)

1. Run `git log --oneline --all -- cc_tasks/2026-12-15_SEL-259_filing_7d2348b1_is_answered_a_source_reader_of_test_files_is_selected_when_a_test_file_changes_RESULT.md`
   to confirm the kept branch. If this session already runs in `.claude/worktrees/dynamic-munching-tiger`, rebase
   that branch onto main; otherwise cherry-pick `dd124a54` and `8fe89b1e` onto this session's branch. Do not redo
   the work and do not re-file the return (FAC-463 `ea80de86` is already filed in factory).
2. Resolve the `seldon.yaml` conflict by this one rule: **keep main's side whole, and add only this task's
   `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py: [tests/test_*.py]` line with its comment**,
   after main's SEL-258 entry. Drop this branch's duplicate SEL-258 line and its comment; the key must appear once.
   Any conflict in another file, or one this rule does not settle, is a finding: abort, write it in the RESULT, end.
3. Correct the RESULT's paragraph "The same miss in seldon itself": SEL-258's reader was declared on main by SEL-260
   (`6f88f815`), and this branch now adds only the declaration check's own reader line. Commit that edit.
4. Run `/opt/anaconda3/bin/python -m pytest tests/test_a_source_reader_of_test_files_runs_when_a_test_file_changes.py tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py -q`
   and the SEL-260 test files that read `must_run` (`grep -l must_run tests/test_*.py`) on the rebased tree, and
   record the summary lines in `docs/evidence/source_reader_of_test_files/green.txt`. Then go on to the Acceptance list.
