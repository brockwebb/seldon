# SEL-264 decision: a deleted test file runs its declared readers and the test files that import it

**Answers:** filing 6dc2072b (factory FAC-463, from SEL-259's return). **Task:**
`cc_tasks/2026-12-18_SEL-264_filing_6dc2072b_is_answered_a_branch_that_deletes_a_test_file_runs_its_readers_and_importers.md`.
**Governing:** AD-034-R31 (amended here), R30 to R32 as amended by SEL-259, R56 as amended by SEL-260, R39.

## Cause, confirmed on main (`3cb7cbd1`)

`seldon/core/gate_plan.py` `plan()`, the loop over changed paths: a path matching `test_globs` set `hit = True`, and
only `if (tree / p).is_file()` did anything with it (R31's changed test, then SEL-259's `source_readers_of`). A deleted
path fell through with `hit` true, so it reached neither the table nor `unmatched`: the plan selected nothing for it.
The reach table cannot see one test importing another either, since the recorder omits test files from measurement
(`gate_reach._rc_text`, the `omit` list). `probe_before_after.txt` "before" reproduces factory's probe in seldon terms:
`files_selected: 0`, `declared_none`, with both the glob reader and the importer of the deleted file unplanned.
`red.txt`: the new test file against seldon at `3cb7cbd1`, 10 failed and 1 passed (the "nobody reads or imports it"
case, which pins behaviour that must not change).

## Decision

For each changed path that matches `test_globs` and is not on disk (committed or uncommitted deletion),
`gate_plan._deleted_tests` selects:

1. **Its declared readers.** Every `coverage_map.source_readers` entry whose globs match the deleted path, by SEL-259's
   matcher `gate_reach.source_readers_of`, from the declaration alone. The path is never sent to the table, and the
   rule holds even when the table is untrusted, as SEL-259's rule for an added file does.
2. **Its importers, transitively.** The test files whose import statements name the deleted module, directly or
   through other modules (`gate_reach.importers_of`, closed over the import graph). The module names of
   `tests/test_b.py` are every suffix of its dotted path (`tests.test_b`, `test_b`), so `import test_b`,
   `from test_b import x`, `from tests.test_b import x`, `from tests import test_b`, `from . import test_b` and an
   import inside a function body all count. Imports are read with `ast`, so a name in a comment or a string, a longer
   name (`test_bx`) or the same name in another package (`from other import test_b`) does not count.
   The graph's nodes are the Python files on disk under the table's test roots (helpers included, so a test that
   imports `tests/helpers.py`, which imports the deleted file, is reached), or the `test_globs` files where the
   project names no coverage map. Only test files are selected.
3. **Nothing else.** A reader or importer the branch also deleted is not on disk and is not selected. A deletion that
   nothing reads or imports selects nothing, and a branch whose only change is such a deletion still plans
   `declared_none`. No deletion makes the gate full by itself (the task's "What not to do").

The selected files go into a new always-run list, `always.deleted_tests`. The budget (`gate_budget.apply`, R56) keeps
it as it keeps `changed_tests`, marking each file `deleted_tests`. The plan records `deleted_tests[<path>] =
{readers, importers, unparsed}`. With a coverage map it also records `reach.paths[<path>] = {by: [source_reader,
imports, unparsed], tests: n}` when anything was found. The reason reads `scoped: ..., deleted_tests`.

### Fail-safes (R32: what the planner cannot see does not pass unseen)

- **A file that cannot be parsed** (syntax error, undecodable bytes, null byte, unreadable) is taken as importing the
  deleted module. If it is a test file it is selected, recorded under `unparsed`, and the walk continues to what
  imports it. This departs from R32's "make the plan full" on purpose. The planner is blind about one file's imports,
  and running that file settles the one question it cannot answer: whether that file fails without the deleted
  module. A full gate would run hundreds of files to learn nothing more. A test file that cannot be parsed is already
  red at collection, so selecting it costs one collection. On seldon's tree no file is unparsed
  (`seldon_importers.txt`).
- **A `conftest.py` reached by the walk** makes the plan full, with `conftest_imports_deleted: <conftest> imports
  <path>`. A conftest that fails to import fails every test under it. That is R32's existing rule for a conftest
  (a changed `conftest.py` makes the gate full), applied to a conftest whose import the branch broke.

### What it does not see (stated, not hidden)

- A module named only at run time (`importlib.import_module("test_b")`, `__import__`, a path built from strings and
  read with `runpy`). A static read cannot see these, and neither can the table. A test that reads the deleted file
  as text is covered only by a `source_readers` entry that names it, which SEL-171's declaration check requires for
  `getsource` and `read_text` readers.
- Files outside the table's test roots (or outside `test_globs` with no table) that import a test module. Code under
  `seldon/` does not import test modules.

## Prior art and which part this implements

- **Bazel** reruns a test target when a file in its `data` or `deps` changes or is removed. The `source_readers`
  rule is Bazel's `data` rule with removal counted as a change: SEL-259 implemented change, and this implements
  removal. Implemented as written.
- **Ekstazi** (Gligoric, Eloussi and Marinov, "Practical regression test selection with dynamic file dependencies",
  ISSTA 2015) tracks every file a test reads and selects the test when one of them changes or disappears. Seldon's
  table records `.py` imports of code but omits test files from measurement, so the dynamic route cannot see a test
  importing a test. **Departure:** the dependency is read statically instead (next item), and the table is left as
  it is. The task forbids sending a deleted path to the table, which has no row for it.
- **Static class-level regression test selection** (Legunsen, Hariri, Shi, Lu, Zhang and Marinov, "An extensive study
  of static regression test selection in modern software evolution", FSE 2016). They found that static dependency
  selection at class level, from the import graph, is safe in nearly every case they measured, and cheaper than
  dynamic selection. **Implemented** at module level, Python's unit of import: the transitive closure of the reverse
  import graph from the deleted module, over the test roots, as their class-level technique takes the transitive
  closure of the reverse dependency graph from a changed class. **Departure:** the graph is built only when a test
  file is deleted and only over the test roots. Code-to-test dependencies stay with the measured table (R30), which
  is already dynamic and finer-grained. Like their tool, it misses reflection (`importlib`), as stated above.

## Measured on seldon's own tree (`seldon_importers.txt`)

There are 403 Python files under `tests/` and 390 test files. 49 test files are imported by at least one other test
file: `tests/test_dispatch.py` by 24, `tests/test_sel008_cross_project_waits_and_block_reason.py` by 15 and
`tests/test_prior_art.py` by 10. Before this change, a branch deleting any of the 49 planned none of their importers.
Parsing every file once takes about 0.75 to 0.97 s (two runs), and the transitive walk for one deleted file about 5 ms. The parse is paid only
by a plan that holds a deleted test file.

## AD-034-R31

The statement's always-run set grows. The comment it carried in code ("one it deleted needs nothing run") was the rule
this changes. Amended with `seldon decision amend seldon:AD-034-R31`, with this note as the receipt.

## Factory's question (filing section 3)

- *Should a deleted test file select the `source_readers` entries whose globs named it?* Yes. Factory's
  `tests/test_factory_code_selection_coverage_map.py` (declared over `tests/*.py`) and `tests/test_fac119.py` (whose
  glob names `test_fac96_*`) are both selected by the deletion of `test_fac96_protected_and_governed_paths.py`.
- *Should a test that imports the deleted module be reached some other way?* Yes, by the static import read.
  `tests/test_fac119.py` (line 32, `test_fac96_protected_and_governed_paths`) is selected as an importer whether or
  not a reader entry names it. `probe_before_after.txt` "after": 2 files, `scoped: reach, deleted_tests`.

### Factory's own probe (`factory_probe.txt`)

Factory's `docs/evidence/fac463/tools/plan_deleted_test.py` was run on factory `06fcd11e`. It works in a temporary
shared clone and changes nothing in factory.

- **seldon `3cb7cbd1` (before):** 2 files, `scoped: changed tests`. Both are test files the table does not hold yet
  (`not_in_table`), and factory's tree has moved since the filing's `declared_none`. No reader and no importer of the
  deleted file is planned.
- **this branch (after):** 7 files, `scoped: reach, deleted_tests`.
  - Readers: `test_fac119.py`, `test_fac127.py` and `test_factory_code_selection_coverage_map.py`.
  - Importers: `test_fac119.py`, plus `test_fac152.py` and `test_fac177.py`. Those two import `test_fac119` (their
    line 35 and line 32), so they import the deleted file only through it.

The filing named only the direct importer. The two transitive importers would also fail to collect, so the transitive
closure taken from Legunsen et al. is what makes the answer complete.
