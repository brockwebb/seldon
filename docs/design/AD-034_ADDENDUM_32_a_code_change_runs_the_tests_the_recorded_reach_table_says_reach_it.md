# AD-034 ADDENDUM 32: a code change runs the tests the recorded reach table says reach it

**Date:** 2026-12-06. **Status:** Accepted. Decided in the task that builds it, SEL-171 (`290188d4`,
`cc_tasks/2026-12-06_SEL-171_the_merge_gate_selects_tests_for_a_code_change_from_the_recorded_reach_table_as_sel169s_note_sets_out.md`),
on the operator's words of 2026-12-06 13:06 and 13:13 EST quoted there ("design it in the industry accepted way", "with
appropriate systems engineering documentation and change control"). The operator may override it afterwards.
**Amends:** AD-034-R30 (what selects tests), AD-034-R31 (what always runs) and AD-034-R32 (what makes the gate full),
all of AD-034 ADDENDUM 12 (SEL-041), as SEL-169's note section 7 (a), (b), (d) and (e) and section 8 state them.
**Reads, does not amend:** AD-034-R38 and R39 (ADDENDUM 13: the whole suite on main on a schedule, and its red closing
merges), which remain where every test still runs.
**Code:** `seldon/core/gate_reach.py` (the table, its reader, staleness, a change's lines, the selection);
`seldon/core/gate_plan.py` (`load_gate_config`, `plan`, `record_payload`: the reach selection as one more plan kind).
**Tests:** `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`. **Evidence:** `docs/evidence/sel171/`
(the table, the seed check, the replay, the tools that made each).

## 1. Why

seldon built the second half of the field's pattern for test selection (declared slices for non-code paths, the
whole suite on main on a schedule, R29 to R40) and not the first: a record of what each test executes. So every code
change made the gate full (R32, "a path no slice names"). SEL-169 built that record by running the tests and measured
it on seldon's own suite (its note, `docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`,
prior-art verdict pass):

- the table at row format 2 selected every test file each of 22 real seeded faults broke, with 0 misses, where
  pytest-testmon 2.3.1 caught 13 of 22 (it never measures a child process, note section 4.1);
- over the 85 code changes merged in the 7 days to 2026-12-06, its best reading (C) left 6 plans full instead of 29
  and ran about 65% of the week's whole-suite test time.

R30 reserved `dispatch.gate.coverage_map` for exactly this, and named its condition: "seeded changes whose covering
test must be selected every time, under the project's own xdist and subprocess use". SEL-169 met it on the prototype;
SEL-171 met it again on the built planner (`docs/evidence/sel171/seed_check.md`: 22 of 22, 0 missed files).

## 2. Prior art

This addendum implements SEL-169's note and adds no method of its own. The note's section 2 holds the prior art, each
read at the page in a held copy in factory's library graph, with its library and internal receipts:

- Gligoric's dissertation (Ekstazi, `gligoric2015phd`): select by the dependencies each test recorded when it ran; its
  stated limit, "Ekstazi does not collect dependencies outside of a JVM process" (section 3.2.4), is this addendum's
  forced set for code no Python process runs.
- Wang, Pradel and Liu 2026 (NameRTS, `pyrts2026names`): in Python, eager imports make file-grain selection select
  nearly everything; select by function, and a module-level change by the names it binds ("global" nodes).
- Yoo and Harman (`yoo2010rtsurvey`): a safe technique selects every modification-traversing test, under the
  controlled-regression assumption; what that assumption cannot cover is forced.
- Memon et al. 2017 (TAP, `memon2017googletesting`) and Elbaum, Rothermel and Penix 2014 (`elbaum2014cirts`):
  selection before merge, everything after it; seldon's R38 and R39 already are the second half.
- Zhang 2014, Bell 2015, Gyori 2015, Luo 2014 and Ananthanarayanan 2019: the misses no dependency record removes (test
  order, flaky tests, concurrent changes), which section 3's table leaves to R38 and R39.

Microsoft's and Datadog's Test Impact Analysis pages ("previously failing tests, plus new tests"; "tracked files"
forcing every test) are leads the note lists as **requires verification**; R31's rule here rests on Elbaum 2014's
pre-submit selection of new and recently failed suites, which the note verified.

## 3. Rulings, as amended

AD-034-R30, R31 and R32 are amended (records `seldon:AD-034-R30`, `seldon:AD-034-R31` and `seldon:AD-034-R32`, an amend event each). Each amendment below states the ruling whole, as it reads now.

<a id="AD-034-R30-SEL-171"></a>Amendment 32.1, of AD-034-R30: Selection is declared first and measured second. A project declares slices in `dispatch.gate.slices`; where it also names a reach table in `dispatch.gate.coverage_map` (with `table`, `copies`, `forced`, `source_readers` and `max_age_s`, each required), a changed path no slice names is planned from the table: a changed line inside a function selects the test files that executed that function, and a function main gained after the table was recorded selects every test file that ran its module's import-time block; a changed line outside every function selects by the names its statement binds (the test files that executed a function loading one, in the same file or a file importing it, and the importers of a file whose module-level code loads one), or every test file that ran the module's import-time block when the statement has an import-time side effect, and in either case the cheapest of those test files as well; blank and comment lines select nothing; a test file declared in `source_readers` runs when a module it reads as text changes; and a path that is not code selects the test files whose process trees read it or listed a directory above it, and nothing when none did. The table is built by running the tests, one pytest process per test file with every Python descendant measured and the declared `copies` mapped back to the files they copy, and a map is accepted for a project only after its seed check passes with no miss under its own xdist and subprocess use. The selected set is the union.

  The method and grain are the note's section 7 (a). The recorder is SEL-169's (`docs/evidence/sel163/tools/reach_run.py`,
  row format 2, checkpointed per unit as CLAUDE.md section 15 requires, its kill-and-resume check in
  `docs/evidence/sel163/data/check_resume.txt`); `docs/evidence/sel171/tools/make_table.py` writes its checkpoint in the
  planner's format. A record names the selection kind (`selection: reach`), the table and its commit, what each path
  selected and by which rule, and the functions it widened for. **Keeping the table current** (note section 7 (e)): the
  table is re-recorded whole on main at R38's schedule, so no consumer pays for a second whole run; until that
  re-record is part of the scheduled run (section 5), it is re-recorded by the recipe in `docs/evidence/sel171/README.md`,
  and `max_age_s` makes every plan full once it is older than that.

<a id="AD-034-R31-SEL-171"></a>Amendment 32.2, of AD-034-R31: A scoped gate always runs the test files the branch added or changed, the test files that failed in the project's last recorded gate, and, where a reach table is named, every test file under the table's test roots that the table does not hold, whatever the slices and the table say.

  A test the table does not hold has no record yet, so nothing can say what it reaches: it runs until the table is
  re-recorded with it (Elbaum 2014's pre-submit rule for new suites; note section 7 (a)).

<a id="AD-034-R32-SEL-171"></a>Amendment 32.3, of AD-034-R32: The gate is full, and its record says why, when a changed path matches no slice and no reach table is named; when the change alters the gate's own configuration (`dispatch.gate_command` or `dispatch.gate`), a dependency lock or project file (`dispatch.gate.full_paths`) or any `conftest.py`; when it changes the named table itself or a path in the map's `forced` globs; and when the named table is missing or unreadable, was recorded on a commit outside the branch's history, is older than the branch's fork by more than `max_age_s`, or was recorded with a `copies` list other than the one declared.

  `reason` is the first cause found and `reasons` all of them (`coverage_forced: <path>`, `coverage_map_missing`,
  `coverage_map_unreadable`, `coverage_map_stale: ...`). This is the note's section 7 (b): the set is the changes the
  record cannot reason about, each named, and "any path no slice names" leaves it where a table is named, since
  measured reads replace it (it caused 23 of reading A's 29 full plans). The `forced` set holds the recorder and its
  configuration (a changed instrument makes the table stale) and code no Python process runs, which neither coverage
  nor the read hook can record. A new kind of input joins the set when a seed shows a miss.

**Known misses, and what covers each** (note section 7 (d), as built):

| miss | what covers it |
|---|---|
| a test child that runs the primary checkout's seldon, not the tree under test (51 files) | SEL-172 makes every child import the tree under test; until then the recorder maps those lines to the files they copy, and R38 covers main |
| code a test reads as text (`inspect.getsource`, 10 files) | `source_readers`; a test of this addendum fails when a test file reading source is not listed |
| code run from a copy under another name | `copies`, a named list a new copy must join; a table recorded with another list is stale |
| a function main gained after the table was recorded, reached through callers changed since | every test file that ran its module's import-time block (R30); a whole re-record clears it |
| other calls added on main since the table was recorded, into functions it already held | `max_age_s`, and R38's whole suite on main |
| test order and shared state (Zhang 2014, Bell 2015, Gyori 2015); flaky tests (Luo 2014); `exec`/`eval` of built strings and calls back from library code (NameRTS) | R38's whole suite on main |
| concurrent changes merged one after another (Ananthanarayanan 2019) | R38 and R39 |

## 4. What each project does

- **seldon** names its table (`docs/evidence/sel171/reach_table.json.gz`, recorded on 5c86077), its one copy, its
  forced set and its ten source readers in `seldon.yaml`, switched on after the seed check passed on the built planner.
- **factory, squiddy, hazbrief-mcp** keep `none` and today's plans until each runs its own seed check (note section 8;
  SEL-171's RESULT gives each the steps). No consumer inherits seldon's verdict.

## 5. What this does not do

- It builds no merge-time budget: nothing here lets a selected test be skipped (note section 7 (c); a separate
  decision for the operator).
- It changes no test and no test's structure.
- It does not yet make R38's scheduled run re-record the table; that is a follow-up task, named in SEL-171's RESULT.
  Until it is built, a table older than `max_age_s` makes every code change full again, as before this addendum.
