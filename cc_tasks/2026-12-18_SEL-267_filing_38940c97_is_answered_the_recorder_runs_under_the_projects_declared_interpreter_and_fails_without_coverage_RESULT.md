# RESULT: SEL-267, filing 38940c97 is answered: the reach recorder runs each unit under the project's declared interpreter, and a unit whose interpreter has no coverage.py fails the recording

**What this changes.** When a project declares `dispatch.stations.interpreter`, the reach recorder (R38's scheduled
re-record, and `python -m seldon.core.gate_reach record` by hand) now runs every unit under that interpreter. That is
how SEL-266 already runs the gate and the record command. `{python}` in `coverage_map.record.unit_command` names it,
and its `bin` comes first on each unit's `PATH`. A project that declares no interpreter, such as seldon, records as
before; its rows are unchanged (16 of 16 equal). If the interpreter cannot import coverage.py, the recording stops
before any unit runs, with `coverage_unavailable` in its reason, and no table is written or committed. A unit process
that ran without coverage.py by another route is marked in its row, and no table is made from that row.

**Failure class:** none (found by a consumer before any short table reached main) | seen before: first | cause: the
recorder ran each test file under seldon's own interpreter, where a squiddy test file fails on `linkml_runtime`, and
passed silently over a unit whose interpreter has no coverage.py, so a scheduled re-record would have committed a
table with short rows, which under-selects (record: squiddy
cc_tasks/2026-12-18_SQ-233_filings_e4bb351d_and_12f7057b_are_answered_a_project_whose_gate_is_a_d_RESULT.md item 4;
squiddy docs/evidence/sq233/) | change: removes the cause | sfv: none (a missing case in deterministic code)

Recall used: seldon:2026-12-18_SEL-266_filings_e4bb351d_and_12f7057b_are_answered_a_gate_record_project_can_be_scoped_and_a_new_top_level_entry_plans_full_RESULT, seldon:2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current_RESULT

- SEL-266: the interpreter is read the way `run_record` reads it (`stations.load_stations_config(cfg,
  project_dir)["interpreter"]`), and a unit gets the same `PATH`/`VIRTUAL_ENV` (`stations.interpreter_env`).
- SEL-175: the scaffold project and the scheduled-run fixtures are reused from its test module. The rule that a row
  that cannot be trusted makes no table (`table_from_checkpoint`) is SEL-175's, extended to a third cause.

## What changed (Part A)

- `seldon/core/gate_reach.py`:
  - `record(..., interpreter=None)`. `{python}` is `interpreter or sys.executable`. The result carries
    `interpreter`.
  - New `_unit_env(tree, python)`: the hook directory and the tree on `PYTHONPATH`, as before. When `python` is not
    this interpreter, it also adds `stations.interpreter_env` (the declared interpreter's `bin` first on `PATH`,
    `VIRTUAL_ENV`).
  - New `coverage_probe(tree, python, timeout_s)`, run once before any unit: `python -c "import coverage"` in the
    unit's environment. If that fails, it raises `RecordError` naming `NO_COVERAGE = "coverage_unavailable"`, the
    interpreter and the last line of stderr. Its timeout is the record block's own `unit_timeout_s`; no new
    parameter.
  - `_reads` collects the hook's new `no_coverage` lines into the row's `no_coverage` (a list of interpreters). Such
    a row counts as a failure in the recording's `failures`.
  - `table_from_checkpoint` refuses a row whose `no_coverage` is not empty, as it refuses errors and hook errors:
    `coverage_unavailable: ran under [...] without coverage.py`.
  - CLI: `--interpreter`. The default is the config's `dispatch.stations.interpreter`, resolved by
    `stations.resolve_interpreter`. A recording that cannot start exits 2 with the reason.
  - The comment on `unit_command` now says what `{python}` is.
- `seldon/core/gate_reach_hook/sitecustomize.py` `_start_coverage`: on `ImportError` it writes
  `{"k": "no_coverage", "p": sys.executable}` to the unit's log. Before, it returned silently; its comment said
  "(counted)", but nothing counted it.
- `seldon/commands/dispatch_gate.py`:
  - `record_reach(..., interpreter=None)` passes the interpreter to the recorder and records it on the outcome (and
    so on the `gate_reach_recorded` event).
  - `run_scheduled` passes the project's declared interpreter.
  - A `coverage_unavailable` recording is `not_recorded` with the reason `recorder: coverage_unavailable: ...`. It is
    caught where every other `RecordError` is.
- `tests/test_sel267_the_recorder_runs_under_the_declared_interpreter.py`, 6 cases. Each runs the recorder for real on
  SEL-175's scaffold. The declared interpreter is a wrapper script that logs itself and runs this python. With
  `block_coverage`, a `coverage` package that raises ImportError sits on its `PYTHONPATH`. The cases:
  - a declared interpreter runs every unit, and the table is whole;
  - an undeclared project runs under `sys.executable`, as before;
  - the scheduled run records under the declared interpreter and names it;
  - an interpreter without coverage fails before any unit runs;
  - the scheduled run under one writes and commits nothing, and its event names the reason;
  - a unit command that names its own coverage-less interpreter gives rows with `no_coverage` and no table.
  - Red before the change: `docs/evidence/sel267/red.txt`, 5 failed and 1 passed. The undeclared case passed. The
    last failure shows the fault: `failures` was 0 for 4 units that ran without coverage.
- `docs/evidence/sel267/`: `README.md` (observation, cause, prior art, hypothesis and refutation, monitor),
  `red.txt`, `same_rows.md`, and `tools/` (the sample pick, the before/after driver, the comparison).

## Verification

- `python -m pytest tests/test_sel267_the_recorder_runs_under_the_declared_interpreter.py`: 6 passed.
- Neighbours, run with the `.env`: 87 passed with `-n 4`, 0 failed. The files:
  - `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py`
  - `tests/test_sel208_the_scheduled_run_comes_due_by_the_tables_age.py`
  - `tests/test_a_reach_re_record_does_not_hold_a_consumer.py`
  - both `tests/test_sel266_*.py`
  - `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`
- `docs/evidence/sel267/same_rows.md` (the acceptance check `test -f docs/evidence/sel267/same_rows.md` passes):
  - 16 of seldon's test files were drawn with seed 267: 12 among units under 12 s, and 4 among units that start a
    `scripts/` child.
  - They were recorded over one clone at d0cb5524, by the recorder before and after the change.
  - **16 of 16 rows are equal** in `reach`, `reads` and `lists`, 424 (file, function) rows each. Every after-row has
    `no_coverage: []`. This was predicted before the run.
- The full suite is the merge gate's: `seldon/core/gate_reach.py` and the hook are in seldon's `coverage_map.forced`,
  so this branch plans full.

## Deviations, stated

- **`seldon/commands/dispatch_gate.py` is changed, and the task's Touches did not name it.** The scheduled run is the
  only caller that knows the project's dispatch config, so the interpreter can be passed only there.
  `seldon/core/gate_plan.py`, which Touches named, did not need a change.
- **The return is not filed from this session.** Step 4 says to file it with `seldon cc return`. That would register
  a task in squiddy's repository from a dispatched worktree. SEL-232 and SEL-233 set the precedent: write
  `## For squiddy` below, check it with `seldon cc return <task> --to squiddy --dry-run`, and let the dispatcher's
  `file_return_at_merge` file it at the merge. The dry-run ran 2026-12-18 on e7630be5. It would write squiddy
  `cc_tasks/2026-12-18_SQ-234_filing_38940c97_is_answered_the_reach_recorder_runs_each_unit_under_th.md`
  (`**Returns:** seldon:cb0ff601`), carrying the `## For squiddy` section below whole.
- **`ROW_FORMAT` stays `2`.** The row gains a `no_coverage` field, but a unit run with coverage.py measures exactly
  what it did before (`same_rows.md`). The recorder version, which is the hash of `ROW_FORMAT` and the hook's bytes,
  changed anyway because the hook changed, so no row recorded before this change is reused.
- **Strict per-process rule.** Any Python process in a unit that runs without coverage.py fails that unit's row, not
  only the unit's first process. Such a child can execute repository code that the row then misses, which is the
  under-selection the filing names. No seldon test was found starting such a child. If one does, seldon's scheduled
  record says `not_recorded` with `coverage_unavailable` and its unit name. The committed table then ages, and plans
  go full. That failure direction is safe.

## Monitoring

Each scheduled run's `gate_reach_recorded` event carries `outcome`, `reason` and now `interpreter`. The number that
shows this fix did what it claimed is the count of runs whose outcome is `not_recorded` with `coverage_unavailable` in
the reason, per project:
- seldon: predicted 0.
- squiddy: predicted 0 once its return adds coverage.py, with its first `recorded` table equal row for row to SQ-230's
  hand-recorded one.

## For squiddy

Filing `38940c97` (the scheduled run re-records a project's reach table under seldon's interpreter, not the
project's) is closed at the seldon commit that merges SEL-267.

What seldon now does:

1. **The recorder runs units under your declared interpreter.** When `dispatch.stations.interpreter` is declared
   (squiddy: `.venv/bin/python`), `{python}` in `coverage_map.record.unit_command` is that interpreter, and its `bin`
   comes first on each unit's `PATH`, in R38's scheduled run and in `python -m seldon.core.gate_reach record`. This is
   the same interpreter SEL-266 uses for the gate and the record command. Keep `{python}` in `unit_command`; do not
   write a path there.
2. **An interpreter without coverage.py fails the recording, loudly.** Before any unit runs, the recorder imports
   coverage.py under that interpreter. If it cannot, the scheduled run's reach outcome is `not_recorded` with the
   reason `recorder: coverage_unavailable: the unit interpreter <path> cannot import coverage.py ...`. Nothing is
   written or committed, and the table on main stays as it is.
3. **A unit process run without coverage.py by any other route is named in its row** (`no_coverage`), and no table
   is made from such a row.

What squiddy does next, in order:

1. Add coverage.py to squiddy's locked environment: a `uv.lock` change, then `uv sync --frozen` of the kit's `.venv`
   (DN-051). Use the version SQ-230 recorded under, coverage 7.17.3, or a later one. Confirm it with
   `.venv/bin/python -c "import coverage; print(coverage.__version__)"`.
2. Declare `dispatch.gate.coverage_map.record` in squiddy's `seldon.yaml` with SQ-230's settings
   (`docs/evidence/sq230/record_config.yaml`), with `{python}` in `unit_command`.
3. Confirm the next scheduled run: its `gate_reach_recorded` event says `outcome: recorded`, `committed: true` and
   `interpreter` is squiddy's `.venv/bin/python`. Compare the committed table row for row with the one SQ-230
   recorded by hand (`reach`, `reads`, `lists` per unit). Any unit that differs is a finding: report it to seldon,
   because it is either a change in the code between the two commits or a recorder difference.

## Spend

One session. 6 test runs of the new file (about 35 s each), one neighbour run (58 s), and two before/after sample
recordings (about 30 s each). No paid calls besides this session.
