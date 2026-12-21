# SEL-270 ADDENDUM 01: the merge gate was red on the branch's own change; `seldon/commands/go.py` keeps an `import re` it no longer uses

**Author:** factory OODA-503 (the coordinator's check-in; F-044, DN-003), 2026-12-21.
**Amends:** Part A: adds step 0 (before every other step). The other steps, the Acceptance list and "What not to do" stand.

## Why

This task's first session finished its work and its RESULT on branch `worktree-glittery-mapping-cake` (commit
`ebdbf174`; kept). The dispatcher's merge stopped at 2026-12-21T07:19:55Z `merge_blocked`, reason `regate_red`,
classed `branch` by seldon: `tests/test_sel081_store_lock_and_reconcile.py` failed alone on the merged tip and
passed on main's base. Read from the gate log
(`logs/dispatch/2026-12-21_SEL-270_filing_f6ec1393_is_answered_handoffs_of_one_date_are_ordered_by_the_commit_that_added_each.gate.log`):

    E         Left contains one more item: "seldon/commands/go.py:5: 're' imported but unused"
    FAILED tests/test_sel081_store_lock_and_reconcile.py::test_sel081_no_pyflakes_message_in_the_package
    1 failed, 6485 passed, 8 skipped in 1643.42s (0:27:23)

The cause is in the branch: it moved `_HANDOFF_DATE_PREFIX_RE` (the only user of `re` in `seldon/commands/go.py`)
into `seldon/core/handoff.py` and left `import re` at line 5. `pyflakes` over the branch's `go.py` gives exactly
that one message, and none over its `seldon/core/handoff.py`. Seldon main has not moved since the branch's base
(`c580a6e0`). So the redrive is justified by this addendum, which changes the branch.

## Step 0 (new, first)

1. Run `git log --oneline --all -- cc_tasks/2026-12-21_SEL-270_filing_f6ec1393_is_answered_handoffs_of_one_date_are_ordered_by_the_commit_that_added_each_RESULT.md`
   to confirm the kept branch. If this session runs in `.claude/worktrees/glittery-mapping-cake`, rebase it onto
   main; otherwise cherry-pick `ebdbf174` onto this session's branch. Do not redo the work.
2. Delete the line `import re` from `seldon/commands/go.py`, after `grep -n "\bre\." seldon/commands/go.py` shows no
   remaining use. Do not excuse the message in the test: the import is dead.
3. Run `/opt/anaconda3/bin/python -m pyflakes seldon/commands/go.py seldon/core/handoff.py` (no output expected) and
   `/opt/anaconda3/bin/python -m pytest tests/test_sel081_store_lock_and_reconcile.py tests/test_handoff_picker.py -q`
   plus this task's own test file, and record the summary lines in
   `docs/evidence/handoff_commit_order/green_after_addendum_01.txt`.
4. Add one line to the RESULT under Departures naming this addendum and the removed import, and commit.
