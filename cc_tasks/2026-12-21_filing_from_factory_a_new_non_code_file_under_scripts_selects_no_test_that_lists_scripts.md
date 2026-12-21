# Filing from factory: a new non-code file directly under scripts/ selects no test that lists scripts/, and a declared source reader cannot reach it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-21. **Author:** factory FAC-513 (a dispatched build task), from its Part A probe.
Governing: seldon `seldon/core/gate_reach.py` (`Table.readers`, the `lists` rule at the recorder comment "Directories a `lists` row never names besides the test roots: the root and `scripts`", `source_readers_of`) and `seldon/core/gate_plan.py` `plan` (a path that is neither code nor a test file is planned by `table.readers(p)` alone), at seldon `54662dfc`.

**Failure class:** scripts_listing_unseen_for_non_code | seen before: first | cause: the recorder never records a listing of `scripts`, and `plan` asks `source_readers_of` only for a code path (through `select_code`) or a changed test file, so a new `.toml` or `.yaml` directly under `scripts/` reaches no test that lists `scripts/` for it (record: factory `docs/evidence/fac513/listings_found.txt`; factory `cc_tasks/2026-12-21_FAC-513_a_new_top_level_script_selects_test_fac72_at_the_scoped_gate_and_a_directory_listing_test_is_a_source_reader_RESULT.md`) | change: none in seldon from factory | sfv: none

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

- FAC-513 declared `tests/test_fac72.py: ["scripts/*.py", "scripts/*.sh"]` in factory's `source_readers`, so a new
  top-level `.py` now plans `tests/test_fac72.py` (`by: source_reader`; factory
  `docs/evidence/fac513/plan_probe.txt`). A new `.sh` is `forced`, so full.
- Two factory test files list `scripts/` for settings files: `tests/test_fac120.py` (`SCRIPTS.glob("*.toml")`,
  `SCRIPTS.glob("*.yaml")`) and `tests/test_extract_settings_say_the_kit_settles_its_own_spend.py`
  (`(REPO / "scripts").glob("*_extract.toml")`). A branch that adds `scripts/new_extract.toml` is not code, so `plan`
  sends it to `table.readers`; the table holds no `lists` row for `scripts` (the recorder drops it, since the import
  system lists it), the new file has no `reads` row, so it is `unread` and neither test is selected.
- A `source_readers` entry for those globs would be inert: `source_readers_of` is not asked for such a path.

## 2. Why it matters

The same class as FAC-508's red main (six earlier fixes in factory; the gate passed scoped and the whole suite failed
later), for settings files instead of scripts. Factory cannot close it with configuration.

## 3. What factory asks for

Seldon decides whether a declared `source_readers` glob also selects its reader for a path the table plans by
`readers` (a non-code file), or records why not. Nothing is needed from factory for it.
