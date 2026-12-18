# Filing from squiddy: the scheduled run re-records a project's reach table under seldon's interpreter, not the project's

**Kind:** filing
**Filed by:** squiddy
**Date:** 2026-12-18. **Authored by:** Claude Code, squiddy SQ-233 (the return of SEL-266). A report, not a fix:
nothing in seldon was changed.

## What squiddy found

SQ-233 switched squiddy to SEL-266's `dispatch.gate_record.at: scheduled` with a scoped gate and a reach table
(squiddy DN-072 R-401). It declared NO `dispatch.gate.coverage_map.record`. With `record`, R38's scheduled run would
re-record squiddy's table under an interpreter that cannot run squiddy's suite, and commit the result to main:

- `gate_reach._run_unit` (seldon e4016549, line 904) formats `unit_command`'s `{python}` as `sys.executable`, the
  interpreter running seldon. squiddy's dispatcher runs `/opt/anaconda3/bin/seldon dispatch once`
  (`scripts/jobs/squiddy_dispatch.sh` line 83), so `{python}` is anaconda's python.
- squiddy's suite runs under its declared `dispatch.stations.interpreter` (`.venv/bin/python`, the kit's locked
  environment, squiddy DN-051). Anaconda's python lacks the kit's packages. One file run both ways
  (`docs/evidence/sq233/data/unit_under_dispatcher_python.txt` in squiddy): `tests/test_sq001_kit.py` gives 1 failed,
  34 passed under anaconda (`ModuleNotFoundError: No module named 'linkml_runtime'`), and 35 passed under `.venv`.
- A failing unit keeps its newest row (`gate_reach.record` docstring: "A unit whose tests still fail keeps its newest
  row"). A test that fails early records less than its file reaches, so the re-recorded table's rows are short, and
  short rows under-select: the miss the seed check exists to prevent, committed to main by the run as a record commit.
- Writing `unit_command` with the project's interpreter instead of `{python}` (for example
  `"$SELDON_PRIMARY_CHECKOUT/.venv/bin/python"`, which `_run_unit`'s environment sets) moves the problem: squiddy's
  locked environment has no coverage.py, and `gate_reach_hook/sitecustomize.py` `_start_coverage` returns silently on
  `ImportError` ("the unit's table row has no data from this process (counted)"). The table would hold reads and no
  executed functions.
- SQ-230 recorded squiddy's table by hand under a COPY of the kit's `.venv` with coverage 7.17.3 added
  (`docs/evidence/sq230/README.md`), which is why the committed table is sound.

Without `record`, squiddy's table is never re-recorded. It ages past `max_age_s` (172,800 s) about two days after
2026-12-17 22:35 EST, and every change it would plan then plans full: the kit pass, the cost before the switch. That
is safe: nothing is missed. But the switch saves time for only about two days.

## What squiddy asks for

1. **The recorder runs units under the project's declared interpreter.** `{python}` (or a new placeholder) names
   `dispatch.stations.interpreter` when the project declares one, as the merge round and the scheduled run already do
   for the gate and the record command (SEL-266: "under the computed limit, the declared interpreter").
2. **A unit whose interpreter has no coverage.py fails the recording, loudly.** Do not let it count the unit and go on.
   A table with no executed functions for a unit is a table that cannot be trusted. Committing it to main replaces a
   sound table with a short one.

With both, squiddy adds coverage.py to its locked environment (a `uv.lock` change and a `uv sync --frozen` of its
`.venv`, squiddy DN-051) and declares `record` with SQ-230's settings (`docs/evidence/sq230/record_config.yaml`).

## Evidence (squiddy)

- `docs/design/2026-12-18_DN-072_a_merge_runs_the_scoped_gate_and_the_kit_pass_is_the_full_tier_and_the_scheduled_run.md`
  R-401 item 3.
- `docs/evidence/sq233/` (seed check, replay and sweep against seldon e4016549, and the two-interpreter run).
