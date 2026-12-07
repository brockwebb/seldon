# SEL-171 evidence: the merge gate plans a code change from the recorded reach table

**Task:** `cc_tasks/2026-12-06_SEL-171_the_merge_gate_selects_tests_for_a_code_change_from_the_recorded_reach_table_as_sel169s_note_sets_out.md`.
**Decision:** `docs/design/AD-034_ADDENDUM_32_a_code_change_runs_the_tests_the_recorded_reach_table_says_reach_it.md`
(Amendments 32.1 to 32.3 of AD-034-R30 to R32). **Governing note:** SEL-169's
(`docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`).
No tool here makes a model call or runs a test: tokens 0.

| file | what it is |
|---|---|
| `reach_table.json.gz` | the table `seldon.yaml` names: SEL-169's row format 2 recording on 5c86077 (321 test files), in the planner's format |
| `red_on_main.txt` | Part A step 2: the new tests, red on main with only the table reader added |
| `seed_check.md`, `data/seed_check.json` | Part B step 3: SEL-169's 25 seeds planned by the built planner (22 real: 22 caught, 0 missed files) |
| `replay.md`, `data/replay_built.json` | Part B step 4: SEL-169's 7 days of merges planned by the built planner, beside reading C |
| `data/per_file_seconds.json` | test-seconds per test file from SEL-169's whole-suite junit of 2026-12-06 (the replay's weights) |
| `tools/make_table.py` | recorder checkpoint to planner table (`gate_reach.write_table`) |
| `tools/seed_check.py` | the seed check (SEL-169's seed edits, SEL-169's judged failing files, `gate_plan.plan`) |
| `tools/replay_built.py` | the replay |
| `tools/per_file_seconds.py` | `data/per_file_seconds.json` from a junit |
| `tools/report_md.py` | `seed_check.md` and `replay.md` from the two JSON files |

## How each was made (in order)

1. `python docs/evidence/sel171/tools/make_table.py /tmp/sel169/reach_v2_final2.jsonl docs/evidence/sel171/reach_table.json.gz`
   (the checkpoint is SEL-169's row format 2 recording after `reads_rebuild.py`; 321 units, 2,995 function rows).
2. `python docs/evidence/sel171/tools/per_file_seconds.py /tmp/sel169/full.junit.xml docs/evidence/sel171/data/per_file_seconds.json`.
3. `python docs/evidence/sel171/tools/seed_check.py <worktree> /tmp/sel171/seeds docs/evidence/sel171/data/seed_check.json`.
4. `python docs/evidence/sel171/tools/replay_built.py <worktree> /tmp/sel171/replay docs/evidence/sel171/data/replay_built.json`.

## Re-recording the table by hand (until SEL-175 puts it in R38's scheduled run)

The table goes stale `max_age_s` (two days) after the commit it was recorded on; every code change is then full again.
To re-record it on main's head, in a shell in a clean checkout of main (about 90 minutes at 5 workers, no model calls):

1. `python docs/evidence/sel163/tools/make_clone.py . /tmp/reach/rec`
2. `python docs/evidence/sel163/tools/reach_run.py /tmp/reach/rec/seldon /tmp/reach/out --primary "$PWD"`
   (re-running the same line resumes; it is checkpointed per test file)
3. `python docs/evidence/sel163/tools/reads_rebuild.py /tmp/reach/out/checkpoint.jsonl /tmp/reach/out/cov /tmp/reach/rec/seldon /tmp/reach/out/rebuilt.jsonl`
4. `python docs/evidence/sel171/tools/make_table.py /tmp/reach/out/rebuilt.jsonl docs/evidence/sel171/reach_table.json.gz`
5. Commit the table as its own task (a change to the table is in the forced set, so that task's gate is full).
