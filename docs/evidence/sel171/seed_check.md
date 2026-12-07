# SEL-171 Part B step 3: SEL-169's seeds, planned by the built planner

Table: `reach_table.json.gz`, recorded on `5c8607768c`. Planner and gate configuration: this branch at `5b862d8ede` (`seldon.yaml` `dispatch.gate`, the block switched on). Each seed is SEL-169's edit (`docs/evidence/sel163/tools/seeds.py`), committed alone on a branch from the table's commit, and planned with `gate_plan.plan`; a seed's failing files are SEL-169's judged ones (`caught` and `misses`, each confirmed by a re-run with that seed alone). Staleness checks ran as in the gate.

**22 of 22 real seeds caught, 0 failing test files missed, 0 plans full.** 3 seeds are void (broke no test) and say nothing.

| seed | kind | path | tier | selected | failing | missed | selected by |
|---|---|---|---|---|---|---|---|
| S01 | in_process | `seldon/core/adopt.py` | scoped | 68 | 20 | 0 | functions |
| S02 | in_process | `seldon/core/completion_gate.py` | scoped | 4 | 4 | 0 | functions |
| S03 | in_process | `seldon/core/decisions.py` | scoped | 2 | 1 | 0 | functions |
| S04 | in_process | `seldon/core/dispatch.py` | scoped | 71 | 68 | 0 | functions |
| S05 | in_process | `seldon/core/events.py` | scoped | 54 | 6 | 0 | functions |
| S06 | in_process | `seldon/core/gate_record.py` | scoped | 2 | 1 | 0 | functions |
| S07 | in_process | `seldon/core/handoff.py` | scoped | 52 | 6 | 0 | functions |
| S08 | in_process | `seldon/core/lane.py` | scoped | 2 | 2 | 0 | functions |
| S09 | in_process | `seldon/core/portfolio.py` | scoped | 1 | 1 | 0 | functions |
| S10 | in_process | `seldon/core/prior_art.py` | scoped | 20 | 20 | 0 | functions |
| S11 | in_process | `seldon/core/qc.py` | scoped | 13 | 6 | 0 | functions |
| S12 | in_process | `seldon/core/req_load.py` | scoped | 2 | 1 | 0 | functions |
| S13 | subprocess | `seldon/commands/hooks.py` | scoped | 119 | 24 | 0 | functions |
| S14 | subprocess | `seldon/commands/hooks.py` | scoped | 118 | 118 | 0 | functions |
| S15 | subprocess | `seldon/commands/hooks.py` | scoped | 118 | 118 | 0 | functions |
| S16 | subprocess | `seldon/commands/dispatch_stations.py` | scoped | 16 | 1 | 0 | functions, source_reader |
| S17 | subprocess | `seldon/commands/dispatch_stations.py` | scoped | 66 | 4 | 0 | functions, source_reader |
| S18 | subprocess | `seldon/commands/mcp_call.py` | scoped | 20 | 19 | 0 | functions |
| S19 (void) | script | `scripts/sel112_sweep_dry_run.py` | scoped | 0 | 0 | 0 | - |
| S20 | script | `scripts/sel014r_replay_with_the_model.py` | scoped | 1 | 1 | 0 | functions |
| S21 | helper | `tests/dispatch_scaffold.py` | scoped | 101 | 96 | 0 | functions |
| S22 | helper | `tests/models_fixture.py` | scoped | 10 | 6 | 0 | functions |
| S23 (void) | constant | `seldon/core/gate_plan.py` | scoped | 48 | 0 | 0 | names |
| S24 (void) | constant | `seldon/core/gate_plan.py` | scoped | 55 | 0 | 0 | names |
| S25 | copied | `seldon/core/gate_recorder_plugin.py` | scoped | 6 | 6 | 0 | functions |
