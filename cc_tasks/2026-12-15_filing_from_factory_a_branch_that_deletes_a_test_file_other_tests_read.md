# Filing from factory: a branch that deletes a test file other tests read or import plans no tests, so a scoped gate passes a change that turns main red

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-15. **Author:** factory FAC-463 (the return of seldon SEL-259, item 2: "A reader that must run when a test file is removed is not covered; say so in a filing if factory has one").
Governing: seldon AD-034-R31 (a scoped gate runs the test files the branch added or changed; a deleted file selects nothing), AD-034-R30 to R32 as amended by SEL-259 (`coverage_map.source_readers` is read for an added or changed test file), AD-034-R56 as amended by SEL-260 (`must_run` keeps only files the selection already holds), AD-034-R39 (a red scheduled gate closes merges).

**Failure class:** test:factory:tests/test_factory_code_selection_coverage_map.py | seen before: 0 (latent; read from the plan, not yet seen on main) | cause: `seldon/core/gate_plan.py` `plan()` selects nothing for a deleted path (R31), and SEL-259's `source_readers_of` is asked only for a test file that exists on disk, so a branch that deletes a test file another test reads or imports runs no test at all, and the readers that fail on its absence first run at the scheduled gate (record: factory `docs/evidence/fac463/plan_deleted_test_with_seldon_main.txt`, seldon main `6fb1f0c1`, factory `1cf62c2c`) | change: none in factory; factory has no declaration that reaches it | sfv: none (a deterministic rule in seldon's code)

This reports what factory read. It names no fix and does not design seldon's change.

## 1. What factory read

- Factory has two test files that fail when another test file is removed:
  - `tests/test_factory_code_selection_coverage_map.py`
    `test_every_source_reader_names_a_test_file_and_code_that_exist` fails when a `source_readers` key names a test
    file that no longer exists, or a glob matches no tracked file. Factory's `source_readers` names 32 test files as
    keys and `tests/test_fac96_protected_and_governed_paths.py` inside `tests/test_fac119.py`'s globs.
  - `tests/test_fac119.py` imports `test_fac96_protected_and_governed_paths` (line 32), so its collection fails when
    that file is removed.
- Factory's probe `docs/evidence/fac463/tools/plan_deleted_test.py` (a copy of FAC-445's `plan_added_test.py` that
  deletes `tests/test_fac96_protected_and_governed_paths.py` on a branch instead of adding a file) planned with seldon
  main `6fb1f0c1` (SEL-259 merged): `files_selected: 0`, `tests: []`, reason `declared_none: every changed path
  matched a slice declared tests: none`. Neither reader is planned.
- FAC-445's added-file probe, on the same seldon, plans 3 files (`scoped: reach`, both readers `by:
  ["source_reader"]`), as SEL-259's RESULT says (`docs/evidence/fac463/plan_with_seldon_main.txt`).
- `must_run` (SEL-260) cannot carry it: `gate_budget._must_run` never adds a file the selection does not hold.

## 2. What factory does meanwhile

Nothing in code; no factory declaration reaches a deleted path. A branch that deletes a test file also edits
`seldon.yaml` when the file is a `source_readers` key, and a change to the gate block gates in full
(`gate_config_changed`, seldon `seldon/core/gate_plan.py:1079-1084`),
which covers the key case but not the glob case (`tests/test_fac119.py`'s glob over test_fac96) nor an import.

## 3. What factory would want answered

Whether a deleted test file should select the `source_readers` entries whose globs named it (the readers are known
from the declaration alone, as SEL-259 reads them for an added file), and whether a test that imports the deleted
module, which the reach table cannot see, should be reached some other way.
