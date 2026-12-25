# AD-034 ADDENDUM 55: a bounded gate keeps what the whole one held

**Date:** 2026-12-25. **Status:** Accepted. Decided in the task that builds it, SEL-303
(`cc_tasks/2026-12-25_SEL-303_a_bounded_gate_keeps_what_the_whole_one_held_when_its_command_its_plan_or_its_table_is_short.md`),
from REVIEW-019's findings F-02 to F-06. The operator may override it afterwards.
**Amends:** AD-034-R37 (Amendment 55.1: as ADDENDUM 51 left it); AD-034-R38 (55.2: as ADDENDUM 50 left it); AD-034-R56
(55.3: as ADDENDUM 51 left it). No new ruling.
**Reads, does not amend:** AD-034-R32 and R39 as ADDENDUM 51 left them. They already said what the merge gate's fallback
did not do (section 4).
**Code:** `seldon/core/gate_plan.py`, `seldon/core/gate_budget.py`, `seldon/core/gate_reach.py`,
`seldon/commands/dispatch.py`, `seldon/commands/dispatch_worktree.py`.
**Tests:** `tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py`.
**Evidence:** `docs/evidence/bounded_gate_keeps/` (`red.txt`, `replay.py`, `replay.txt`) and
`docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/`.

## 1. Why

ADDENDUM 51 put a chosen part of the suite where the whole suite had run. Running everything had also covered things no
ruling named: a coverage floor held, an excluded test file stayed excluded, a file whose row was refused always ran, and a
gate that could not be planned still answered the task's header and main's red run. Five places went on assuming it.

## 2. Prior art

### External

- **Elbaum, Rothermel and Penix 2014** (`elbaum2014cirts`, as ADDENDUM 51 read it): recent failures, then what has not
  run within a window or is new, before the submit; the rest after it. *Followed.* A file whose row was refused is not
  "new" in that sense: it has run before.
- **Ekstazi** (`gligoric2015phd`, as ADDENDUM 50 read it): an entity with no information is selected. *Followed* as far as
  the budget allows: such a file is still a candidate of every plan, and is owed when it does not fit.
- **pytest's documentation** (docs.pytest.org, "Changing standard (Python) test discovery" and "How to re-run failed
  tests", read 2026-12-25; `pytest --help` 9.0.2) and **pytest-cov's** ("Configuration"). `--ignore`, `--ignore-glob` and
  `--deselect` say what collection leaves out. `--lf`, `--ff`, `--nf` and `--sw` read the last run's cache.
  `--cov-fail-under` is a floor on the total.
- saved receipt: 3935d5eb37086f7b

  By the lines the search printed, no row is about a test whose dependencies are not known.

### Internal

- ADDENDUM 50 (refused rows, `held_reach`): *amended.* Both its reasons rested on "a left-out file always runs".
- ADDENDUM 51 (the bounded gate, its order, its defaults): *followed,* with one departure, in Amendment 55.3.
- ADDENDUM 32 (what the table selects): *followed;* the held pairs are read by the same code.
- saved receipt: b1c87e9c65348322

## 3. The rulings, as amended

<a id="AD-034-R37-SEL-303"></a>Amendment 55.1, of AD-034-R37: No test command is derived from a gate command that carries an option whose meaning rests on the whole suite: `--ignore`, `--ignore-glob`, `--deselect`, `--cov-fail-under`, and those that read pytest's cache of the last run (`--lf`, `--ff`, `--nf`, `--sw`, `--sw-skip`, `--sw-reset`, `--lfnf` and their long forms), written `--x=v` or `--x v`, to pytest itself or inside `PYTEST_ADDOPTS` or `-o addopts=`. The gate command runs as it is and `unbounded` names the option. The options are listed once, in `gate_plan.WHOLE_SUITE_OPTIONS`. A `test_command` the project declares is its own statement and is not read for them. Each key of a declared `budget` mapping has its own default: the mapping is laid over the default one and then checked, and an unknown key is refused. Where a project's gate is not planned, `seldon dispatch status` gives the reason in `unbounded`.

<a id="AD-034-R38-SEL-303"></a>Amendment 55.2, of AD-034-R38: Where Amendment 50.1 says `held_reach` "selects nothing", read: the planner asks `held_reach` for a changed code file as it asks the table's rows, and a left-out file whose held pairs name what changed is selected as a file the table selected. Where it says "a left-out file runs in every scoped plan made from that table", read: it is a candidate of every such plan, inside the budget. The held pairs stay out of the table's rows and of its next recording's, as before. There is still no limit on how many files may be left out, for the reason in section 4.

<a id="AD-034-R56-SEL-303"></a>Amendment 55.3, of AD-034-R56: Class 4 of Amendment 51.5, files outside the reach table, is the files no recording has met. A file whose row was refused is not in it. One that the slices, a declared reader or its held pairs connect to the change is in class 6. One that nothing connects to the change comes after class 6 and before class 7, the rest of the suite. A refused file in class 1, 2, 3 or 5 keeps that place. Any refused file left out is a cause in `owed`, as the files of classes 3 to 5 are.

## 4. What follows from it

- **The departure from ADDENDUM 51's order, and its reason.** It put every file outside the table ahead of the files the
  table selected. With many rows refused at once (a database that went away during a recording), those files fill the
  budget in a shuffled order and the tests known to reach the change are left out. Knowing that a test reaches the change
  is a better reason to run it than knowing nothing of it.
- **Why there is still no limit on refused rows.** Not because each always runs. The table still chooses by the rows it
  has and by what it held of the others, and what does not fit is owed to main's whole run. Keeping the older table instead
  would discard the fresh rows.
- **The merge gate's fallback now does what R32 and R39 say.** When a plan could not be made, a header that asks for the
  whole suite gets it. Under a red main the files that run failed always run, and `main_red` is on the record. Both are read
  by the code a plan uses. The Stop gate still hands such a plan to the merge round.
- **An option pytest reads from the project's own files is not seen** (`addopts` in `pyproject.toml`, `fail_under` in
  `.coveragerc`). The derivation reads the gate command alone. Such a project declares a `test_command`.
- **No project's gate changes today.** No gate command under `~/GitHub` that a test command is derived from carries one of
  these options, and no committed reach table has a refused row (read 2026-12-25).
- **Rejected: taking the ignored paths out of the candidates.** It would need pytest's own reading of each path and glob.
- **Rejected: putting a held file ahead of new ones.** Nothing at all is known of a new file, which is Elbaum's reason.

## 5. What to watch

The share of the tests known to reach a change that its gate runs while rows are refused. `replay.txt` plans
five of seldon's own commits with half its table's rows refused. The gates ran 30 test files known to reach the change, 23
before this and 29 with the whole table; 7 files new to the table, none before; and no refused file that nothing connects
to the change, 11 before. In the record: `gate_run` with `refused_unconnected` in
`always`, and `gate_budget_escape` records for those gates.
