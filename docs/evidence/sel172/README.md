# SEL-172 evidence: every child process a test starts imports the tree under test

Task: `cc_tasks/2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main.md`
(ADDENDA 01 and 02). RESULT: the same stem with `_RESULT.md`.

## Tools

- `tools/experiment.py`: ADDENDUM 01's experiment. It runs SEL-169's 51 `primary_files` test files in a clone, before
  the fix (clone of b2928f0a) and after it (clone of c469e6da). The seed sets are: none; S13 to S16 together; S16
  alone; S17 alone. The seeds are `docs/evidence/sel163/tools/seeds.py`, reused unchanged.
  - `run` is checkpointed per run in `runs.jsonl`.
  - `table` writes the per-file outcome table.
  - `confirm` re-runs each file that went from green to red with the seed alone and then with nothing on
    (`confirm.jsonl`).
- `tools/attribute.py`: whether a seeded run's failures name their seed (`SEL169_SEED_<id>`).
- `tools/primary_files.py`: from the recorder's checkpoint, the units with a non-empty `primary_files`, plus each
  unit's exit.
- `tools/failures.py`: failing cases of recorder units, from their junit.
- `tools/startup_cost.py`: what the child-tree hook adds to a Python child's start-up (median of N interleaved runs).
- The recorder is the packaged one (ADDENDUM 02 item 1), with settings from the clone's `seldon.yaml`
  (`dispatch.gate.coverage_map.record`, 5 workers):
  `python -m seldon.core.gate_reach record <clone> <out> --primary /Users/brock/GitHub/seldon --table <out>/reach_table.json.gz`
  - It ran in a clean clone, at 4547a801 for all 325 units.
  - It ran again with `--only` at cc689a17 for the two units whose test files changed there (the RESULT's step 3
    says why).
  - A first run at c469e6da was stopped and discarded: the sensor's own probe put `seldon/__init__.py` in every row.

## Data

- `data/runs.jsonl`: one line per experiment run (label, seed set, exit, seconds, failing files).
- `data/confirm.jsonl`: the S16 re-runs, one line per (file, state).
- `data/experiment.md`: the per-file table and its summary lines.
- `data/attribution_after_S16.txt`: `attribute.py` over the after/S16 junit.
- `data/startup_cost.txt`: `startup_cost.py . 40` on a quiet machine (load about 6).
- `data/primary_files_after.json`: from the recorder's checkpoint, the units with a non-empty `primary_files`
  (none), and every unit's exit, summary and commit.
- `data/reach_table_after.json.gz`: the table the recorder wrote (row format 2), for the record. It is not the
  scheduled table (`state/reach_table.json.gz`), which R38's run re-records on main.

## Clones

Each clone was made with SEL-169's `tools/make_clone.py`: a `git clone --shared` under `/tmp/sel172/<name>/seldon`,
with the primary's sibling repositories symlinked beside it and its `.env` copied in.
