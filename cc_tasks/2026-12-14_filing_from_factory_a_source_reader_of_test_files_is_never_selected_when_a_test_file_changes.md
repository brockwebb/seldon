# Filing from factory: a coverage-map source reader of test files is never selected when a test file changes, because the planner takes a test-glob path as a changed test and asks source_readers only for code paths

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-14. **Author:** factory FAC-445 (factory's main red on `tests/test_factory_code_selection_coverage_map.py`, diagnosed by DIAG-028).
Governing: seldon AD-034-R30 to R32 as amended (the reach table and `coverage_map.source_readers`), AD-034-R31 (a scoped gate always runs the test files the branch added or changed), AD-034-R39 (a red scheduled gate closes merges).

This reports what factory read. It names no fix and does not design seldon's change.

## 1. What factory read

- factory's `tests/test_factory_code_selection_coverage_map.py` reads every `tests/test_*.py` as text and fails when one calls `inspect.getsource(` and is not under `dispatch.gate.coverage_map.source_readers`. FAC-436 added such a file; its gate was scoped ("scoped: lane, reach") and did not run the coverage-map test; factory's main went red at the scheduled gate of 2026-12-14T01:14Z (`gate_run` 3b839129, Issue `main_red`), and the release trial of slot 2026-12-14T00:00Z failed on it, so factory stays pinned to `2001114d`.
- FAC-445 removed the `getsource` call and declared `tests/test_factory_code_selection_coverage_map.py: ["tests/*.py"]` under `source_readers`. factory's `tests/test_fac127.py` already declares `"tests/*.py"` the same way.
- `seldon/core/gate_plan.py` `plan()`, the loop over changed paths (line 1119 in the checkout and in releases `2001114d` and `e9e35391`): a path matching `test_globs` sets `hit = True` and is added as a changed test; only a path with `hit` still false reaches `gate_reach.select_code`, the one place `source_readers` is read (`gate_reach.py` line 574). So an entry whose globs name test files never selects its reader when a test file is added or changed.
- Measured with seldon's own `gate_plan.plan` in a clone (factory `docs/evidence/main_red_rehit_test/plan.txt`): a change that adds `tests/test_fac445_scratch_added_file.py` plans the same 29 files, reason "scoped: changed tests", with and without the entry; the coverage-map test is not among them.

## 2. What would answer it

Whether a `source_readers` entry is read for a changed path that is itself a test file (so a reader of test files runs when one changes), or whether seldon holds that such a reader is declared some other way, and which. Seldon decides.

## 3. How factory will know it is answered

`gate_plan.plan` on a change that adds one `tests/test_*.py` file to factory selects `tests/test_factory_code_selection_coverage_map.py` (factory's `docs/evidence/main_red_rehit_test/tools/plan_added_test.py` prints the plan), or seldon's answer says in its RESULT how factory should declare it instead.
