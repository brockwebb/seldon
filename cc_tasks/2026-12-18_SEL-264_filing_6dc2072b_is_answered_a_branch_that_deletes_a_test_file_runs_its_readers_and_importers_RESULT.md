# RESULT: SEL-264, filing 6dc2072b is answered: a branch that deletes a test file runs the declared source readers that named it and the test files that import it

**The decision.** `gate_plan.plan` now handles a changed path that matches `test_globs` and is not on disk (a
committed or uncommitted deletion) in `gate_plan._deleted_tests`. It selects two kinds of file:

- **Readers:** every `coverage_map.source_readers` entry whose globs name the deleted path. This uses SEL-259's
  matcher, reads the declaration alone and never sends the path to the table.
- **Importers:** every test file that imports the deleted module, directly or through other modules under the test
  roots. Import statements are read with `ast` (`gate_reach.importers_of`) and closed transitively.

Only files on disk are selected. The plan records them in three places: `deleted_tests[<path>] = {readers, importers,
unparsed}`, a new always-run list `always.deleted_tests` (which the budget keeps, R56), and, with a coverage map,
`reach.paths[<path>] = {by: [source_reader, imports], tests: n}`. The reason reads `scoped: ..., deleted_tests`.

There are two fail-safes:
- A file that cannot be parsed is taken as an importer and run. This is narrower than R32's full gate, and the
  decision says why.
- A `conftest.py` the walk reaches makes the plan full (`conftest_imports_deleted`).

A deletion that nothing reads or imports still plans `declared_none`.

This implements:
- Bazel's `data`/`deps` rule, with removal counted as a change.
- Static class-level regression test selection (Legunsen et al., FSE 2016), at module level: the transitive reverse
  import closure.

It departs from Ekstazi's dynamic file dependencies (ISSTA 2015), because the recorder omits test files from
measurement. Decision: `docs/evidence/deleted_test_file_readers/decision.md`. AD-034-R31 amended (pending record
`docs/decisions/register/pending/00001_884d25fa4474a1d2_seldon-ad-034-r31_amend.yaml`, decided by `cc:faa22b0d`, the
note as receipt).

**Failure class:** test:factory:tests/test_factory_code_selection_coverage_map.py | seen before: 0 (latent; read from the plan, not yet seen on main) | cause: `plan()` set `hit = True` for a deleted test path and did nothing else with it (only `if (tree / p).is_file()` selected or asked `source_readers_of`), and the reach table cannot see a test importing a test, so a branch deleting a test file planned none of its readers or importers (reproduced red: docs/evidence/deleted_test_file_readers/red.txt, 10 failed 1 passed at 3cb7cbd1) | change: removes the cause

Recall used: seldon:2026-12-15_SEL-259_filing_7d2348b1_is_answered_a_source_reader_of_test_files_is_selected_when_a_test_file_changes_RESULT, seldon:AD-034-R31, seldon:AD-034-R56, seldon:LESSON-004

## What changed

- **`seldon/core/gate_plan.py`**:
  - `plan()` collects the deleted test paths and passes them to the new `_deleted_tests`.
  - New constant `DELETED_TESTS`.
  - The scoped reason names `deleted_tests` when it selected anything.
- **`seldon/core/gate_reach.py`**: three new functions.
  - `import_names(path)`: every dotted suffix of the path, so `tests/test_b.py` gives `tests.test_b` and `test_b`.
  - `imported_modules(text, path)`: an `ast` read. It covers `import`, `from` (with `M.a` for a name that may be a
    submodule), relative imports and imports inside functions.
  - `importers_of(tree, path, candidates, cache)`.

  The first was named `module_names` until a planner-adjacent run caught that it shadowed the existing
  `gate_reach.module_names` used by `select_code`. It was renamed before the first commit.
- **`seldon/core/gate_budget.py`**: `apply` marks `deleted_tests` files as always-run, as it marks `changed_tests`.
  This file is outside the task's Touches. Step 2's budget assertion needs it.
- **`seldon/commands/gate.py`**: `seldon gate plan` prints the `deleted_tests` always-run line (outside Touches; a
  display line).
- **`tests/test_a_deleted_test_file_runs_its_readers_and_importers.py`** (new, 11 tests):
  - a declared reader, by path and by glob;
  - each import form (`import test_b`, `from test_b import X`, `from tests.test_b import X`,
    `from tests import test_b`, `from . import test_b`, an import inside a function);
  - comment, string, longer-name and other-package look-alikes are not imports;
  - the no-coverage-map path;
  - a reader or importer the branch also deleted is not selected;
  - an uncommitted deletion;
  - nobody reads or imports it, so the plan stays `declared_none`;
  - an unparsed file is selected;
  - a transitive importer, through a helper and through another test;
  - a conftest importer makes the plan full;
  - under a binding budget the files are always run and nothing is left out.
- **`tests/test_a_source_reader_of_test_files_runs_when_a_test_file_changes.py`**: SEL-259's
  `test_a_deleted_test_file_selects_nothing_new` pinned the old R31 rule. It is now
  `test_a_deleted_test_file_selects_the_reader_whose_globs_named_it`.
- **`docs/evidence/deleted_test_file_readers/`**:
  - `decision.md`;
  - `red.txt`;
  - `green.txt`;
  - `probe_before_after.txt` and `tools/probe.py` (step 5, in seldon terms);
  - `factory_probe.txt` (factory's own probe, before and after);
  - `seldon_importers.txt` and `tools/seldon_importers.py` (the measurement on seldon's tree).

## Verification

- Acceptance: `python -m pytest tests/test_a_deleted_test_file_runs_its_readers_and_importers.py -q -p no:cacheprovider`:
  11 passed. With SEL-259's file: 19 passed (`green.txt`).
- Acceptance: `test -f docs/evidence/deleted_test_file_readers/decision.md` passes.
- Red: the final test file against seldon at `3cb7cbd1` gives 10 failed and 1 passed (`red.txt`). The pass is the
  "nobody reads or imports it" case, which pins unchanged behaviour.
- Every test file that imports `gate_plan`, `gate_budget` or `gate_reach`, or drives `seldon gate plan` (30 files),
  plus the new file, run with Neo4j and `-n 8`: 439 passed.
- Step 5, the seldon-terms probe: before, 0 files and `declared_none`. After, 2 files (`tests/test_coverage_map.py`,
  `tests/test_fac119.py`) and `scoped: reach, deleted_tests`.
- Seldon's own tree: 49 of its 390 test files are imported by another test file (`tests/test_dispatch.py` by 24).
  Before this change, a branch deleting any of them planned none of the importers. Cost: 0.75 to 0.97 s to parse the
  403 files under `tests/`, and about 5 ms per deleted file for the walk. It is paid only by a plan that holds a
  deletion.

## For factory

What a deletion of a test file now selects at seldon's scoped gate, once this merges:

- every `coverage_map.source_readers` entry whose globs match the deleted path (key or glob form), where the reader
  is still on disk;
- every test file under the reach table's test roots that imports the deleted module. This covers the direct form
  (`import test_fac96_...`, `from tests.test_fac96_... import x`, relative imports) and the indirect form, through
  another test or helper module.
- These files are always run (`always.deleted_tests`), under a binding budget too.

Factory's own probe (`docs/evidence/fac463/tools/plan_deleted_test.py`) on factory `06fcd11e`, recorded in seldon's
`docs/evidence/deleted_test_file_readers/factory_probe.txt`:

- **Before:** 2 files, `scoped: changed tests`. They are 2 test files your table does not hold yet; no reader and no
  importer is planned.
- **After:** 7 files, `scoped: reach, deleted_tests`.
  - Readers: `test_fac119.py`, `test_fac127.py` and `test_factory_code_selection_coverage_map.py`.
  - Importers: `test_fac119.py`, plus `test_fac152.py` and `test_fac177.py`, which import `test_fac119` and so the
    deleted file through it. The filing did not name those two; they would fail to collect too.

What it does not select:

- a module named only at run time (`importlib.import_module`, `__import__`, `runpy` on a built path);
- a test that reads the deleted file as text without a `source_readers` entry naming it;
- importers outside the table's test roots;
- a reader or importer the same branch deleted.

A deletion that nothing reads or imports stays scoped and selects nothing. A test file that cannot be parsed is
selected whenever any test file is deleted. A `conftest.py` that imports the deleted module makes the gate full.

Factory needs no change; its current declarations are read as written.

## Spend

`seldon dispatch part-complete --part A`: 135,512 tokens and 955 s wall at the Part boundary, against an estimate of
0.6M tokens. Network: none. The factory probe made a temporary shared clone of factory and wrote nothing in factory.
