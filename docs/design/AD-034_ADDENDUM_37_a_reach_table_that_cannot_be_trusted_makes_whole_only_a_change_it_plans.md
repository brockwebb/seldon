# AD-034 ADDENDUM 37: a reach table that cannot be trusted makes whole only a change it plans

**Date:** 2026-12-09. **Status:** Accepted. Decided in the task that builds it, SEL-209R2 (`cc_tasks/2026-12-09_SEL-209R2_a_reach_table_that_cannot_be_trusted_makes_whole_only_a_change_that_has_a_path_the_table_plans.md`,
re-filed by factory OODA-351 for SEL-209 and SEL-209R, from seldon DIAG-008), whose step 4 says "one AD-034
addendum ... amends R32 ... stating the ruling whole". The operator may override it afterwards.
**Amends:** AD-034-R32 (ADDENDUM 12, as amended by ADDENDUM 32's Amendment 32.3), as to when a reach table that cannot
be trusted makes the gate full, and what a plan reads from such a table when it does not.
**Reads, does not amend:** AD-034-R30 and R31 as amended by ADDENDUM 32 (what selects, what always runs); AD-034-R56
(ADDENDUM 34, the budget), whose "names a reach table" this amendment reads as a table the plan reads (section 3);
AD-034-R38 as amended by ADDENDUM 35 (SEL-208: the scheduled run comes due by the table's age), unchanged.
**Code:** `seldon/core/gate_plan.py` (`plan`: the table's reasons join only when a path reaches the table;
`record_payload`: `reach.untrusted`).
**Tests:** `tests/test_sel209_an_untrusted_table_makes_whole_only_a_change_it_plans.py`; one assertion of
`tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py` (the off-history table beside a forced path) is
restated to this ruling. **Evidence:** `docs/evidence/sel209/`.

## 1. Why (DIAG-008)

On 2026-12-09 the reach table (`state/reach_table.json.gz`, recorded on `38a53fb045`) passed `max_age_s`, and every
seldon merge gate ran the whole suite: 16 gates that day, 5,667 to 5,754 tests and 26 to 68 minutes each
(`docs/evidence/sel209/measure_2026-12-09_base.txt`, DIAG-008's `changed_paths.py` over the store). **7 of the 16 had
no changed path the table plans**: every path was a document, a task record or a test file, which the slices and R31
plan with no table (DIAG-008 named five of its nine: SEL-199, SEL-200, DIAG-003, DIAG-004, SEL-159).

The cause is one line's place. `gate_plan.plan` called `gate_reach.load` and did `reasons.extend(stale)` as soon as a
coverage map was declared, before it looked at any changed path. Amendment 32.3 says the same in words ("when the
named table is missing or unreadable ... is older than the branch's fork by more than `max_age_s`"), but ADDENDUM 32's
own section 5 states the intent narrower: "a table older than `max_age_s` makes every **code change** full again, as
before this addendum". Before ADDENDUM 32 a change of documents only was scoped by its slices. The rule was applied
wider than its ruling's stated intent.

## 2. Prior art

This repository's own record, which this addendum implements and adds no method to:

- **SEL-169's note, section 7 (b)** (`docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`):
  the full set is "the changes the record cannot reason about, which is Yoo and Harman's controlled-regression
  assumption made concrete", and "a table older than the code it describes" belongs in it. A path a slice names, or a
  test file, is not reasoned about by the record at all: the plan for it is the slice's declaration or the file
  itself. Yoo and Harman 2010 (`yoo2010rtsurvey`) and Gligoric 2015 (`gligoric2015phd`), held and read there, are
  not re-read: their safety argument is about the tests a modification traverses, and the record is what names them.
- **ADDENDUM 32, section 3's known misses**: the test of this change. Each miss the table's trust guards, and why it
  cannot arise for a change with no path the table plans:

| miss (ADDENDUM 32 section 3) | what guards it | can it arise for a change with no path the table plans? |
|---|---|---|
| other calls added on main since the table was recorded, into functions it already held | `max_age_s` | No. The miss is a function-grain selection (R30) missing a new caller. Such a change makes no function-grain selection: a slice-named path selects the slice's declared tests, and a test file selects itself (R31). |
| a function main gained after the table was recorded | the import-time widening (R30) | No: the widening is applied only to a code path the table plans. |
| code run from a copy under another name | `copies`; another list makes the table stale | No: a copied file is code no slice names, so it would be a path the table plans. |
| code a test reads as text | `source_readers` | No: the reader runs when the module it reads changes, which is a code path the table plans. |
| a test child that runs the primary checkout's seldon | SEL-172 and the copy mapping | No: concerns which code a test reaches; selection by declaration does not consult it. |
| a table recorded off the branch's history (it describes code the branch does not hold) | R32's off-history clause | No: what the table describes is read only for a path the table plans. |
| test order, shared state, flaky tests, `exec`/`eval`, concurrent changes | R38 and R39 | Unchanged, as for every scoped plan. |

  The argument holds for each row, so no new source was read (the task's prior-art line: "this task adds no method
  and reads no new source unless that argument fails").

## 3. Ruling, as amended

AD-034-R32 is amended (record `seldon:AD-034-R32`, an amend event). The amendment states the ruling whole, as it
reads now.

<a id="AD-034-R32-SEL-209R2"></a>Amendment 37.1, of AD-034-R32: The gate is full, and its record says why, when a changed path matches no slice and no reach table is named; when the change alters the gate's own configuration (`dispatch.gate_command` or `dispatch.gate`), a dependency lock or project file (`dispatch.gate.full_paths`) or any `conftest.py`; when it changes the named table itself or a path in the map's `forced` globs; and when a changed path would be planned from the named table (no slice names it, it is no test file, and none of the causes above made the plan full for it) and the table is missing or unreadable, was recorded on a commit outside the branch's history, is older than the branch's fork by more than `max_age_s`, or was recorded with a `copies` list other than the one declared. A plan none of whose changed paths would be planned from a table that cannot be trusted is planned as before ADDENDUM 32: by its slices and R31's changed and last-failed test files, without the test files the table does not hold and without the budget (AD-034-R56), each of which reads the table; and its plan and `gate_run` record carry the table, its recorded commit and every reason it was not trusted in `reach.untrusted`, which is a field and no reason for the tier.

  `reason` is the first cause found and `reasons` all of them, in the order they always stood: a request, the gate's
  configuration, the table's reasons, then each path's (`conftest`, `full_path`, `coverage_forced`, `unmatched`). A
  plan full by `conftest` or a forced path with no path that reaches the table names those only, and carries the
  table's state in `reach.untrusted`.

**What the budget does for such a plan, from the record, and the choice.** R56 costs each selected file by its unit
seconds in the table. With a missing or unreadable table there are none, and the code before this addendum already
applied no budget then (`table is not None`). With a stale table, the five slice-only plans of DIAG-008 and the two
after them would each have selected 28 or 29 test files costing 1,399.2 or 1,436.8 unit seconds in the stale table,
over the 1,000 s budget, so the budget would have bound and left about 400 s of the documents slice's declared tests
to R38's scheduled run (`docs/evidence/sel209/budget_check.txt`). **Chosen: no budget for a plan that does not read
the table.** The costs are the record's readings of a table this ruling has just said cannot be trusted; the plan is
otherwise the one before ADDENDUM 32, when a slice's declared tests were never trimmed; and an untrusted table is the
regime in which SEL-208's hold is waiting on R38's run, so the left-out files would wait on the very run that is
overdue. The cost is bounded: a slice-only plan runs its slices' tests whole, at most the 1,437 unit seconds above,
against 5,667 or more tests whole.

## 4. The replay (the experiment)

`docs/evidence/sel209/tools/replay_plans.py` made the plan again, with this tree's planner, for every `gate_run`
record of 2026-12-09 that names a table reason, from the record's own `fork` and `commit` in a scratch clone, with the
gate configuration of that commit; it also classes each changed path independently of `plan`, as DIAG-008's
`changed_paths.py` does.

| | predicted (DIAG-008; the task's step 1) | found, base rule | found, this rule |
|---|---|---|---|
| the nine gates of 03:41Z to 11:58Z | 5 scoped (SEL-199 `ca3f1870`, SEL-200 `1fdc95bb`, DIAG-003 `bdbef075`, DIAG-004 `398f9a95`, SEL-159 `23db13f7`), 4 full (SEL-201 `f577432d`, SEL-155 `6da00a59`, SEL-162 `9b2e3ae0` by the stale table; SEL-166 `21c38a01` by `conftest` as well) | 0 scoped, 9 full (`replay_base_rule.txt`) | **5 scoped, 4 full, the same five and four** (`replay_new_rule.txt`) |
| the seven later gates of 13:14Z to 18:02Z | not predicted | not replayed | 2 scoped (DIAG-008 `e51134eb`, SEL-207 `a49cef90`), 5 full; the independent classifier agrees on all seven (`replay_new_rule_later_gates.txt`) |

The replayed scoped plans select 28 or 29 test files of 336 to 338 (`scoped: documents, task_records`), where each
record ran the whole suite (2,137 to 3,564 s).

## 5. What this does not do

- It makes no change that has a path the table plans scoped under a table that cannot be trusted: that is R32, and
  test (b) and (c) hold it.
- It changes no `max_age_s`, forced set, slice, or the budget's value, and nothing of SEL-208's (the schedule, the
  hold, the passes).
- It changes what R56 reads only for a plan that reads no table; a plan under a trusted table is budgeted as
  ADDENDUM 34 rules (the control test).
