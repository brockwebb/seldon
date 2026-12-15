# RESULT: SEL-259, filing 7d2348b1 is answered: a coverage-map source reader of test files is selected when a test file it names is added or changed

**The decision.** `gate_plan.plan` now matches each test file the branch added or changed against every
`coverage_map.source_readers` glob. Each reader whose globs name the file is selected. The plan records it under
`reach.paths[<test file>] = {"by": ["source_reader"], "tests": n}`, and the reason reads `scoped: reach`.

The rule has these limits:
- The readers come from the declaration alone. The test file is never sent to the reach table.
- Only readers whose globs match are added, so a changed test file never widens the plan to the whole suite.
- A deleted test file selects nothing new, as R31 already holds.
- `select_code` selects the same readers for a code path as before. It now calls the same matcher,
  `gate_reach.source_readers_of`.

This implements Bazel's `data` rule (a test reruns when any runtime input changes, test files included) and Ekstazi's
file dependencies (Gligoric, Eloussi and Marinov, ISSTA 2015). It keeps one deliberate departure: `.py` reads are
declared, not measured. Decision: `docs/evidence/source_reader_of_test_files/decision.md`. Code commit `dd124a54`.

Returned to factory as FAC-463 (`ea80de86`,
`factory/cc_tasks/2026-12-15_FAC-463_filing_7d2348b1_is_answered_a_coverage_map_source_reader_of_test_files.md`).
Filing 7d2348b1 closes when this task merges.

**The same miss in seldon itself.** SEL-171's declaration check reads every `tests/test_*.py` as text and had no entry.
SEL-258's `getsource` test was undeclared, so main was red on that check
(`docs/evidence/source_reader_of_test_files/declaration_check_on_main.txt`, read at `9e630b23`). SEL-260
(`6f88f815`) declared SEL-258's reader on main after this branch forked (ADDENDUM 01). On main, this branch now:
- declares the check's own reader over `tests/test_*.py`, after main's SEL-258 entry;
- widens the check's dead-glob test to `tests/`.

SEL-260's `must_run` entry for the check (`when_changed: ["tests/**/test_*.py"]`) adds only files the selection
already holds; this change is what puts the check in the selection when a test file changes.

This is the third such miss after SEL-252 and SEL-254. From now on the check runs at the gate of the branch that adds
the reader. This branch changes `seldon.yaml`'s gate block, so its own gate is full.

**Failure class:** test:factory:tests/test_factory_code_selection_coverage_map.py | seen before: 2 (factory:FAC-445) | cause: `plan()` set `hit = True` for a path matching `test_globs` and added it as a changed test only, so it never reached `gate_reach.select_code`, the one place `source_readers` was read; a reader declared over `tests/*.py` was never selected when a test file changed (reproduced red: docs/evidence/source_reader_of_test_files/red.txt) (record: seldon/core/gate_plan.py:1126 and seldon/core/gate_reach.py:574 on main 9e630b23) | change: removes the cause

Recall used: seldon:AD-034-R30, seldon:AD-034-R31, seldon:2026-12-15_SEL-258_filing_6321c318_is_answered_a_return_is_not_sequenced_after_a_task_whose_premise_waits_for_a_later_date_RESULT, seldon:LESSON-004

## What changed

- **`seldon/core/gate_reach.py`**: new `source_readers_of(path, cmap)`. `select_code` uses it in place of its inline
  loop, with the same result.
- **`seldon/core/gate_plan.py`** `plan()`: when a changed test file exists on disk and a coverage map is declared, its
  matching readers join the reach selection and are recorded `by: ["source_reader"]`.
- **`tests/test_a_source_reader_of_test_files_runs_when_a_test_file_changes.py`**: 8 tests.
  - An added test file plans itself and the reader.
  - A changed test file does the same.
  - A deleted test file selects nothing.
  - A reader whose globs do not match is not selected.
  - A code change selects its readers as before.
  - Three changes that touch no test-file glob (a slice, code, code with a reader) plan exactly as without the entry.
- **`seldon.yaml`**: one `source_readers` entry, SEL-171's check over `tests/test_*.py` (SEL-258's reader is
  main's, from SEL-260; the cherry-pick's `seldon.yaml` conflict was resolved by ADDENDUM 01's rule: main's side
  whole, plus this line).
- **`tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`**:
  - The dead-glob assertion now accepts globs over `tests/` as well as `seldon/`.
  - It pins the check's own entry.
- **`docs/evidence/source_reader_of_test_files/`**:
  - `red.txt`: 2 failed, 6 passed on main's code.
  - `green.txt`: 8 passed.
  - `declaration_check_on_main.txt`
  - `factory_probe.txt`
  - `decision.md`

The task's Touches did not name `seldon.yaml` or the SEL-171 test. They were changed because main is red on that check
and this branch's gate selects it.

## Verification

- `/opt/anaconda3/bin/python -m pytest tests/test_a_source_reader_of_test_files_runs_when_a_test_file_changes.py -q`:
  8 passed.
- Every test file that exercises the planner (28 files, `grep -l "gate_plan\b\|GP.plan("`), run against Neo4j with
  `-n 6`: 409 passed. The SEL-171 reach tests and SEL-258's file are among them.
- Factory's own probe, `factory/docs/evidence/main_red_rehit_test/tools/plan_added_test.py` on factory `1716c9e5`
  (`factory_probe.txt`):
  - seldon from main: 1 file, `scoped: changed tests`, and the coverage-map test is not planned.
  - this branch: 3 files (the added test, `tests/test_factory_code_selection_coverage_map.py` and
    `tests/test_fac127.py`), `scoped: reach`.
- Acceptance: `test -f docs/evidence/source_reader_of_test_files/decision.md` passes.

## ADDENDUM 01 (second session, 2026-12-15)

- The first session's branch `worktree-dynamic-munching-tiger` stopped at `rebase_conflict` in `seldon.yaml`. This
  session cherry-picked `dd124a54` (now `08a0e2d7`) and `8fe89b1e` (now `07e0c360`) onto main `b28b1d76`. The work
  was not redone, and the return was not re-filed: FAC-463 `ea80de86` stands.
- The only conflict was `seldon.yaml`. It was resolved by the addendum's rule: main's side kept whole, plus this
  task's `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py: [tests/test_*.py]` line and its comment,
  after main's SEL-258 entry. The SEL-258 key appears once. No other file conflicted.
- On the rebased tree, the new test, the SEL-171 reach tests and SEL-260's `must_run` tests
  (`test_a_budgeted_gate_runs_the_checks_of_records_its_change_must_update.py`, `test_gate_record_rule.py`):
  78 passed (`docs/evidence/source_reader_of_test_files/green.txt`). Acceptance's pytest line: 8 passed.

## Not done

- Factory is unchanged: its `seldon.yaml` and its coverage-map entries and comment were not touched.

## For factory

0. Before acting on this, check that the code is merged:
   `grep -q "def source_readers_of" ../seldon/seldon/core/gate_reach.py`. That checks a function name, never a commit
   sha, because the dispatcher rebases.
1. Filing 7d2348b1's question: a `source_readers` entry is now read for a changed path that is itself a test file.
   Factory's declaration of `tests/test_factory_code_selection_coverage_map.py: ["tests/*.py"]` (FAC-445) and of
   `tests/test_fac127.py` stand as written, and no other form is needed.
   - A branch that adds or changes a `tests/*.py` file now plans both readers.
   - The plan records them under `reach.paths[<test file>].by == ["source_reader"]`, with the reason `scoped: reach`.
   - On factory `1716c9e5`, `plan_added_test.py` with this seldon plans 3 files where it planned 1.
2. A deleted test file selects no reader, as R31 already holds. A reader that must run when a test file is removed is
   not covered; say so in a filing if factory has one.
3. The comment on factory's entry that records the gap is factory's to remove, after its release pin includes this
   change. Until factory's pinned seldon holds `source_readers_of`, factory's gates still plan as before.
