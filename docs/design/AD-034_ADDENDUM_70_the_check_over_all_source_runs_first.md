# AD-034 ADDENDUM 70: a check that reads all of the source may be declared to run early

**Date:** 2026-12-30. **Status:** Accepted. Decided in the task that builds it, SEL-381
(`cc_tasks/2026-12-30_SEL-381_the_check_for_unused_imports_runs_at_every_merge_that_changes_seldon_s.md`), from factory's
OODA-673. The operator may override it afterwards.
**Amends:** AD-034-R56 (Amendment 70.1), as SEL-260 left what `must_run` may name. No new ruling.
**Reads, does not amend:** Amendment 51.5 (`must_run` is taken inside the budget); Amendment 62.1 (what comes before it);
Amendment 60.1 (what a file with no row is charged); AD-034-R58 (what escapes is recorded).
**Code:** `seldon.yaml` (`dispatch.gate.budget.must_run`). In `seldon/core/gate_budget.py` only the text that says what an entry is for.
**Tests:** `tests/test_no_unused_import_or_undefined_name_in_the_package.py`;
`tests/test_a_budgeted_gate_runs_the_checks_of_records_its_change_must_update.py`.
**Evidence:** `docs/evidence/unused_import_check/` (`replay.md`, `replay.py`, its outputs, `red.txt`).

## 1. What was wrong

SEL-363 left an unused import in `seldon/` on 2026-12-29. Its gates had selected the check that finds this and left it out for lack of
room, as did those of the seven changes that landed after it. Main's whole run found it a day later and closed merges.

Any change to a module can break this check, so its history says nothing about the next change. It was one test in a file of
store-lock tests, charged 45 s.

## 2. Prior art

### External

- **Memon and others 2017** (p. 7) and **Machalica and others 2019** (p. 5), as SEL-260 read its held copies
  (`docs/evidence/first_red_scheduled_run_under_the_budget/decision.md`): the kind of change predicts which tests break. *Followed*, as
  SEL-260 did: declared, not learned, because the record holds few failures per file.
- saved receipt: 06527ccb679853df

  By the 40 lines the search printed, no row is about choosing tests by the kind of change. The task's Network line is `none`, so
  nothing was fetched.

### Internal

- SEL-260 made `must_run` for a test that compares the code with a record kept by hand. *Widened* here by one case.
- SEL-274 (REVIEW-016 F-18) made any changed module select this check. *Relied on:* `must_run` never selects a file.
- saved receipt: 262630d2040d1ffe

## 3. The choice

`must_run`, with `when_changed: ["seldon/**/*.py"]`, and the check in a file of its own. The other places were read in the code:

- **A slice that runs pyflakes as a command** runs outside the budget. But a path a slice names is not sent to the reach table, so every
  change to a module would lose the tests the table chooses for it.
- **Running whatever it costs** is kept for the change's own tests and main's reds (Amendment 62.1). A third kind would take gates
  over the budget, which the task rules out.
- **A separate file with no declaration** is left out of all ten replayed gates.

## 4. The ruling, as amended

<a id="AD-034-R56-SEL-381"></a>Amendment 70.1, of AD-034-R56: `dispatch.gate.budget.must_run` may also name a test file that reads all of a project's source and compares it with no record, where any changed source file can break it. Its `record` says so, and its `when_changed` names the source it reads. Such a file should hold nothing else, because all of the file is charged. Its place in the order and the budget is that of every `must_run` file.

## 5. What follows from it

- **It is likely to run, not certain.** A change whose own test files nearly fill the budget can still leave it out. SEL-363's second gate had
  22.8 s left for it: enough at its usual cost of about 17 s, too little at the 52 s a recording under heavy load gives. The plan then names
  a declared check left out in `owed`, so main's whole run is due sooner.
- **One to five other files lose their place** in a gate that changes a module, a different set each time.

## 6. What to watch

**`gate_budget_escape` events that name `tests/test_no_unused_import_or_undefined_name_in_the_package.py`.** Before: 14, from one
fault. Expected: 0. One means a gate had no room for it: read the file's seconds in `state/reach_table.json.gz` first. Much above 20
means the table was drawn under load.
