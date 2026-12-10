# SEL-224 open-task scan: Parts whose checks change from none to some

Read only, 22 projects with a `seldon.yaml` under `~/GitHub`: TickBiteRisk, aacps-ai-policy, ai-readiness-kg, ai-workflow-design, arnold, book_responsible_ai, brock_projects, census-web-concept-inventory, critical-thinking-ai, factory, federal-survey-concept-mapper, hazbrief-mcp, icsp_notebook, regs-comment-pipeline, sas_graph_code_conversion, seldon, slosh-pipe, slosh-pipe-wt-closed, slosh-pipe-wt-control, slosh-pipe-wt-metrics, squiddy, usai-harness.
Open task files (no sibling `_RESULT.md`, addenda and results excluded): 1456; their declared Parts with a section or not: 233.
Produced by `docs/evidence/part_checks_read/open_scan.py` (the before reader is main's `bare_marked_lines`, the after reader is this branch's). Open here is an over-count, a superset of the dispatcher's open set: a task completed under an older convention with no `_RESULT.md` sibling counts as open. A superset can only add rows.

**Parts whose checks change from none to some: 4** in 4 task files.

| project | task file | Part | checks now read |
|---|---|---|---|
| seldon | `2026-12-10_SEL-214_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an.md` | A | `test -s docs/evidence/red_run_alone/replay.md`; `python -m pytest tests/test_a_red_merge_gate_runs_its_failed_files_alone_on_the_tip_and_on_the_base.py -q` |
| seldon | `2026-12-10_SEL-217_a_serial_pass_that_launches_a_check_in_in_the_coordination_lane_launch.md` | A | `python -m pytest tests/test_a_serial_pass_launches_a_build_beside_its_check_in.py -q -p no:cacheprovider`; `python -m pytest tests/test_dispatch_serial_transcript.py -q -p no:cacheprovider`; `test -f docs/evidence/serial_lane_and_build/replay.md` |
| seldon | `2026-12-10_SEL-218_filing_d59d94e1_is_answered_a_consumer_s_pass_is_held_on_its_producer.md` | A | `python -m pytest tests/test_a_reach_re_record_does_not_hold_a_consumer.py -q -p no:cacheprovider`; `python -m pytest tests/test_sel043_environment_window.py -q -p no:cacheprovider`; `test -f docs/evidence/pass_phase_holds/reads_and_writes.md` |
| seldon | `2026-12-10_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an.md` | A | `test -s docs/evidence/red_run_alone/replay.md`; `python -m pytest tests/test_a_red_merge_gate_runs_its_failed_files_alone_on_the_tip_and_on_the_base.py -q` |

**Task files whose registration refusal would differ under the new reader: 1** (registered files are not re-checked; this counts what a re-registration would meet).
- slosh-pipe-wt-control `2026-10-18_closed_loop_tier1.md`: parts_section_refusal=none, check_shell_refusal=refused

## Reading the rows

- SEL-214, SEL-217 and SEL-218 are the three the task file expected. Each has its checks as unlabelled list items
  under `## Part A`. OODA-372's addenda told their sessions to run those checks by hand. From this merge on, their Stop
  gates read them.
- `2026-12-10_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an.md` is an unnumbered file with
  SEL-214's checks: the same text before `cc register` gave it a number. It is the same reading, not a fourth task.
- SEL-215 is not listed because it has its RESULT. Its two checks are read by the new reader
  (`test_sel215s_two_list_checks_are_read_in_order`).
- The one refusal difference is in `slosh-pipe-wt-control/cc_tasks/2026-10-18_closed_loop_tier1.md`, an October
  file in a closed worktree copy of slosh-pipe, written before QC-001's marked criteria. Its prose items
  (`- check: free disk minus 20 GiB covers the plan (...)`) are column-0 list items outside every Part. A
  re-registration would now be refused under SEL-110's `check_needs_shell`, because those lines are prose and not
  commands. The file is registered, and registered files are not re-checked, so nothing is refused today that was not
  refused before. Its Parts' checks do not change (no row above).
