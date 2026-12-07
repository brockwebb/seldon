# SEL-175 evidence: R38's scheduled run re-records the reach table

**Task:** `cc_tasks/2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current.md`.
**Decision:** `docs/design/AD-034_ADDENDUM_33_the_scheduled_run_on_main_re_records_the_reach_table_after_its_whole_gate_passes.md`
(Amendment 33.1 of AD-034-R38). No tool here makes a model call: tokens 0.

| file | what it is |
|---|---|
| `measurement.md` | step 2: the scheduled gate's wall time and one whole recording's, and the instrument check |
| `seed_check.md`, `data/seed_check.json` | the stop condition: SEL-169's 22 real seeds against the new table (22 caught, 0 missed) |
| `data/gate_walls.json` | the full gates on record, from the event store (`tools/gate_walls.py`) |
| `data/compare_tables.json` | this table against SEL-171's, per test file (`tools/compare_tables.py`) |
| `data/record_progress.txt` | the recording's progress log (pilot, progress every 60 s, end lines, the retry call) |
| `tools/setup_measure.py` | the measurement's clone of `38a53fb0` and the snapshot of this branch's recorder |
| `../../../state/reach_table.json.gz` | the table `seldon.yaml` now names, recorded on `38a53fb0` |

## How each was made (in order)

1. `python docs/evidence/sel175/tools/setup_measure.py . 38a53fb0` (a shared clone of main's commit at
   `/tmp/sel175/rec/seldon`, siblings linked, `.env` copied; a snapshot of this branch's recorder at `/tmp/sel175/src`).
2. With `PYTHONPATH=/tmp/sel175/src/seldon`: `python -m seldon.core.gate_reach record /tmp/sel175/rec/seldon
   /tmp/sel175/out --primary "$SELDON_PRIMARY_CHECKOUT" --env-primary /tmp/sel175/rec/seldon --config
   /tmp/sel175/src/seldon/seldon.yaml --table /tmp/sel175/reach_table.json.gz` (3,960 s, 322 units, 0 errors).
3. The same line with the worktree's recorder (the in-run retry added; the hook, and so the recorder version
   `edc2b555eda8`, unchanged) and `--table /tmp/sel175/reach_table2.json.gz`: it re-ran the 7 units that had exited
   non-zero (451 s) and wrote the table, copied to `state/reach_table.json.gz`.
4. `python docs/evidence/sel175/tools/compare_tables.py docs/evidence/sel171/reach_table.json.gz state/reach_table.json.gz
   /tmp/sel175/out/checkpoint.jsonl /tmp/sel175/out/progress.log docs/evidence/sel175/data/compare_tables.json`.
5. `python docs/evidence/sel171/tools/seed_check.py <worktree> /tmp/sel175/seeds docs/evidence/sel175/data/seed_check.json`.
6. `python docs/evidence/sel175/tools/gate_walls.py > docs/evidence/sel175/data/gate_walls.json`.

## Re-recording by hand

R38's scheduled run does it after each passing gate (`seldon gate main` runs that by hand). Without it, in a clean
checkout of main: `python -m seldon.core.gate_reach record . /tmp/reach --primary . --table state/reach_table.json.gz`
(re-running the same line resumes), then commit the table alone.
