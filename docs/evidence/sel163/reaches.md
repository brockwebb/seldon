# SEL-169 Part A step 2: which code and files each seldon test file reaches

Recorded by `tools/reach_run.py` (method in its docstring) on a shared clone of this branch at `5c8607768c`, one pytest process per test file, coverage.py in that process and every Python descendant. The whole table is `data/reaches.json.gz` (per test file: functions executed per source file, tracked files read). This page is its summary.

## The run

- Test files: 321. Unit exits: 0: 316, 1: 5 (1 = some test in the file failed under the recorder; its reach is still recorded).
- Units that errored (timeout or driver error): 0.
- Recorder errors written by the hook: 0.
- Python processes measured per test file: median 4, max 651, total 11943.
- Seconds per unit: median 20.5, max 897.6, sum 21468.
- Test files with a process that ran the PRIMARY checkout's seldon instead of the tree under test: 51 (tests/test_desk004r_tool_commits_what_it_writes.py, tests/test_disp003_regate.py, tests/test_disp001_launch.py, tests/test_disp002_breaker.py, tests/test_disp004r_cross_repo_push.py, tests/test_dispatch_disk.py, tests/test_dispatch_model_receipt.py, tests/test_dispatch_notify.py, tests/test_dispatch_parallel_held.py, tests/test_dispatch_own_record.py, tests/test_dispatch_serial_transcript.py, tests/test_dispatch_premises.py ...).

## How wide the reach is

- Source files executed by any test: 156. Functions executed by any test: 2839.
- Test files per function: median 5, mean 26.4, max 321 (of 321).
- Test files per module-level block (`<module>`, what runs at import): median 90 of 321. A change outside any function selects these.
- Functions executed by more than half the test files: 55. The 25 widest:

| test files | function |
|---|---|
| 321 | `tests/testdb.py:resolve_database` |
| 321 | `tests/testdb.py:is_ephemeral` |
| 321 | `tests/r9_shim.py:pytest_sessionfinish` |
| 321 | `tests/r9_shim.py:pytest_configure` |
| 321 | `tests/r9_shim.py:install` |
| 321 | `tests/r9_shim.py:calls` |
| 321 | `tests/pytest_basetemp.py:_basetemp_removed_at_session_end` |
| 321 | `tests/models_fixture.py:write_models_home` |
| 321 | `tests/conftest.py:_no_inherited_session_identity` |
| 321 | `tests/conftest.py:_neo4j_tests_start_on_an_empty_graph` |
| 321 | `tests/conftest.py:_isolated_models_home` |
| 321 | `tests/conftest.py:_fixture_models_home` |
| 321 | `tests/conftest.py:_disk_free_is_a_fake` |
| 321 | `seldon/models.py:named_models` |
| 321 | `seldon/core/dispatch.py:_default_evidence_env_names` |
| 238 | `seldon/core/events.py:store_block` |
| 237 | `seldon/core/events.py:placement` |
| 231 | `seldon/core/events.py:_events_path` |
| 217 | `seldon/config.py:process_session_id` |
| 214 | `seldon/core/events.py:event_store_refusal` |
| 213 | `seldon/core/events.py:make_event` |
| 207 | `seldon/core/events.py:append_text` |
| 207 | `seldon/core/events.py:append_events` |
| 207 | `seldon/core/events.py:_open_locked` |
| 207 | `seldon/core/events.py:_lock_key` |

## Per source file (seldon/ and scripts/; tests/ helpers below)

| source file | test files running its module block | functions executed | test files per function: median | max |
|---|---|---|---|---|
| `scripts/migrations/2026-09-04_migrate_rel_type_case.py` | 1 | 4 | 1 | 1 |
| `scripts/migrations/2026-09-04_supersede_orphan_source_file_tasks.py` | 1 | 5 | 1 | 1 |
| `scripts/observability_collect.py` | 2 | 8 | 2 | 2 |
| `scripts/pa001/library_latency.py` | 1 | 7 | 1 | 1 |
| `scripts/sec001/rewrite_desktop_config.py` | 1 | 7 | 1 | 1 |
| `scripts/sel014r_replay_with_the_model.py` | 1 | 9 | 1 | 1 |
| `scripts/sel036/resolve.py` | 2 | 23 | 1 | 2 |
| `scripts/sel037/fetch.py` | 1 | 4 | 1 | 1 |
| `scripts/sel037/overlay.py` | 1 | 5 | 1 | 1 |
| `scripts/sel083_measure_read_events.py` | 1 | 1 | 1 | 1 |
| `scripts/sel089/verify_all.py` | 1 | 19 | 1 | 1 |
| `seldon/__init__.py` | 321 | 0 | 0 | 0 |
| `seldon/__main__.py` | 137 | 0 | 0 | 0 |
| `seldon/cli.py` | 159 | 6 | 156 | 159 |
| `seldon/commands/__init__.py` | 250 | 0 | 0 | 0 |
| `seldon/commands/artifact.py` | 58 | 9 | 1 | 4 |
| `seldon/commands/audit_dispatch.py` | 56 | 3 | 2 | 2 |
| `seldon/commands/cadence.py` | 55 | 8 | 1 | 1 |
| `seldon/commands/cc.py` | 133 | 45 | 30 | 57 |
| `seldon/commands/commit_governed.py` | 55 | 1 | 1 | 1 |
| `seldon/commands/decision.py` | 57 | 11 | 1 | 57 |
| `seldon/commands/dispatch.py` | 149 | 149 | 55 | 81 |
| `seldon/commands/dispatch_gate.py` | 65 | 7 | 2 | 64 |
| `seldon/commands/dispatch_lane.py` | 71 | 8 | 4 | 71 |
| `seldon/commands/dispatch_ooda.py` | 2 | 10 | 2 | 2 |
| `seldon/commands/dispatch_stations.py` | 149 | 37 | 15 | 70 |
| `seldon/commands/dispatch_worktree.py` | 149 | 145 | 18 | 68 |
| `seldon/commands/docs.py` | 71 | 10 | 1 | 50 |
| `seldon/commands/events.py` | 59 | 6 | 1 | 59 |
| `seldon/commands/gate.py` | 57 | 4 | 3 | 3 |
| `seldon/commands/glossary.py` | 54 | 0 | 0 | 0 |
| `seldon/commands/go.py` | 70 | 38 | 52 | 53 |
| `seldon/commands/governed.py` | 56 | 3 | 1 | 1 |
| `seldon/commands/handoff.py` | 55 | 5 | 1 | 3 |
| `seldon/commands/hooks.py` | 127 | 4 | 118 | 119 |
| `seldon/commands/init.py` | 60 | 6 | 4 | 6 |
| `seldon/commands/issue.py` | 61 | 11 | 3 | 61 |
| `seldon/commands/link.py` | 56 | 3 | 1 | 1 |
| `seldon/commands/mcp_call.py` | 69 | 4 | 20 | 20 |
| `seldon/commands/models.py` | 55 | 2 | 1 | 1 |
| `seldon/commands/ontology.py` | 63 | 36 | 3 | 6 |
| `seldon/commands/paper.py` | 59 | 11 | 2 | 3 |
| `seldon/commands/prior_art.py` | 59 | 7 | 2 | 3 |
| `seldon/commands/project.py` | 58 | 2 | 3 | 3 |
| `seldon/commands/prune.py` | 58 | 4 | 2 | 2 |
| `seldon/commands/qc.py` | 59 | 4 | 4 | 5 |
| `seldon/commands/rebuild.py` | 54 | 0 | 0 | 0 |
| `seldon/commands/release.py` | 55 | 22 | 2 | 55 |
| `seldon/commands/req.py` | 57 | 11 | 2 | 57 |
| `seldon/commands/result.py` | 63 | 18 | 1 | 4 |
| `seldon/commands/session.py` | 66 | 3 | 1 | 53 |
| `seldon/commands/status.py` | 55 | 1 | 2 | 2 |
| `seldon/commands/task.py` | 82 | 23 | 3 | 12 |
| `seldon/commands/verify.py` | 90 | 40 | 4 | 6 |
| `seldon/config.py` | 321 | 16 | 37 | 217 |
| `seldon/core/__init__.py` | 321 | 0 | 0 | 0 |
| `seldon/core/adopt.py` | 68 | 15 | 4 | 68 |
| `seldon/core/artifacts.py` | 249 | 28 | 65 | 158 |
| `seldon/core/biblio_bridge.py` | 1 | 6 | 1 | 1 |
| `seldon/core/cadence.py` | 321 | 20 | 5 | 131 |
| `seldon/core/check_limits.py` | 142 | 23 | 24 | 141 |
| `seldon/core/completion_gate.py` | 143 | 17 | 4 | 73 |
| `seldon/core/controls.py` | 133 | 56 | 8 | 130 |
| `seldon/core/criteria.py` | 211 | 6 | 48 | 74 |
| `seldon/core/cross_project.py` | 125 | 14 | 4 | 67 |
| `seldon/core/decisions.py` | 168 | 101 | 13 | 168 |
| `seldon/core/desktop_commit.py` | 89 | 26 | 5 | 79 |
| `seldon/core/dispatch.py` | 321 | 127 | 67 | 321 |
| `seldon/core/edge_writes.py` | 160 | 7 | 3 | 50 |
| `seldon/core/event_ref.py` | 79 | 31 | 2 | 15 |
| `seldon/core/events.py` | 270 | 40 | 67 | 238 |
| `seldon/core/filing.py` | 129 | 35 | 46 | 122 |
| `seldon/core/filing_look.py` | 91 | 13 | 6 | 50 |
| `seldon/core/gate_plan.py` | 150 | 53 | 51 | 135 |
| `seldon/core/gate_record.py` | 161 | 12 | 2 | 131 |
| `seldon/core/gate_recorder_plugin.py` | 6 | 10 | 6 | 6 |
| `seldon/core/governed.py` | 137 | 41 | 2 | 93 |
| `seldon/core/governing_commit.py` | 53 | 21 | 4 | 48 |
| `seldon/core/graph.py` | 265 | 25 | 5 | 169 |
| `seldon/core/handoff.py` | 91 | 30 | 1 | 52 |
| `seldon/core/hive.py` | 134 | 10 | 16 | 131 |
| `seldon/core/hooks.py` | 135 | 45 | 117 | 125 |
| `seldon/core/host_load.py` | 156 | 4 | 79 | 81 |
| `seldon/core/instruction_context.py` | 151 | 3 | 44 | 44 |
| `seldon/core/interruption.py` | 161 | 12 | 12 | 131 |
| `seldon/core/issue_utils.py` | 63 | 2 | 9 | 9 |
| `seldon/core/kept_events.py` | 153 | 16 | 4 | 50 |
| `seldon/core/lane.py` | 140 | 13 | 3 | 131 |
| `seldon/core/legacy_events.py` | 170 | 12 | 4 | 154 |
| `seldon/core/moving.py` | 321 | 6 | 48 | 75 |
| `seldon/core/naming.py` | 101 | 1 | 101 | 101 |
| `seldon/core/numbering.py` | 116 | 15 | 12 | 109 |
| `seldon/core/ooda.py` | 140 | 28 | 2 | 130 |
| `seldon/core/optimistic.py` | 160 | 17 | 3 | 131 |
| `seldon/core/pass_ledger.py` | 120 | 3 | 117 | 120 |
| `seldon/core/portfolio.py` | 1 | 31 | 1 | 1 |
| `seldon/core/precedence.py` | 257 | 33 | 17 | 94 |
| `seldon/core/prior_art.py` | 179 | 114 | 9 | 98 |
| `seldon/core/project_new.py` | 66 | 29 | 3 | 9 |
| `seldon/core/projects.py` | 69 | 6 | 2 | 3 |
| `seldon/core/prune.py` | 58 | 19 | 2 | 4 |
| `seldon/core/qc.py` | 153 | 25 | 4 | 17 |
| `seldon/core/recall.py` | 106 | 50 | 6 | 61 |
| `seldon/core/recall_audit.py` | 2 | 28 | 2 | 2 |
| `seldon/core/reconcile.py` | 73 | 20 | 62 | 72 |
| `seldon/core/redrive.py` | 60 | 8 | 12 | 52 |
| `seldon/core/reference_class.py` | 48 | 2 | 47 | 48 |
| `seldon/core/replay_check.py` | 4 | 14 | 3 | 4 |
| `seldon/core/req_load.py` | 57 | 19 | 2 | 2 |
| `seldon/core/req_migrate.py` | 2 | 2 | 1 | 1 |
| `seldon/core/req_trace.py` | 9 | 7 | 2 | 2 |
| `seldon/core/requirements.py` | 63 | 48 | 3 | 9 |
| `seldon/core/returns.py` | 111 | 38 | 8 | 103 |
| `seldon/core/review_findings.py` | 321 | 12 | 2 | 111 |
| `seldon/core/staleness.py` | 96 | 8 | 4 | 53 |
| `seldon/core/state.py` | 258 | 2 | 59 | 111 |
| `seldon/core/stations.py` | 212 | 114 | 23 | 140 |
| `seldon/core/sync.py` | 67 | 7 | 9 | 9 |
| `seldon/core/timestamps.py` | 321 | 1 | 97 | 97 |
| `seldon/core/toil.py` | 151 | 8 | 4 | 5 |
| `seldon/core/tracked_dirs.py` | 95 | 5 | 6 | 9 |
| `seldon/core/verdict_work.py` | 133 | 12 | 3 | 132 |
| `seldon/core/wildmatch.py` | 137 | 6 | 3 | 5 |
| `seldon/core/worktree.py` | 321 | 25 | 53 | 186 |
| `seldon/domain/__init__.py` | 263 | 0 | 0 | 0 |
| `seldon/domain/loader.py` | 262 | 16 | 112 | 179 |
| `seldon/domain/units_vocabulary.py` | 101 | 3 | 3 | 3 |
| `seldon/mcp_server.py` | 92 | 56 | 2 | 92 |
| `seldon/models.py` | 321 | 65 | 3 | 321 |
| `seldon/ontology/__init__.py` | 4 | 0 | 0 | 0 |
| `seldon/ontology/parser.py` | 4 | 28 | 4 | 4 |
| `seldon/paper/__init__.py` | 109 | 0 | 0 | 0 |
| `seldon/paper/audit_dispatch.py` | 57 | 4 | 1 | 3 |
| `seldon/paper/audit_ingest.py` | 1 | 17 | 1 | 1 |
| `seldon/paper/build.py` | 101 | 18 | 1 | 4 |
| `seldon/paper/context.py` | 1 | 4 | 1 | 1 |
| `seldon/paper/copyedit.py` | 102 | 13 | 2 | 2 |
| `seldon/paper/glossary_check.py` | 94 | 5 | 1 | 1 |
| `seldon/paper/numbering.py` | 102 | 7 | 2 | 2 |
| `seldon/paper/qc.py` | 103 | 26 | 1 | 3 |
| `seldon/paper/sync.py` | 4 | 19 | 3 | 4 |
| `seldon/paths.py` | 80 | 8 | 27 | 55 |
| `seldon/release.py` | 186 | 28 | 3 | 160 |
| `seldon/templates/__init__.py` | 61 | 0 | 0 | 0 |
| `seldon/templates/loader.py` | 61 | 4 | 8 | 8 |
| `tests/__init__.py` | 321 | 0 | 0 | 0 |
| `tests/conftest.py` | 321 | 12 | 178 | 321 |
| `tests/dispatch_scaffold.py` | 109 | 11 | 63 | 101 |
| `tests/models_fixture.py` | 321 | 3 | 12 | 321 |
| `tests/neo4j_gate_probe.py` | 1 | 0 | 0 | 0 |
| `tests/pytest_basetemp.py` | 321 | 1 | 321 | 321 |
| `tests/r9_shim.py` | 321 | 4 | 321 | 321 |
| `tests/sel098_scaffold.py` | 2 | 3 | 2 | 2 |
| `tests/squiddy_premise.py` | 2 | 1 | 2 | 2 |
| `tests/stations_scaffold.py` | 14 | 12 | 11 | 14 |
| `tests/testdb.py` | 321 | 9 | 178 | 321 |

## Tracked files read at run time (not `.py`), by number of test files that read them; the 40 most read

| test files | path |
|---|---|
| 321 | `models/registry.yaml` |
| 321 | `pyproject.toml` |
| 182 | `seldon/domain/research.yaml` |
| 166 | `seldon/domain/decision_register.yaml` |
| 66 | `seldon.yaml` |
| 14 | `docs/decisions/register/00001_seldon-ad-011_accept.yaml` |
| 14 | `docs/decisions/register/00002_seldon-ad-012_accept.yaml` |
| 14 | `docs/decisions/register/00003_seldon-ad-013_accept.yaml` |
| 14 | `docs/decisions/register/00004_seldon-ad-014_accept.yaml` |
| 14 | `docs/decisions/register/00005_seldon-ad-016_accept.yaml` |
| 14 | `docs/decisions/register/00006_seldon-ad-017_accept.yaml` |
| 14 | `docs/decisions/register/00007_seldon-ad-018_accept.yaml` |
| 14 | `docs/decisions/register/00008_seldon-ad-019_accept.yaml` |
| 14 | `docs/decisions/register/00009_seldon-ad-020_accept.yaml` |
| 14 | `docs/decisions/register/00010_seldon-ad-021_accept.yaml` |
| 14 | `docs/decisions/register/00011_seldon-ad-022_accept.yaml` |
| 14 | `docs/decisions/register/00012_seldon-ad-023_accept.yaml` |
| 14 | `docs/decisions/register/00013_seldon-ad-024_accept.yaml` |
| 14 | `docs/decisions/register/00014_seldon-ad-025_accept.yaml` |
| 14 | `docs/decisions/register/00015_seldon-ad-026_accept.yaml` |
| 14 | `docs/decisions/register/00016_seldon-ad-027_accept.yaml` |
| 14 | `docs/decisions/register/00017_seldon-ad-028_accept.yaml` |
| 14 | `docs/decisions/register/00018_seldon-ad-029_accept.yaml` |
| 14 | `docs/decisions/register/00019_seldon-ad-030-r1_accept.yaml` |
| 14 | `docs/decisions/register/00020_seldon-ad-030-r2_accept.yaml` |
| 14 | `docs/decisions/register/00021_seldon-ad-030-r3_accept.yaml` |
| 14 | `docs/decisions/register/00022_seldon-ad-030-r4_accept.yaml` |
| 14 | `docs/decisions/register/00023_seldon-ad-030-r5_accept.yaml` |
| 14 | `docs/decisions/register/00024_seldon-ad-030-r6_accept.yaml` |
| 14 | `docs/decisions/register/00025_seldon-ad-030-r7_accept.yaml` |
| 14 | `docs/decisions/register/00026_seldon-ad-030-r8_accept.yaml` |
| 14 | `docs/decisions/register/00027_seldon-ad-030-r9_accept.yaml` |
| 14 | `docs/decisions/register/00028_seldon-ad-030-r10_accept.yaml` |
| 14 | `docs/decisions/register/00029_seldon-ad-030-r11_accept.yaml` |
| 14 | `docs/decisions/register/00030_seldon-ad-030-r12_accept.yaml` |
| 14 | `docs/decisions/register/00031_seldon-ad-030-r13_accept.yaml` |
| 14 | `docs/decisions/register/00032_seldon-ad-030-r14_accept.yaml` |
| 14 | `docs/decisions/register/00033_seldon-ad-030-r15_accept.yaml` |
| 14 | `docs/decisions/register/00034_seldon-ad-030-r16_accept.yaml` |
| 14 | `docs/decisions/register/00035_seldon-ad-030-r17_accept.yaml` |

## Per test file

| test file | exit | seconds | processes | source files | functions | tracked files read |
|---|---|---|---|---|---|---|
| `tests/test_above_band_at_registration.py` | 0 | 30.2 | 2 | 51 | 124 | 2 |
| `tests/test_after_header.py` | 0 | 30.3 | 4 | 47 | 224 | 5 |
| `tests/test_agent_roles.py` | 0 | 30.3 | 2 | 23 | 65 | 3 |
| `tests/test_artifacts.py` | 0 | 30.3 | 2 | 27 | 94 | 3 |
| `tests/test_attr001_union_attribute.py` | 0 | 84.8 | 120 | 66 | 315 | 4 |
| `tests/test_audit_dispatch.py` | 0 | 4.3 | 2 | 18 | 41 | 2 |
| `tests/test_audit_dispatch_cli.py` | 0 | 3.6 | 2 | 20 | 19 | 2 |
| `tests/test_authoring_workflow.py` | 0 | 5.8 | 2 | 37 | 31 | 2 |
| `tests/test_cadence.py` | 0 | 5.2 | 2 | 33 | 67 | 2 |
| `tests/test_cadence_pass.py` | 0 | 208.4 | 174 | 128 | 731 | 537 |
| `tests/test_cadence_render_command.py` | 0 | 9.7 | 2 | 54 | 230 | 4 |
| `tests/test_cc_complete.py` | 0 | 10.3 | 2 | 30 | 83 | 3 |
| `tests/test_cc_description.py` | 0 | 6.6 | 2 | 28 | 20 | 2 |
| `tests/test_cc_git_guard.py` | 0 | 10.6 | 2 | 29 | 37 | 3 |
| `tests/test_cc_orphan_supersede_migration.py` | 0 | 11.5 | 2 | 24 | 74 | 3 |
| `tests/test_cc_register_commits.py` | 0 | 60.4 | 7 | 45 | 202 | 5 |
| `tests/test_cc_register_commits_note.py` | 0 | 72.5 | 65 | 50 | 404 | 4 |
| `tests/test_cc_register_hash.py` | 0 | 41.3 | 5 | 46 | 227 | 5 |
| `tests/test_cc_spec_hash.py` | 0 | 6.7 | 2 | 28 | 18 | 2 |
| `tests/test_cc_utils.py` | 0 | 9.9 | 2 | 29 | 24 | 2 |
| `tests/test_cli_actor.py` | 0 | 8.3 | 2 | 27 | 86 | 3 |
| `tests/test_copyedit.py` | 0 | 3.6 | 2 | 19 | 33 | 3 |
| `tests/test_criteria_marked.py` | 0 | 5.4 | 2 | 31 | 67 | 3 |
| `tests/test_cut_over_accepts_its_own_dirty_store.py` | 0 | 36.7 | 50 | 61 | 157 | 3 |
| `tests/test_cypher_unlabelled_lint.py` | 0 | 6.8 | 2 | 16 | 15 | 2 |
| `tests/test_decision_register.py` | 0 | 28.6 | 3 | 37 | 198 | 5 |
| `tests/test_default_name_keeps_the_task_token.py` | 0 | 11.9 | 2 | 42 | 174 | 4 |
| `tests/test_desk001_desktop_commit.py` | 0 | 91.2 | 105 | 51 | 166 | 3 |
| `tests/test_desk002_register_source_hash.py` | 0 | 8.9 | 2 | 20 | 67 | 3 |
| `tests/test_desk002_registration_event_lines.py` | 0 | 30.2 | 4 | 57 | 243 | 5 |
| `tests/test_desk002_ruling_commits_with_record.py` | 0 | 52.3 | 51 | 50 | 396 | 4 |
| `tests/test_desk004r_tool_commits_what_it_writes.py` | 0 | 85.2 | 59 | 126 | 676 | 4 |
| `tests/test_disp001_launch.py` | 0 | 167.8 | 113 | 126 | 693 | 4 |
| `tests/test_disp001r_stations.py` | 0 | 6.4 | 2 | 44 | 101 | 2 |
| `tests/test_disp002_allow.py` | 0 | 234.4 | 159 | 125 | 625 | 5 |
| `tests/test_disp002_breaker.py` | 0 | 205.9 | 125 | 126 | 754 | 4 |
| `tests/test_disp003_gate_path.py` | 0 | 6.3 | 9 | 39 | 135 | 2 |
| `tests/test_disp003_governing_header.py` | 0 | 9.4 | 2 | 25 | 38 | 2 |
| `tests/test_disp003_regate.py` | 0 | 85.7 | 57 | 126 | 739 | 4 |
| `tests/test_disp003_self_citation.py` | 0 | 7.8 | 2 | 17 | 53 | 2 |
| `tests/test_disp004r_cross_repo_push.py` | 0 | 297.3 | 182 | 126 | 724 | 4 |
| `tests/test_dispatch.py` | 0 | 30.8 | 4 | 48 | 146 | 3 |
| `tests/test_dispatch_andon.py` | 0 | 7.3 | 4 | 53 | 130 | 2 |
| `tests/test_dispatch_c7_reasons.py` | 0 | 8.8 | 2 | 38 | 35 | 2 |
| `tests/test_dispatch_concurrency.py` | 0 | 5.4 | 2 | 34 | 71 | 3 |
| `tests/test_dispatch_disk.py` | 0 | 204.7 | 109 | 126 | 713 | 4 |
| `tests/test_dispatch_first_article.py` | 1 | 10.5 | 3 | 50 | 120 | 2 |
| `tests/test_dispatch_launch.py` | 0 | 870.5 | 387 | 128 | 836 | 537 |
| `tests/test_dispatch_milestone.py` | 0 | 9.3 | 7 | 55 | 201 | 3 |
| `tests/test_dispatch_model_receipt.py` | 0 | 187.7 | 106 | 126 | 689 | 4 |
| `tests/test_dispatch_notify.py` | 0 | 307.3 | 135 | 126 | 673 | 4 |
| `tests/test_dispatch_own_record.py` | 0 | 337.9 | 207 | 128 | 689 | 4 |
| `tests/test_dispatch_parallel.py` | 0 | 897.6 | 651 | 125 | 762 | 4 |
| `tests/test_dispatch_parallel_held.py` | 0 | 162.8 | 41 | 69 | 726 | 537 |
| `tests/test_dispatch_premises.py` | 0 | 219.9 | 124 | 126 | 757 | 537 |
| `tests/test_dispatch_serial_transcript.py` | 0 | 158.5 | 106 | 126 | 711 | 5 |
| `tests/test_dispatch_stuck_and_journal.py` | 0 | 294.5 | 188 | 125 | 613 | 5 |
| `tests/test_docs.py` | 0 | 17.5 | 2 | 23 | 60 | 3 |
| `tests/test_docs_check.py` | 0 | 10.8 | 2 | 25 | 61 | 3 |
| `tests/test_docs_generate.py` | 0 | 9.9 | 2 | 25 | 66 | 3 |
| `tests/test_document_structure.py` | 0 | 9.5 | 2 | 24 | 72 | 3 |
| `tests/test_domain.py` | 0 | 13.6 | 2 | 18 | 27 | 3 |
| `tests/test_domain_loader.py` | 0 | 5.9 | 2 | 18 | 20 | 3 |
| `tests/test_dotenv.py` | 0 | 4.7 | 2 | 17 | 17 | 2 |
| `tests/test_env_var_fallback.py` | 0 | 6.3 | 2 | 16 | 17 | 2 |
| `tests/test_events.py` | 0 | 5.1 | 2 | 18 | 34 | 2 |
| `tests/test_finished_work_lands_first.py` | 0 | 16.4 | 2 | 55 | 189 | 4 |
| `tests/test_friction001_mcp_head.py` | 0 | 47.5 | 6 | 31 | 94 | 9 |
| `tests/test_friction001_reconcile.py` | 0 | 146.9 | 101 | 126 | 684 | 4 |
| `tests/test_friction001_redrive.py` | 0 | 152.5 | 122 | 126 | 685 | 4 |
| `tests/test_friction001_registration_premises.py` | 0 | 20.8 | 8 | 75 | 453 | 4 |
| `tests/test_friction001_stations_tree.py` | 0 | 45.4 | 35 | 57 | 210 | 3 |
| `tests/test_friction002_auto_mode.py` | 0 | 149.5 | 79 | 126 | 713 | 5 |
| `tests/test_friction002_stop_hook_gate.py` | 0 | 183.5 | 101 | 126 | 756 | 4 |
| `tests/test_friction002_worktree_only.py` | 0 | 189.3 | 106 | 126 | 694 | 7 |
| `tests/test_gate_commands_load_the_recorder.py` | 0 | 11.7 | 6 | 21 | 50 | 3 |
| `tests/test_gate_pythonpath_is_absolute.py` | 0 | 15.2 | 8 | 21 | 50 | 3 |
| `tests/test_gate_record_computed_limit.py` | 0 | 31.9 | 9 | 55 | 147 | 3 |
| `tests/test_go.py` | 1 | 21.5 | 2 | 115 | 173 | 7 |
| `tests/test_governed.py` | 0 | 63.0 | 4 | 59 | 277 | 10 |
| `tests/test_graph.py` | 0 | 9.6 | 2 | 17 | 41 | 2 |
| `tests/test_handoff.py` | 0 | 38.5 | 15 | 112 | 283 | 5 |
| `tests/test_handoff_picker.py` | 0 | 12.4 | 2 | 107 | 92 | 3 |
| `tests/test_hook002_ref_anchor.py` | 0 | 31.6 | 27 | 33 | 112 | 3 |
| `tests/test_hooks.py` | 0 | 148.8 | 190 | 44 | 171 | 3 |
| `tests/test_impact.py` | 0 | 9.7 | 2 | 34 | 83 | 3 |
| `tests/test_init.py` | 0 | 11.8 | 2 | 35 | 91 | 8 |
| `tests/test_issue.py` | 0 | 10.9 | 2 | 26 | 96 | 3 |
| `tests/test_legacy_events.py` | 0 | 4.3 | 2 | 22 | 59 | 2 |
| `tests/test_loop001_no_progress.py` | 0 | 8.6 | 11 | 50 | 146 | 2 |
| `tests/test_loop001_register_seq.py` | 0 | 14.6 | 2 | 43 | 149 | 4 |
| `tests/test_main_module.py` | 0 | 15.8 | 6 | 106 | 40 | 3 |
| `tests/test_mcp001_fresh_process.py` | 0 | 76.1 | 11 | 108 | 149 | 9 |
| `tests/test_mcp_audit.py` | 0 | 14.6 | 2 | 24 | 35 | 3 |
| `tests/test_mcp_audit_ingest.py` | 0 | 11.5 | 2 | 25 | 88 | 3 |
| `tests/test_mcp_cc_git_guard.py` | 0 | 29.2 | 4 | 33 | 60 | 4 |
| `tests/test_mcp_tools.py` | 0 | 99.8 | 14 | 47 | 233 | 5 |
| `tests/test_merge_commit_refused_at_finish.py` | 0 | 79.6 | 110 | 57 | 175 | 3 |
| `tests/test_models.py` | 0 | 19.8 | 47 | 28 | 98 | 2 |
| `tests/test_models_catalog.py` | 0 | 15.5 | 43 | 18 | 89 | 2 |
| `tests/test_models_checker.py` | 0 | 5.4 | 2 | 16 | 30 | 2 |
| `tests/test_moving.py` | 0 | 10.4 | 2 | 107 | 120 | 4 |
| `tests/test_name_resolution.py` | 0 | 6.0 | 2 | 17 | 17 | 2 |
| `tests/test_neo4j_fixture_gate.py` | 0 | 41.9 | 7 | 17 | 19 | 2 |
| `tests/test_no_live_model_calls.py` | 0 | 29.2 | 7 | 16 | 15 | 2 |
| `tests/test_no_write_defaults_to_human.py` | 0 | 17.4 | 2 | 60 | 224 | 4 |
| `tests/test_num001r_headers_read_from_the_header_block.py` | 0 | 8.5 | 2 | 51 | 111 | 2 |
| `tests/test_num001r_task_numbers_allocated.py` | 0 | 24.1 | 2 | 41 | 199 | 4 |
| `tests/test_numbering.py` | 0 | 9.3 | 2 | 25 | 68 | 3 |
| `tests/test_one_piece_of_work_filed_once.py` | 0 | 39.9 | 2 | 42 | 173 | 4 |
| `tests/test_ontology.py` | 0 | 32.8 | 2 | 29 | 114 | 4 |
| `tests/test_ontology_ingest_lifecycle.py` | 0 | 37.0 | 2 | 29 | 110 | 4 |
| `tests/test_ontology_sync_all.py` | 0 | 39.8 | 2 | 24 | 112 | 3 |
| `tests/test_pa001_latency_checkpoint.py` | 0 | 10.7 | 4 | 17 | 22 | 2 |
| `tests/test_pa002_release_resolve.py` | 0 | 12.2 | 2 | 18 | 74 | 2 |
| `tests/test_paper_build.py` | 0 | 9.3 | 2 | 31 | 105 | 5 |
| `tests/test_paper_context.py` | 0 | 8.9 | 2 | 25 | 70 | 3 |
| `tests/test_paper_qc.py` | 0 | 3.8 | 2 | 18 | 41 | 4 |
| `tests/test_paper_sync.py` | 0 | 16.1 | 2 | 33 | 108 | 3 |
| `tests/test_parser_sections.py` | 0 | 3.8 | 2 | 18 | 43 | 4 |
| `tests/test_parts_gate_in_projects.py` | 0 | 4.0 | 2 | 19 | 23 | 2 |
| `tests/test_paths_ontology_root.py` | 0 | 5.8 | 2 | 22 | 23 | 3 |
| `tests/test_plan_item_filed_once.py` | 0 | 18.7 | 2 | 41 | 165 | 4 |
| `tests/test_precedence.py` | 0 | 102.5 | 9 | 52 | 207 | 4 |
| `tests/test_precedence_cotenancy.py` | 0 | 13.2 | 2 | 40 | 111 | 3 |
| `tests/test_premise_wait_releases_parallel_slot.py` | 0 | 226.8 | 153 | 70 | 661 | 4 |
| `tests/test_prior_art.py` | 0 | 30.9 | 2 | 47 | 163 | 2 |
| `tests/test_prior_art_caller.py` | 0 | 16.6 | 2 | 30 | 102 | 2 |
| `tests/test_prior_art_ref.py` | 0 | 39.2 | 26 | 33 | 118 | 3 |
| `tests/test_projects_discovery.py` | 0 | 5.0 | 2 | 18 | 26 | 2 |
| `tests/test_prune001.py` | 0 | 14.2 | 2 | 50 | 147 | 4 |
| `tests/test_prune002_go_generated.py` | 0 | 11.7 | 2 | 107 | 85 | 3 |
| `tests/test_pytest_tmp_retention.py` | 0 | 11.5 | 4 | 16 | 15 | 2 |
| `tests/test_qc_calibrate_judge.py` | 0 | 5.8 | 2 | 21 | 50 | 3 |
| `tests/test_qc_chart.py` | 1 | 5.1 | 3 | 42 | 166 | 4 |
| `tests/test_recall001_measure.py` | 0 | 11.1 | 2 | 49 | 274 | 4 |
| `tests/test_recall001_operator_catch.py` | 0 | 12.6 | 2 | 40 | 151 | 3 |
| `tests/test_recall001_registration.py` | 0 | 11.3 | 2 | 53 | 231 | 4 |
| `tests/test_reference_pattern.py` | 0 | 10.7 | 4 | 32 | 17 | 2 |
| `tests/test_relationship_types.py` | 0 | 32.3 | 2 | 24 | 69 | 3 |
| `tests/test_replay_check.py` | 0 | 20.5 | 2 | 21 | 73 | 2 |
| `tests/test_replay_says_what_it_lands.py` | 0 | 24.0 | 2 | 55 | 195 | 4 |
| `tests/test_resolver_options.py` | 0 | 7.9 | 2 | 24 | 20 | 2 |
| `tests/test_result.py` | 0 | 12.3 | 2 | 25 | 79 | 3 |
| `tests/test_result_grammar.py` | 0 | 9.7 | 2 | 32 | 17 | 1293 |
| `tests/test_result_registry.py` | 0 | 25.2 | 2 | 33 | 101 | 4 |
| `tests/test_review001_fixes.py` | 0 | 44.2 | 4 | 61 | 225 | 5 |
| `tests/test_review003_session_pgid.py` | 0 | 7.5 | 2 | 41 | 44 | 2 |
| `tests/test_review010_event_store_integrity.py` | 0 | 14.2 | 2 | 35 | 67 | 2 |
| `tests/test_sec001_launcher.py` | 0 | 6.8 | 7 | 16 | 15 | 3 |
| `tests/test_sec001_rewrite.py` | 0 | 6.0 | 2 | 17 | 22 | 2 |
| `tests/test_sel007_atomic_multi_event.py` | 0 | 37.7 | 14 | 75 | 366 | 5 |
| `tests/test_sel008_cross_project_waits_and_block_reason.py` | 0 | 77.3 | 4 | 83 | 337 | 5 |
| `tests/test_sel009_refresh_defers_and_pilot_declaration.py` | 0 | 34.7 | 106 | 19 | 80 | 2 |
| `tests/test_sel010r2_ooda_gate_and_adopt.py` | 0 | 30.6 | 3 | 74 | 235 | 6 |
| `tests/test_sel011_registration_refuses_what_dispatch_would_refuse.py` | 0 | 20.6 | 2 | 51 | 131 | 2 |
| `tests/test_sel013r_answers_files_its_return.py` | 0 | 189.9 | 76 | 128 | 825 | 5 |
| `tests/test_sel014r_ooda_knowledge_source.py` | 0 | 30.1 | 2 | 52 | 184 | 2 |
| `tests/test_sel014r_registration_retry.py` | 0 | 16.7 | 2 | 45 | 233 | 4 |
| `tests/test_sel014r_replay_overnight_chain.py` | 0 | 16.9 | 6 | 51 | 158 | 2 |
| `tests/test_sel014r_replay_script_checkpoint.py` | 0 | 8.1 | 4 | 18 | 24 | 5 |
| `tests/test_sel017_links_hook_parts.py` | 0 | 70.8 | 49 | 81 | 687 | 4 |
| `tests/test_sel018_relative_dispatch_paths.py` | 0 | 36.0 | 8 | 60 | 234 | 537 |
| `tests/test_sel019_project_new.py` | 0 | 60.3 | 62 | 63 | 237 | 7 |
| `tests/test_sel020_project_new_state_and_commit_paths.py` | 0 | 70.4 | 83 | 77 | 331 | 5 |
| `tests/test_sel021_review_findings.py` | 0 | 23.1 | 2 | 63 | 244 | 5 |
| `tests/test_sel022_standing_pre_lease_refusals.py` | 0 | 46.9 | 32 | 66 | 290 | 4 |
| `tests/test_sel023_filing_kind_hand_dispatch_file_and_push.py` | 0 | 100.1 | 86 | 90 | 527 | 6 |
| `tests/test_sel024_gate_record.py` | 0 | 428.3 | 315 | 128 | 859 | 4 |
| `tests/test_sel025_dispatcher_cannot_dirty_its_own_tree.py` | 0 | 76.7 | 54 | 126 | 684 | 6 |
| `tests/test_sel029_ledger_and_addendum_commit.py` | 0 | 74.8 | 75 | 46 | 215 | 4 |
| `tests/test_sel029_superseded_release.py` | 0 | 7.9 | 2 | 17 | 65 | 2 |
| `tests/test_sel033_register_warning.py` | 0 | 13.9 | 2 | 108 | 196 | 5 |
| `tests/test_sel033_requirements.py` | 0 | 22.4 | 2 | 42 | 174 | 3 |
| `tests/test_sel034_kept_worktree_events.py` | 0 | 46.3 | 63 | 48 | 178 | 4 |
| `tests/test_sel034_terminal_task_stops_session.py` | 0 | 9.4 | 2 | 44 | 136 | 3 |
| `tests/test_sel035_authored_once.py` | 0 | 16.7 | 2 | 46 | 178 | 3 |
| `tests/test_sel036_biblio_bridge.py` | 0 | 8.0 | 2 | 24 | 69 | 3 |
| `tests/test_sel036_library_graphs.py` | 0 | 7.8 | 2 | 17 | 62 | 2 |
| `tests/test_sel036_resolve_checkpoint.py` | 0 | 14.8 | 4 | 17 | 38 | 3 |
| `tests/test_sel037_fetch_checkpoint.py` | 0 | 12.5 | 4 | 19 | 32 | 3 |
| `tests/test_sel037_worktree_links_exports.py` | 0 | 4.0 | 2 | 16 | 18 | 2 |
| `tests/test_sel038_journals_and_held_releases.py` | 0 | 222.8 | 165 | 69 | 675 | 4 |
| `tests/test_sel039_own_graphs_first.py` | 0 | 31.2 | 2 | 39 | 86 | 2 |
| `tests/test_sel040_addendum_files_and_launch_premises.py` | 0 | 109.7 | 87 | 86 | 458 | 4 |
| `tests/test_sel040_interrupted_session_resumed.py` | 0 | 286.5 | 187 | 126 | 767 | 5 |
| `tests/test_sel041_gate_call_sites.py` | 0 | 237.1 | 147 | 126 | 703 | 4 |
| `tests/test_sel041_gate_plan.py` | 0 | 69.7 | 12 | 52 | 162 | 2 |
| `tests/test_sel042_ooda_boundary.py` | 0 | 4.8 | 2 | 17 | 16 | 2 |
| `tests/test_sel042_stopped_session_never_merges.py` | 0 | 258.5 | 185 | 126 | 708 | 5 |
| `tests/test_sel042_verify_pending_and_name_limit.py` | 0 | 14.4 | 2 | 54 | 203 | 4 |
| `tests/test_sel043_environment_window.py` | 0 | 174.5 | 87 | 126 | 736 | 537 |
| `tests/test_sel043_release_rows.py` | 0 | 5.4 | 2 | 17 | 19 | 2 |
| `tests/test_sel043_running_gate.py` | 0 | 10.8 | 5 | 22 | 53 | 2 |
| `tests/test_sel043_scaffold_task_names.py` | 0 | 13.0 | 8 | 33 | 106 | 4 |
| `tests/test_sel044_portfolio.py` | 0 | 53.6 | 3 | 116 | 235 | 5 |
| `tests/test_sel046_merged_kept_branch_dedupes.py` | 0 | 34.5 | 49 | 48 | 150 | 4 |
| `tests/test_sel052_filing_answers.py` | 0 | 17.7 | 2 | 53 | 172 | 4 |
| `tests/test_sel052_held_alarm.py` | 0 | 29.4 | 26 | 67 | 309 | 4 |
| `tests/test_sel052_hook_path.py` | 0 | 15.0 | 11 | 38 | 55 | 2 |
| `tests/test_sel052_mcp_stale_schema.py` | 0 | 9.0 | 2 | 19 | 23 | 2 |
| `tests/test_sel052_prior_art_reach.py` | 0 | 7.8 | 2 | 17 | 38 | 3 |
| `tests/test_sel052_returns.py` | 0 | 31.8 | 2 | 58 | 269 | 4 |
| `tests/test_sel052_status_json_stdout.py` | 0 | 34.2 | 5 | 60 | 227 | 537 |
| `tests/test_sel052_stop_gate_dirt.py` | 0 | 23.5 | 14 | 57 | 166 | 3 |
| `tests/test_sel052_worktree_link_skip.py` | 0 | 7.7 | 2 | 39 | 28 | 2 |
| `tests/test_sel054_identity_and_controls.py` | 0 | 822.4 | 377 | 126 | 714 | 4 |
| `tests/test_sel054_launch_path.py` | 0 | 222.8 | 153 | 126 | 758 | 4 |
| `tests/test_sel055_scheduled_gate.py` | 0 | 228.6 | 160 | 126 | 755 | 4 |
| `tests/test_sel057_project_new_worktree_prior_art_projections.py` | 0 | 31.6 | 20 | 63 | 240 | 6 |
| `tests/test_sel058_hazbrief_filings.py` | 0 | 22.4 | 8 | 62 | 261 | 4 |
| `tests/test_sel060_recall_audit.py` | 0 | 13.5 | 4 | 28 | 92 | 3 |
| `tests/test_sel060_recall_selection.py` | 0 | 11.6 | 2 | 30 | 77 | 4 |
| `tests/test_sel061_previous_task_stage.py` | 0 | 11.0 | 2 | 27 | 63 | 4 |
| `tests/test_sel062_part_a.py` | 0 | 542.2 | 262 | 61 | 256 | 3 |
| `tests/test_sel062_part_b.py` | 0 | 193.6 | 53 | 67 | 437 | 537 |
| `tests/test_sel062_part_c.py` | 0 | 27.4 | 27 | 60 | 203 | 4 |
| `tests/test_sel063_part_a.py` | 0 | 13.4 | 2 | 33 | 204 | 4 |
| `tests/test_sel063_part_b.py` | 1 | 9.3 | 2 | 38 | 105 | 10 |
| `tests/test_sel064_release_sealed.py` | 0 | 6.8 | 2 | 19 | 28 | 2 |
| `tests/test_sel065_seven_filings.py` | 0 | 161.1 | 73 | 126 | 796 | 538 |
| `tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py` | 0 | 226.7 | 163 | 126 | 793 | 4 |
| `tests/test_sel066_part_b_reconciler_reference_class_and_dashboard.py` | 0 | 11.3 | 5 | 58 | 189 | 4 |
| `tests/test_sel067_artifact_cli_defects.py` | 0 | 19.3 | 2 | 36 | 115 | 3 |
| `tests/test_sel069_r50_desktop_write_reconciled.py` | 0 | 90.8 | 56 | 126 | 700 | 5 |
| `tests/test_sel070_part_a.py` | 0 | 125.1 | 67 | 67 | 457 | 4 |
| `tests/test_sel070_part_b.py` | 0 | 212.0 | 142 | 64 | 296 | 4 |
| `tests/test_sel071_part_a.py` | 0 | 14.8 | 2 | 44 | 143 | 3 |
| `tests/test_sel071_part_b.py` | 0 | 8.9 | 2 | 49 | 54 | 5 |
| `tests/test_sel072_part_a.py` | 0 | 176.9 | 24 | 41 | 67 | 3 |
| `tests/test_sel072_part_b.py` | 0 | 126.0 | 65 | 125 | 679 | 4 |
| `tests/test_sel073_part_a.py` | 0 | 116.4 | 50 | 56 | 190 | 2 |
| `tests/test_sel073_part_b.py` | 0 | 25.2 | 23 | 69 | 311 | 6 |
| `tests/test_sel074_four_filings.py` | 0 | 48.3 | 29 | 91 | 511 | 4 |
| `tests/test_sel075_parallel_ruling.py` | 0 | 17.0 | 2 | 42 | 84 | 536 |
| `tests/test_sel076_part_a.py` | 0 | 305.1 | 62 | 59 | 205 | 5 |
| `tests/test_sel076_part_b.py` | 0 | 14.1 | 2 | 38 | 92 | 3 |
| `tests/test_sel077_part_a.py` | 0 | 6.8 | 2 | 40 | 42 | 2 |
| `tests/test_sel077_part_b.py` | 0 | 14.5 | 2 | 43 | 108 | 3 |
| `tests/test_sel078_store_lock.py` | 0 | 91.6 | 46 | 69 | 612 | 4 |
| `tests/test_sel079_lazy_cli.py` | 0 | 7.6 | 4 | 106 | 49 | 3 |
| `tests/test_sel080_part_a.py` | 0 | 112.9 | 50 | 58 | 193 | 2 |
| `tests/test_sel081_store_lock_and_reconcile.py` | 0 | 41.5 | 36 | 124 | 364 | 5 |
| `tests/test_sel082_return_closure_provenance_and_lazy_group_reads.py` | 0 | 26.3 | 2 | 73 | 275 | 4 |
| `tests/test_sel083_held_reservation_remedy.py` | 0 | 7.9 | 2 | 50 | 98 | 3 |
| `tests/test_sel084_registration_records_a_missing_verdict.py` | 0 | 71.5 | 92 | 48 | 333 | 4 |
| `tests/test_sel085_trace_links_idempotent.py` | 0 | 12.2 | 2 | 36 | 107 | 4 |
| `tests/test_sel086_part_a.py` | 0 | 6.8 | 4 | 44 | 66 | 2 |
| `tests/test_sel087_part_a.py` | 0 | 114.3 | 50 | 56 | 190 | 2 |
| `tests/test_sel088_held_fail_gets_verdict_work.py` | 0 | 31.1 | 26 | 69 | 423 | 7 |
| `tests/test_sel089_verify_all_resumes.py` | 0 | 17.5 | 29 | 17 | 34 | 2 |
| `tests/test_sel091_neo4j_tests_start_on_an_empty_graph.py` | 0 | 142.8 | 86 | 128 | 761 | 4 |
| `tests/test_sel094_gate_records.py` | 0 | 70.3 | 14 | 42 | 84 | 2 |
| `tests/test_sel094_lock_times.py` | 0 | 67.8 | 41 | 69 | 615 | 4 |
| `tests/test_sel095_addendum_family_verdict.py` | 0 | 18.7 | 2 | 27 | 76 | 2 |
| `tests/test_sel095_check_limit.py` | 0 | 18.7 | 5 | 50 | 155 | 2 |
| `tests/test_sel096_event_ref.py` | 0 | 26.1 | 2 | 59 | 83 | 2 |
| `tests/test_sel096_store_placement.py` | 0 | 75.5 | 35 | 69 | 624 | 4 |
| `tests/test_sel096_withdrawn_lines.py` | 0 | 18.4 | 8 | 50 | 173 | 4 |
| `tests/test_sel097_precedes_kind.py` | 0 | 31.0 | 3 | 50 | 256 | 5 |
| `tests/test_sel097_writes_edge_dispatch.py` | 0 | 372.0 | 277 | 69 | 641 | 4 |
| `tests/test_sel098_kept_hold.py` | 0 | 540.0 | 202 | 71 | 715 | 537 |
| `tests/test_sel098_optimistic_launch.py` | 0 | 450.7 | 175 | 126 | 815 | 537 |
| `tests/test_sel100_verdict_work_per_family.py` | 0 | 35.1 | 23 | 68 | 406 | 5 |
| `tests/test_sel101_part_a.py` | 0 | 141.1 | 67 | 63 | 257 | 3 |
| `tests/test_sel103_cut_over.py` | 0 | 129.0 | 110 | 73 | 646 | 4 |
| `tests/test_sel107_part_a.py` | 0 | 186.4 | 38 | 59 | 190 | 4 |
| `tests/test_sel108_check_limit_path_scope.py` | 0 | 4.3 | 2 | 18 | 34 | 2 |
| `tests/test_sel110_check_shell_syntax.py` | 0 | 7.2 | 2 | 32 | 85 | 3 |
| `tests/test_sel111_completion_reads_the_merged_launch.py` | 0 | 233.7 | 161 | 126 | 781 | 4 |
| `tests/test_sel111_return_closes_at_merge.py` | 0 | 117.3 | 47 | 128 | 878 | 4 |
| `tests/test_sel112_sweep_keeps_the_branch.py` | 0 | 111.3 | 116 | 56 | 132 | 3 |
| `tests/test_sel113_held_to_one_lane.py` | 0 | 186.4 | 49 | 69 | 675 | 537 |
| `tests/test_sel114_promotion.py` | 1 | 24.4 | 28 | 58 | 175 | 4 |
| `tests/test_sel114_release_pin.py` | 0 | 24.2 | 21 | 58 | 120 | 8 |
| `tests/test_sel114_supervisor_lost.py` | 0 | 337.6 | 205 | 126 | 755 | 4 |
| `tests/test_sel115_network_gate.py` | 0 | 106.9 | 76 | 59 | 195 | 3 |
| `tests/test_sel116_zero_spend_ceiling.py` | 0 | 25.6 | 23 | 58 | 147 | 3 |
| `tests/test_sel119_zero_finish_baseline.py` | 0 | 5.0 | 2 | 21 | 24 | 2 |
| `tests/test_sel120_home_writers.py` | 0 | 122.3 | 50 | 56 | 190 | 2 |
| `tests/test_sel123_receipt_erratum.py` | 0 | 17.4 | 2 | 27 | 71 | 2 |
| `tests/test_sel124_answering_session_stops_with_its_consumer_section.py` | 0 | 84.9 | 85 | 61 | 247 | 4 |
| `tests/test_sel125_r41_reads_a_merged_finish.py` | 0 | 67.5 | 89 | 50 | 127 | 3 |
| `tests/test_sel126_return_declares_its_concurrency.py` | 0 | 31.5 | 2 | 58 | 269 | 4 |
| `tests/test_sel127_release_pass.py` | 0 | 142.1 | 116 | 126 | 786 | 5 |
| `tests/test_sel128_evidence_env_and_task.py` | 0 | 12.3 | 9 | 57 | 137 | 4 |
| `tests/test_sel130_a_citing_task_is_not_held_for_a_notes_verdict.py` | 0 | 105.6 | 124 | 70 | 395 | 4 |
| `tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py` | 0 | 168.2 | 106 | 126 | 698 | 4 |
| `tests/test_sel135_landed_sweep_and_finish_path.py` | 0 | 27.0 | 29 | 60 | 159 | 3 |
| `tests/test_sel136_mcp_resource_tools.py` | 0 | 4.3 | 2 | 17 | 19 | 2 |
| `tests/test_sel141_r39_counts_every_landing.py` | 0 | 5.2 | 2 | 20 | 30 | 2 |
| `tests/test_sel145_own_code_merged_routes.py` | 0 | 30.8 | 26 | 61 | 231 | 4 |
| `tests/test_sel146_check_shell_every_project.py` | 0 | 7.7 | 2 | 28 | 52 | 3 |
| `tests/test_sel148_filing_is_no_plan_holder.py` | 0 | 14.6 | 2 | 41 | 161 | 4 |
| `tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py` | 0 | 35.6 | 29 | 61 | 277 | 4 |
| `tests/test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py` | 0 | 10.7 | 2 | 30 | 23 | 2 |
| `tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py` | 0 | 120.2 | 78 | 127 | 749 | 5 |
| `tests/test_session_commands.py` | 0 | 19.7 | 2 | 34 | 102 | 5 |
| `tests/test_session_identity.py` | 0 | 18.4 | 2 | 33 | 111 | 3 |
| `tests/test_session_mgmt.py` | 0 | 5.0 | 2 | 16 | 23 | 2 |
| `tests/test_si09_check.py` | 0 | 11.7 | 2 | 33 | 73 | 4 |
| `tests/test_sq096_pass_ledger.py` | 0 | 55.1 | 91 | 40 | 66 | 3 |
| `tests/test_stale_decided_not_drifted.py` | 0 | 10.1 | 2 | 40 | 66 | 3 |
| `tests/test_staleness.py` | 0 | 10.2 | 2 | 24 | 73 | 3 |
| `tests/test_state.py` | 0 | 7.6 | 2 | 19 | 22 | 3 |
| `tests/test_station001_project_interpreter.py` | 0 | 17.9 | 10 | 50 | 143 | 2 |
| `tests/test_std001_tracked_dirs.py` | 0 | 7.9 | 2 | 43 | 48 | 4 |
| `tests/test_stop_gate_dirt_after_checks.py` | 0 | 55.2 | 54 | 57 | 204 | 3 |
| `tests/test_sync.py` | 0 | 8.8 | 2 | 23 | 58 | 2 |
| `tests/test_task.py` | 0 | 11.0 | 2 | 23 | 72 | 3 |
| `tests/test_task_lifecycle.py` | 0 | 110.4 | 15 | 35 | 155 | 4 |
| `tests/test_templates.py` | 0 | 4.7 | 2 | 18 | 19 | 4 |
| `tests/test_testdb.py` | 0 | 5.3 | 4 | 16 | 19 | 2 |
| `tests/test_verify.py` | 0 | 16.1 | 2 | 50 | 164 | 4 |
| `tests/test_verify_event_log.py` | 0 | 11.5 | 2 | 52 | 130 | 3 |
| `tests/test_verify_glossary.py` | 0 | 5.9 | 2 | 32 | 26 | 2 |
| `tests/test_verify_observability.py` | 0 | 5.8 | 2 | 32 | 17 | 2 |
| `tests/test_verify_reltype_case.py` | 0 | 10.9 | 2 | 32 | 48 | 3 |
| `tests/test_verify_reltype_migration.py` | 0 | 8.7 | 2 | 22 | 62 | 2 |
| `tests/test_verify_snapshot.py` | 0 | 8.8 | 2 | 37 | 78 | 3 |
| `tests/test_worktree_shared_state.py` | 0 | 40.4 | 62 | 73 | 434 | 4 |
