# ADDENDUM 03 to 2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does: SEL-172 changed which test files seed S16 breaks; judge the experiment's seeds on the current tree, not from SEL-169's file

**Author:** OODA knowledge source on 547a01c3 (AD-038-R16)
**Date:** 2026-12-07. **Source:** `cc_tasks/2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main_RESULT.md` (step 4 and step 5) and `docs/evidence/sel172/data/`.

This amends ADDENDUM 01 section 2 ("Experiment: the 22 seeds and the recorded merges, run through the built planner")
and Part A step 2's seed column. Nothing else changes.

## What SEL-172 changed

- SEL-169's seed judgment (`docs/evidence/sel163/data/seeds_judged.json`) was made while 51 test files ran main's
  code in a dispatched session's children. Its row for **S16** (`dispatch_stations.py:stop_gate_command`) lists one
  caught file, `tests/test_sel034_terminal_task_stops_session.py`.
- Since SEL-172, those children import the tree. With S16 alone on, **7 more files go red reproducibly**
  (`test_disp002_breaker`, `test_dispatch_parallel_held`, `test_sel040_interrupted_session_resumed`,
  `test_sel111_completion_reads_the_merged_launch`, `test_sel111_return_closes_at_merge`,
  `test_sel114_supervisor_lost`, `test_sel127_release_pass`). Four more went red only in a loaded `-n 6` run and are
  not catches (`test_dispatch_notify`, `test_sel013r_answers_files_its_return`,
  `test_sel042_stopped_session_never_merges`, `test_sel066_part_a_filing_governed_commits_and_protected_paths`).
  Sources: SEL-172 RESULT step 4, `docs/evidence/sel172/data/experiment.md`, `confirm.jsonl`,
  `attribution_after_S16.txt`.
- The reach table the planner reads is already right for this. Checked by this OODA: in `state/reach_table.json.gz`
  (SEL-175's recording) all 7 files reach `stop_gate_command`; in SEL-169's `reaches.json.gz` none of them did.
- SEL-172 says S13 to S15 and S17 cannot change outcome (the test process reaches them itself), and the other seeds are
  not reached through a session's children. Only S16's row is stale.

## What the task does instead

1. **The seeds' failing-file sets are the current tree's.** Either re-judge S16 on this branch's base with
   `docs/evidence/sel163/tools/seeds.py` (S16 alone on, failing files assigned as SEL-169 section 6.1 did), or take
   S16's set as `test_sel034` plus the 7 files above. Say which in `budget_replay.md`. Do not use SEL-169's S16 row as it
   stands: with one catching file, a budgeted set would count S16 as missed unless it holds `test_sel034`, which
   understates what the budget catches.
2. **The four load-only files are not catches.** Under Luo et al. 2014's taxonomy (SEL-169 note, section 7 table) they
   are load-sensitive. Record them beside the table and count them in neither column.
3. **A clone needs two things from SEL-172 step 5** if the experiment runs tests there. First, fetch
   `git fetch origin 'refs/seldon/*:refs/seldon/*'` (else `test_go`, `test_qc_chart` and `test_sel114_promotion` fail
   with `StoreMissing`). Second, set aside `test_sel063_part_b` (location-dependent) and
   `test_dispatch_first_article::test_plant_a_first_article_pass_continues_the_loop` (a timing race under load) as
   baseline failures, the way `seeds_judged.json` already lists `baseline_unattributed`.
4. **ADDENDUM 01 section 1.2's failure history.** The gate records hold failures that are load flakes, not faults
   (SEL-172 names `test_dispatch_first_article`, and four files that passed on retry). Where "failed last time" feeds
   the always-run set (R31) or the ranking, state how a load flake in that history is treated, from what the held
   sources say (Elbaum 2014, Memon 2017); if they do not settle it, mark it "requires verification".
