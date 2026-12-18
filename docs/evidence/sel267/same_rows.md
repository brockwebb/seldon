# SEL-267 step 3: seldon's own recording comes out the same

**Claim.** The change (the declared interpreter, the coverage probe, the hook's `no_coverage` line) leaves the rows of a
project that declares no `dispatch.stations.interpreter` unchanged. Seldon declares none, so its units still run under
the interpreter running seldon.

**Prediction, written before the run.** 16 of 16 units' rows equal in `reach`, `reads` and `lists` (seconds are
timing and are not compared), and every after-row's `no_coverage` empty. Refuted by any unit whose row differs or
whose `no_coverage` names an interpreter.

**Method** (`tools/`, run 2026-12-18 ~11:45 EST on this machine, anaconda python 3, coverage 7.13.4):

1. `tools/sel267_pick.py`: 12 test files drawn with seed 267 from the committed table's (`state/reach_table.json.gz`,
   recorded on b44dbc6a) units that ran under 12 s; `tools/sel267_pick2.py`: 4 more, same seed, among units under 40 s
   whose row reaches a `scripts/` file (they start a Python child, where the hook and coverage's process start-up run).
2. `tools/sel267_same.sh "<units>"`: one clone of this repository at d0cb5524 (main before this task) is the recorded
   tree for both runs, so the code under test is identical. `before` runs `python -m seldon.core.gate_reach record`
   from that clone's own `seldon/` (the recorder before the change); `after` runs it from this branch's `seldon/`.
   Both read the clone's `seldon.yaml` (`coverage_map.record`, workers 5) with `--only <units>` and
   `--env-primary $SELDON_PRIMARY_CHECKOUT` (for `.env`), and write a table.
3. `tools/sel267_cmp.py table_before.json.gz table_after.json.gz`: unit by unit, `reach`, `reads`, `lists`.

**Actual.** Both runs exit 0, 16 units, 0 failures, 424 (file, function) rows each. The recorder versions differ
(edc2b555eda8 before, 43dbc503340d after: the hook's bytes changed), as they must.

| unit | (file, function) pairs | reads | lists | rows equal | differing fields |
|---|---:|---:|---:|---|---|
| `tests/test_a_parts_plain_list_checks_are_read_and_a_part_with_none_opens_no_huddle.py` | 130 | 3 | 0 | yes | - |
| `tests/test_a_premise_wait_date_is_its_checks_date.py` | 69 | 3 | 0 | yes | - |
| `tests/test_a_recurring_class_holds_build_launches_but_not_its_fix.py` | 205 | 4 | 0 | yes | - |
| `tests/test_cc_orphan_supersede_migration.py` | 130 | 4 | 0 | yes | - |
| `tests/test_dispatch_concurrency.py` | 150 | 4 | 0 | yes | - |
| `tests/test_paper_qc.py` | 91 | 5 | 0 | yes | - |
| `tests/test_projects_discovery.py` | 76 | 3 | 0 | yes | - |
| `tests/test_sec001_rewrite.py` | 71 | 3 | 0 | yes | - |
| `tests/test_sel014r_replay_script_checkpoint.py` | 76 | 6 | 0 | yes | - |
| `tests/test_sel037_worktree_links_exports.py` | 66 | 3 | 0 | yes | - |
| `tests/test_sel083_held_reservation_remedy.py` | 207 | 4 | 0 | yes | - |
| `tests/test_sel086_part_a.py` | 153 | 3 | 0 | yes | - |
| `tests/test_sel119_zero_finish_baseline.py` | 77 | 3 | 0 | yes | - |
| `tests/test_seldon_yaml_switches_red_alone_on.py` | 81 | 4 | 0 | yes | - |
| `tests/test_task.py` | 126 | 4 | 0 | yes | - |
| `tests/test_testdb.py` | 68 | 3 | 0 | yes | - |

**16 of 16 units' rows equal.** The after checkpoint's 16 rows all carry `no_coverage: []`. The prediction stands.

**What this does not show.** 16 of 389 units. A seldon test that starts a Python WITHOUT coverage.py (none found:
`grep -rln "venv.create\|-m venv\|EnvBuilder" tests/` names two files, and both only hold the word in a config string)
would now make seldon's scheduled recording `not_recorded` with `coverage_unavailable` in its reason, instead of a
short row. That direction is safe: the committed table stays, ages, and plans go full. The monitor is below.

**Monitor.** Each scheduled run's `gate_reach_recorded` event (`seldon_events.jsonl`, `seldon dispatch status`) carries
`outcome`, `reason` and now `interpreter`. The number that shows the fix did what it claimed: the count of scheduled
runs whose outcome is `not_recorded` with `coverage_unavailable` in the reason, per project. Predicted 0 for seldon;
for squiddy, 0 once its return task adds coverage.py, and its first `recorded` table equal row for row to SQ-230's.
