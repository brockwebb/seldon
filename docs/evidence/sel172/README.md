# SEL-172 evidence: every child process a test starts imports the tree under test

Task: `cc_tasks/2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main.md`
(ADDENDA 01 and 02). RESULT: the same stem with `_RESULT.md`.

## Tools

- `tools/experiment.py`: ADDENDUM 01's experiment. It runs SEL-169's 51 `primary_files` test files in a clone, with
  no seed on and with SEL-169's subprocess seeds S13 to S16 on (`docs/evidence/sel163/tools/seeds.py`, reused
  unchanged), before the fix (clone of b2928f0a) and after it (clone of c469e6da). It is checkpointed per run in
  `runs.jsonl`. `table` writes the per-file outcome table.
- The recorder is the packaged one, `python -m seldon.core.gate_reach record <clone> <out> --primary
  /Users/brock/GitHub/seldon --table <out>/reach_table.json.gz` (ADDENDUM 02 item 1), run in a clean clone of
  c469e6da, with settings from that clone's `seldon.yaml` (`dispatch.gate.coverage_map.record`, 5 workers).

## Data

- `data/runs.jsonl`: one line per experiment run (label, seed set, exit, seconds, failing files).
- `data/experiment.md`: the per-file table and its summary lines.
- `data/primary_files_after.json`: from the recorder's checkpoint, every test file whose row has a non-empty
  `primary_files`, with the files (expected: none), and the row counts.
- `data/reach_table_after.json.gz`: the table the recorder wrote (row format 2), for the record. It is not the
  scheduled table (`state/reach_table.json.gz`), which R38's run re-records on main.

## Clones

Each clone was made with SEL-169's `tools/make_clone.py`: a `git clone --shared` under `/tmp/sel172/<name>/seldon`,
with the primary's sibling repositories symlinked beside it and its `.env` copied in.
