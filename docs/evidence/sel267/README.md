# SEL-267 evidence: the reach recorder runs under the declared interpreter and fails without coverage.py

Task: `cc_tasks/2026-12-18_SEL-267_filing_38940c97_is_answered_the_recorder_runs_under_the_projects_declared_interpreter_and_fails_without_coverage.md`.
Filing answered: seldon `38940c97` (squiddy SQ-233, `cc_tasks/2026-12-18_filing_from_squiddy_the_scheduled_run_re_records_a_project_s_reach_tab.md`).

## Observation and its source

Squiddy SQ-233 found, by reading seldon e4016549 and running one file both ways (squiddy
`docs/evidence/sq233/data/unit_under_dispatcher_python.txt`: `tests/test_sq001_kit.py` 1 failed / 34 passed under the
dispatcher's anaconda python on `linkml_runtime`, 35 passed under `.venv`), that a scheduled re-record of its table
would run units under the wrong interpreter, and that a unit under an interpreter without coverage.py was silently a
row with no executed functions. Seen once, by a consumer, before any short table reached main (fault class: none).

## Cause, in the code

- `seldon/core/gate_reach.py` `_run_unit`: `{python}` was `sys.executable`, the dispatcher's interpreter, whatever the
  project declares in `dispatch.stations.interpreter` (which SEL-266 already honours for the gate and the record
  command, `dispatch_gate.run_record`).
- `seldon/core/gate_reach_hook/sitecustomize.py` `_start_coverage`: `except ImportError: return`, commented "(counted)"
  but counted nowhere. The row's `reach` was then empty for that process and `table_from_checkpoint` accepted it.

## Prior art

Internal only, as the task names: SEL-175 / SEL-208 (the scheduled re-record), SEL-266 (the declared interpreter for
the gate and the record command: `stations.resolve_interpreter`, `stations.interpreter_env`). This change reuses both
functions as they are; the rule "a row that cannot be trusted makes no table" is SEL-175's (`table_from_checkpoint`
refuses errors and hook errors), extended to a third cause. AD-034 ADDENDUM 32 Amendment 32.3: a selection that
cannot be trusted says so and widens; here the stale table ages and plans go full.

## Hypothesis and refutation

1. With the change, a project that declares an interpreter has every unit started under it (by `record` and by the
   scheduled run). Refuted if any unit's `{python}` is another. Test: `test_a_declared_interpreter_runs_every_unit`,
   `test_the_scheduled_run_records_under_the_projects_declared_interpreter`.
2. An interpreter that cannot import coverage.py fails the recording before any unit runs, with `coverage_unavailable`
   named, and the scheduled run commits nothing. Refuted if a unit runs or a table is written. Tests:
   `test_an_interpreter_without_coverage_fails_the_recording_before_any_unit_runs`,
   `test_the_scheduled_run_under_an_interpreter_without_coverage_writes_and_commits_no_table`.
3. A unit whose processes ran without coverage.py by some other route (the unit command names its own interpreter)
   is a row that says so (`no_coverage`), counted as a failure, and no table is made from it. Test:
   `test_a_unit_whose_own_command_runs_without_coverage_is_a_row_that_says_so_and_makes_no_table`.
4. Seldon, which declares no interpreter, records the same rows: 16 of 16 predicted equal. `same_rows.md`: 16 of 16.

`red.txt`: the six tests against the recorder before the change, 5 failed and 1 passed (the undeclared case).

## The governing decision

AD-034 ADDENDUM 33 (the scheduled run re-records the table) as SEL-266 reads it for the gate: the declared
interpreter. No new rule, threshold or parameter: the probe's timeout is the record block's own `unit_timeout_s`.

## Monitoring

`same_rows.md` section Monitor: each `gate_reach_recorded` event's `outcome`, `reason` and `interpreter`.
