REVIEW-019's findings F-02 to F-06 are fixed, each with a test that failed first. AD-034 ADDENDUM 55 records the rule
changes. No project's gate changes today: none has a gate command or a reach table of the kind these fixes act on.

# RESULT: SEL-303, a bounded gate keeps what the whole one held

**Task:** `cc_tasks/2026-12-25_SEL-303_a_bounded_gate_keeps_what_the_whole_one_held_when_its_command_its_plan_or_its_table_is_short.md` (no addenda). **Date:** 2026-12-25.

Recall used: seldon:AD-034-R32, seldon:AD-034-R38

## What changed

| Finding | Before | Now |
|---|---|---|
| F-02 | A test command was derived from a gate command with `--ignore` or a coverage floor, and carried it to a part of the suite | No command is derived. The gate command runs as it is and `unbounded` names the option |
| F-03 | When the merge gate's plan could not be made, the task's `**Gate:** full` header and main's red run were dropped | `unplanned` gets both, read by the same code `plan` uses. `main_red` is on the record |
| F-04 | Test files whose reach row was refused filled the budget ahead of tests known to reach the change | `held_reach` selects a refused file like a table row. Refused files nothing connects to the change come after the selected ones |
| F-05 | A `budget` that declared only `seconds` was refused | It is laid over the default budget. An unknown key is still refused |
| F-06 | `seldon dispatch status` blamed missing slices | It gives the reason in `unbounded` |

- **Options (F-02):** the task's list, plus `--nf`, `--lfnf`, `--sw-skip`, `--sw-reset` and the long forms, which read
  the same cache. They are also found inside `PYTEST_ADDOPTS` and `-o addopts=`. They are listed once, in
  `gate_plan.WHOLE_SUITE_OPTIONS`.
- **Stop gate (F-03):** unchanged. It still hands a plan it cannot make to the merge round.
- **Comments:** the places in `reviewer.md` L6-2 are corrected, with others of the same kind in the three gate modules. One
  is in `seldon/core/dispatch.py`, which the task's `Touches` does not name; only a comment changed there.

## One departure from ADDENDUM 51

ADDENDUM 51 takes every file outside the table before the files the table selected. A refused file that nothing connects to
the change now comes after them. The reason: it is not new, and a test known to reach the change is worth more than one
nothing is known about. New files keep their place. A refused file that does not fit is still named in `owed`, so main's
whole run covers it.

## What a replay shows

Seldon's own reach table with half its rows refused (210 of 421), five of its newest code commits planned, no test run
(`docs/evidence/bounded_gate_keeps/replay.txt`):

| Test files the gates ran | Before | Now | With the whole table |
|---|---:|---:|---:|
| Known to reach the change | 23 | 30 | 29 |
| New to the table | 0 | 7 | not counted |
| Refused, nothing connects them to the change | 11 | 0 | none refused |

Five commits show the direction, not a rate.

## A gap that stays

The derivation reads the gate command only. A coverage floor or an ignored path set in `pyproject.toml` or `.coveragerc`
is not seen. ADDENDUM 55 says so; such a project declares its own `test_command`.

## Tests

- **Red first:** 27 of 36 cases failed on the base code. The other nine already held
  (`docs/evidence/bounded_gate_keeps/red.txt`).
- **Acceptance check:** 36 passed.
- **REVIEW-019's tests** moved with their assertions kept. F-03's was rewritten to pass the arguments directly and to check
  more; F-04's and F-06's also check more. No decision needed another reading.
- **Test files that use the gate modules:** all 47, 899 passed. After the last code change, 27 files (those that
  read the reach table, the status and the schedule) ran again: 575 passed.
- **AD-034-R74's check** (`python -m seldon.core.gate_reach try .`): 1 file recorded, 0 refused.
- **The whole suite was not run.** The merge gate selects its own.

## Records

- The rows of F-02 to F-06 are `fixed` with their new tests, `red_tests_queued.py` is removed, and `review_findings.py
  issues` updated 5 Issues with 0 failures.
- Three amendments wait in `docs/decisions/register/pending/` for their numbers at the merge: R37, R38 and R56.
- `seldon prior-art verify` passes on ADDENDUM 55 and is recorded (event `02ca7c57`).
