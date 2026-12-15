# SEL-259 decision: a `source_readers` entry is read for a test file the branch added or changed

**Answers:** filing 7d2348b1 (factory FAC-445, from DIAG-028). **Task:**
`cc_tasks/2026-12-15_SEL-259_filing_7d2348b1_is_answered_a_source_reader_of_test_files_is_selected_when_a_test_file_changes.md`.
**Governing:** AD-034-R30 to R32 as amended (the reach table and `coverage_map.source_readers`), R31 (a changed test file
always runs), R39.

## Cause, confirmed on main (`9e630b23`)

`seldon/core/gate_plan.py` `plan()`, the loop over changed paths: a path matching `test_globs` set `hit = True` and was
added as a changed test (R31). Only a path with `hit` still false reached `gate_reach.select_code`, and that function
was the one place `cmap["source_readers"]` was read (`seldon/core/gate_reach.py` line 574 on main). A reader declared
over test files (`tests/*.py`) could never be selected by a change to a test file. Red run: `red.txt` (the two tests
that add or change a test file fail; the four that pin unchanged behaviour pass).

## Decision

The planner matches a test file the branch added or changed against every `source_readers` glob. Each reader whose
globs name it joins the selection. The plan records this under `reach.paths[<test file>] = {"by": ["source_reader"],
"tests": <n>}`, so the plan reason reads `scoped: reach` and the `gate_run` record says why the reader ran.

- Both callers use one matcher, `gate_reach.source_readers_of(path, cmap)`. `select_code` calls it in place of its
  inline loop, so what it selects for a code path is unchanged (pinned by
  `test_a_code_change_still_selects_its_readers_as_before` and SEL-171's
  `test_a_declared_source_reader_runs_when_the_module_it_reads_changes`).
- A test file is never sent to the reach table: the change adds no `to_table` entry and calls neither `select_code` nor
  `table.readers`. The readers come from the declaration alone, so they apply even when the table is untrusted. That
  is no wider than R31's changed-test rule, which also ignores the table.
- Only readers whose globs match are added. A changed test file never widens the plan to the whole suite.
- A deleted test file selects nothing new. This keeps R31's rule ("one it deleted needs nothing run") and follows the
  task's Part A step 2. A reader that lists test files would see one file fewer, but no reader in seldon or factory
  asserts on a file's absence.

## Prior art implemented

- **Bazel `data` dependencies** (runtime inputs of a test target). A test reruns when any file in its `data` changes,
  test sources included. A `source_readers` entry is a declared `data` set: the reader is the test target and the globs
  are its runtime inputs. This change implements that rule as written, with no special case for inputs that are test
  files.
- **Ekstazi** (Gligoric, Eloussi and Marinov, "Practical regression test selection with dynamic file dependencies",
  ISSTA 2015). It tracks every file a test reads, not only code, and selects the test when any of them changes. Seldon's
  recorder measures non-`.py` reads (`reads`) but not `.py` reads (note section 7 (d)), which is why `source_readers`
  exists. The departure is deliberate and stays: these reads are declared, not measured, and a declaration check guards
  them (SEL-171's `test_every_test_file_that_reads_source_as_text_is_a_declared_source_reader`).

## The same miss in seldon itself (fixed here)

SEL-171's declaration check reads every `tests/test_*.py` as text, which is factory's case. It had no
`source_readers` entry, so a branch that added a `getsource` test never ran it. SEL-252, SEL-254 and SEL-258 each added
one: SEL-252 and SEL-254 added the missing entry afterwards, and SEL-258's
(`tests/test_a_return_is_not_sequenced_after_a_dated_wait.py`, lines 144 and 147) is red on main now (`declaration_check_on_main.txt`). This branch:

- declares SEL-258's reader over `seldon/commands/dispatch.py` and `seldon/commands/dispatch_worktree.py`;
- declares the check itself over `tests/test_*.py`, so it runs at the gate of any branch that adds or changes a test
  file;
- widens the check's dead-glob test from `seldon/**.py` to `seldon/` and `tests/`, and pins the check's own entry.

The `seldon.yaml` gate block changes, so this branch's own gate is full (`gate_config_changed`). That is expected and
costs nothing extra.

## Factory's acceptance (filing section 3)

`factory_probe.txt` runs factory's `docs/evidence/main_red_rehit_test/tools/plan_added_test.py` on factory HEAD with
seldon from main and then from this branch:

- **main:** 1 file, `scoped: changed tests`, and the coverage-map test is not planned.
- **this branch:** 3 files (the added test, `tests/test_factory_code_selection_coverage_map.py` and
  `tests/test_fac127.py`), `scoped: reach`, recorded `by: ["source_reader"]`.

Factory's declaration form (`<reader>: ["tests/*.py"]`) stands as written, so factory changes nothing.
