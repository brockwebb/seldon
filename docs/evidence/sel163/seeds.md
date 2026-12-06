# SEL-169 Part A step 4: seeded code changes, judged by the whole suite

Protocol: `tools/seeds.py` (written before the first seeded run) and `tools/seeds.yaml` (the 25 seeds and how they were chosen, none from the reach table). Each seed raises `RuntimeError("SEL169_SEED_<id>")` at the top of a function, or gives a module constant a wrong value, when the file `/tmp/sel169/seeds_on/<id>` exists. A file switch reaches grandchildren with a scrubbed environment. The whole suite (`-n 6`) ran twice in a seeded clone: once with the 18 narrow seeds on and once with the 7 broad ones (`git` hooks, Stop and PreToolUse hooks, scaffold helpers), so the broad ones could not hide the narrow ones. S14 and S15 then ran the whole suite each alone: in the broad run S13's `pre-commit` failed first, so `commit-msg` and `prepare-commit-msg` never ran and both looked void. Their rows are from the runs alone. A failing file belongs to a seed when its failure text names the seed, or when it fails again with only that seed on and passes with none on. A file that failed in the whole run but passes with none on and with all of its group on is a failure of that run alone (load or order), and belongs to no seed.

**22 seeds broke at least one test file; 3 broke none (void: they say nothing either way).**

- **reach table, row format 1:** caught 20 of 22; 7 failing test files missed in all.
- **reach table, row format 2 (copies mapped):** caught 22 of 22; 0 failing test files missed in all.
- **pytest-testmon 2.3.1:** caught 13 of 22; 304 failing test files missed in all.

| seed | kind | changed | failing files | table v1: selected / missed | table v2: selected / missed | testmon: selected / missed |
|---|---|---|---|---|---|---|
| S01 | in_process | `seldon/core/adopt.py:_kit_dir` | 20 | 66 / 1 (test_sel114_release_pin.py) | 68 / 0 | 4 / 19 (test_cut_over_accepts_its_own_dirty_store.py, test_init.py, test_main_module.py ...) |
| S02 | in_process | `seldon/core/completion_gate.py:merged_finish` | 4 | 4 / 0 | 4 / 0 | 8 / 0 |
| S03 | in_process | `seldon/core/decisions.py:number_register` | 1 | 2 / 0 | 2 / 0 | 6 / 0 |
| S04 | in_process | `seldon/core/dispatch.py:read_stuck_state` | 68 | 71 / 0 | 71 / 0 | 74 / 1 (test_sel091_neo4j_tests_start_on_an_empty_graph.py) |
| S05 | in_process | `seldon/core/events.py:holder_dir` | 6 | 54 / 0 | 54 / 0 | 49 / 0 |
| S06 | in_process | `seldon/core/gate_record.py:pass_limit` | 1 | 2 / 0 | 2 / 0 | 6 / 0 |
| S07 | in_process | `seldon/core/handoff.py:previous_session_window` | 6 | 51 / 0 | 52 / 0 | 53 / 0 |
| S08 | in_process | `seldon/core/lane.py:review_project_premises` | 2 | 2 / 0 | 2 / 0 | 6 / 0 |
| S09 | in_process | `seldon/core/portfolio.py:render_table` | 1 | 1 / 0 | 1 / 0 | 5 / 0 |
| S10 | in_process | `seldon/core/prior_art.py:addenda_of` | 20 | 20 / 0 | 20 / 0 | 24 / 0 |
| S11 | in_process | `seldon/core/qc.py:parallel_opt_ins` | 6 | 13 / 0 | 13 / 0 | 17 / 0 |
| S12 | in_process | `seldon/core/req_load.py:read_source` | 1 | 2 / 0 | 2 / 0 | 6 / 0 |
| S13 | subprocess | `seldon/commands/hooks.py:hooks_pre_commit` | 24 | 119 / 0 | 119 / 0 | 4 / 24 (test_attr001_union_attribute.py, test_cc_register_commits_note.py, test_desk001_desktop_commit.py ...) |
| S14 | subprocess | `seldon/commands/hooks.py:hooks_commit_msg` | 118 | 118 / 0 | 118 / 0 | 4 / 117 (test_attr001_union_attribute.py, test_cadence_pass.py, test_cc_register_commits_note.py ...) |
| S15 | subprocess | `seldon/commands/hooks.py:hooks_prepare_commit_msg` | 118 | 118 / 0 | 118 / 0 | 4 / 117 (test_attr001_union_attribute.py, test_cadence_pass.py, test_cc_register_commits_note.py ...) |
| S16 | subprocess | `seldon/commands/dispatch_stations.py:stop_gate_command` | 1 | 15 / 0 | 15 / 0 | 5 / 0 |
| S17 | subprocess | `seldon/commands/dispatch_stations.py:tool_gate_command` | 4 | 66 / 0 | 66 / 0 | 9 / 0 |
| S18 | subprocess | `seldon/commands/mcp_call.py:mcp_call_command` | 19 | 20 / 0 | 20 / 0 | 5 / 18 (test_after_header.py, test_cc_register_commits.py, test_cc_register_hash.py ...) |
| S19 | script | `scripts/sel112_sweep_dry_run.py:worktrees` | void | 0 / 0 | 0 / 0 | 4 / 0 |
| S20 | script | `scripts/sel014r_replay_with_the_model.py:load_done` | 1 | 1 / 0 | 1 / 0 | 4 / 1 (test_sel014r_replay_script_checkpoint.py) |
| S21 | helper | `tests/dispatch_scaffold.py:install_commit_gate` | 96 | 101 / 0 | 101 / 0 | 103 / 1 (test_sel091_neo4j_tests_start_on_an_empty_graph.py) |
| S22 | helper | `tests/models_fixture.py:shell_receipt` | 6 | 10 / 0 | 10 / 0 | 13 / 0 |
| S23 | constant | `seldon/core/gate_plan.py:WARN_WINDOW` | void | 149 / 0 | 150 / 0 | 136 / 0 |
| S24 | constant | `seldon/core/gate_plan.py:RECORD_LIST_CAP` | void | 149 / 0 | 150 / 0 | 136 / 0 |
| S25 | copied | `seldon/core/gate_recorder_plugin.py:_write_json` | 6 | 0 / 6 (test_gate_commands_load_the_recorder.py, test_gate_pythonpath_is_absolute.py, test_sel041_gate_plan.py ...) | 6 / 0 | 4 / 6 (test_gate_commands_load_the_recorder.py, test_gate_pythonpath_is_absolute.py, test_sel041_gate_plan.py ...) |

## The misses, each re-run alone

- S01: `tests/test_sel114_release_pin.py` fails with S01 alone on and passes with nothing on; not in table v1's selection; in v2's.
- S25: `tests/test_gate_commands_load_the_recorder.py` fails with S25 alone on and passes with nothing on; not in table v1's selection; in v2's.
- S25: `tests/test_gate_pythonpath_is_absolute.py` fails with S25 alone on and passes with nothing on; not in table v1's selection; in v2's.
- S25: `tests/test_sel041_gate_plan.py` fails with S25 alone on and passes with nothing on; not in table v1's selection; in v2's.
- S25: `tests/test_sel076_part_a.py` fails with S25 alone on and passes with nothing on; not in table v1's selection; in v2's.
- S25: `tests/test_sel094_gate_records.py` fails with S25 alone on and passes with nothing on; not in table v1's selection; in v2's.
- S25: `tests/test_sel107_part_a.py` fails with S25 alone on and passes with nothing on; not in table v1's selection; in v2's.

## Failures that belong to no seed

- Fail with nothing on (main's own in this clone, or the clone's location): `tests/test_go.py`, `tests/test_qc_chart.py`, `tests/test_sel063_part_b.py`, `tests/test_sel114_promotion.py`.
- Failed only in a whole seeded run (pass alone with nothing on and with the group on): none.

## Limits of this judging

- A file whose failure text names one seed was not re-run under the other seeds of its run. If two seeds of one run both break it, the second one's selection is judged without it (masking). The groups were split to keep this rare.
- A seed is a raise at the top of one function, or one constant. It shows whether the tests that execute the function are selected. It does not test changes that alter behaviour without failing a test, and it does not test `inspect.getsource` readers (section 7 of the note).
