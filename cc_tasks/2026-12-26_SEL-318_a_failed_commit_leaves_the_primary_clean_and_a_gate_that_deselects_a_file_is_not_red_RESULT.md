# RESULT: SEL-318, a failed commit leaves the primary clean, and a gate that deselects a whole file is not red

A commit on the primary that is refused or raises now leaves it as it was, for the reach table, the pass ledger and the files brought from a kept
branch. A derived gate command with `-m` or `-k` stays bounded, and is no longer red when all its chosen files are deselected.

**Task:** `cc_tasks/2026-12-26_SEL-318_a_failed_commit_leaves_the_primary_clean_and_a_gate_that_deselects_a_file_is_not_red.md` (no addenda). **Date:** 2026-12-26.

Recall used: seldon:AD-034-R37, seldon:AD-038-R25, seldon:2026-12-25_SEL-303_a_bounded_gate_keeps_what_the_whole_one_held_when_its_command_its_plan_or_its_table_is_short_RESULT, seldon:LESSON-004

## F-06: the choice, and why

**Which projects carry either option.** Of the gate commands in `~/GitHub/*/seldon.yaml`, only hazbrief-mcp's has `-m`. It is several commands, so
nothing is derived from it. No recorded `gate_run` on this machine ended with exit 5 (1,861 runs in ten event stores). So this prevents a fault; it
repairs none that has happened.

**Chosen: exit 5 is read as nothing to run**, for the derived command only.

- The gate stays bounded. Refusing to derive would run the whole suite at every merge of such a project.
- It is what the whole suite says of those files: its `-m` or `-k` leaves the same tests out.
- It needs no change to a ruling. Amendment 55.1 lists the options that are not derived, and neither is on it. SEL-303's own test keeps `-k` derived.
- A failing test exits 1 and a file that cannot be collected exits 2. Both stay red, and both are tested.

The step says `none_collected: true` in the `gate_run` record, so a gate that ran nothing can be seen. A command that adoption wrote into
`seldon.yaml` counts as derived when it is the same text.

**Not covered:** hazbrief-mcp, icsp_notebook and squiddy declare their own `test_command` with `-m`. Exit 5 is still red there, as the task limits this
to a derived command. It has not happened in their 180 recorded runs.

## F-07: a kept branch's task files

- The files are removed when the commit raises, and what it had staged is unstaged.
- Each task is tried by itself. One that raises is in `not_landed` as `step_raised` with the exception, and the record of what landed or was withdrawn
  before and after it is always written.

## F-08: the reach table

It is put back by its bytes, on a refusal and on an exception. The three writers share one function, `worktree.put_back`, so the ledger now uses it
too. It also covers a commit that landed and then raised: the file then keeps what main holds.

## Not fixed, seen on the way

A pass killed between writing the table and committing it still leaves the table uncommitted, and the next pass reads that as `table_moved`.
REVIEW-021 F-01 closed the same case for the ledger. I read this in the code and did not reproduce it.

## Tests

- **Red first:** 21 of 25 cases failed on the old code (`docs/evidence/failed_commit_clean/red.txt`). Six of those failed only because the new
  function was not there. The other four hold what must stay as it was.
- **The acceptance check's file:** 25 passed.
- **The files the change touches:** 420 passed in 25 test files, the four the gate plan names among them. The whole suite was not run here.
- F-06's test runs a real gate in place of the review's, as the task allows.

## Outside the task's Touches

`seldon/core/worktree.py` (the shared function) and `seldon/core/kept_events.py` (the name `step_raised`).

## Review record

F-06 to F-08 are `fixed` with their new tests, and their Issues are updated. `red_tests_queued.py` was empty after that and is removed; it is in git at
`30a6d6e3`.
