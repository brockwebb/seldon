# SEL-268: seldon's own rows are unchanged when nothing was dropped

Task step 4 (`cc_tasks/2026-12-20_SEL-268_..._unchanged_code.md`): re-record a sample of seldon's test files before
and after the change, and compare the rows.

## Method

- **Sample.** 12 of seldon's 389 test files, picked from the committed table (`state/reach_table.json.gz`, recorded on
  `b44dbc6a`). The pick is every k-th unit, by recorded seconds, among units that took 2 to 8 s
  (`tools/sel268_pick.py`). No seed: the pick is deterministic from the table.
- **Two recordings.** `tools/sel268_same_rows.sh` clones this worktree at `6297d7b5` into `/tmp` and records the
  sample there with this branch's recorder: `python -m seldon.core.gate_reach record --only ... --env-primary
  $SELDON_PRIMARY_CHECKOUT --no-carry`, seldon.yaml's own record settings, 5 workers. It then commits a change to one
  document only (`149a860a`) and records the sample again. Both recordings are recorder `43dbc503340d`, so the carry
  rule's recorder check is met and the carry path really runs. Against the committed table it would not run, because
  that table is recorder `edc2b555eda8` (`recorder_changed`).
- **Three tables from the second recording's checkpoint** (`tools/sel268_compare.py`):
  - `A_old`: main's `table_from_checkpoint`, the primary checkout's code, run in a child with `PYTHONPATH` set to the
    primary;
  - `C_new`: this branch's, with no previous table;
  - `B_new`: this branch's, with the first recording's table as `previous` and the clone as `tree`.

Prediction, stated before the run: `A_old` and `C_new` are byte-identical. `B_new`'s rows equal `A_old`'s wherever the
first recording reached nothing the second did not. Any pair in the first recording but not the second is carried into
`B_new` and named in `carried`, because the only file that changed between the two commits is a document no unit
reaches.

## Result (2026-12-20, 11 s per recording)

```
first recording commit 6297d7b5a22346a95368511adb9f0eff6c1bacb6, second 149a860ad6ae193c259cd90dca8a9e835867ef23, recorder 43dbc503340d (both)
A_old (main's code) and C_new (this branch, no previous table) byte-identical: True
B_new carry block: {"from": "6297d7b5a22346a95368511adb9f0eff6c1bacb6", "pairs": 0, "reason": null, "units": 0}
```

| unit | pairs, first | pairs, second (A) | in first not second | carried into B | B row == A row | B reach == A reach + carried |
|---|---|---|---|---|---|---|
| `tests/test_a_round_whose_only_difference_is_volatile_output_reads_as_no_progress.py` | 216 | 216 | 0 | 0 | True | True |
| `tests/test_dotenv.py` | 66 | 66 | 0 | 0 | True | True |
| `tests/test_gate_record_rule.py` | 70 | 70 | 0 | 0 | True | True |
| `tests/test_sel043_release_rows.py` | 68 | 68 | 0 | 0 | True | True |
| `tests/test_sel110_check_shell_syntax.py` | 149 | 149 | 0 | 0 | True | True |
| `tests/test_sel119_zero_finish_baseline.py` | 77 | 77 | 0 | 0 | True | True |
| `tests/test_seldon_yaml_switches_red_alone_on.py` | 81 | 81 | 0 | 0 | True | True |
| `tests/test_state.py` | 73 | 73 | 0 | 0 | True | True |
| `tests/test_std001_tracked_dirs.py` | 124 | 124 | 0 | 0 | True | True |
| `tests/test_templates.py` | 69 | 69 | 0 | 0 | True | True |
| `tests/test_testdb.py` | 68 | 68 | 0 | 0 | True | True |
| `tests/test_the_push_fold_keeps_a_rehit_line.py` | 99 | 99 | 0 | 0 | True | True |

**12 of 12 rows are equal** (`reach`, `reads`, `lists`, `seconds`; no `carried` key). 1,160 (file, function) pairs per
recording, 368 distinct rows. `A_old` and `C_new` are byte-identical, so the change alters nothing when no previous
table is given. The prediction held. No unit in this sample shows flaky coverage between two back-to-back recordings,
so on seldon the rule's carry is 0 here.

The case where a pair *is* dropped and carried is covered by the scaffold test
(`tests/test_sel268_a_re_record_keeps_reach_a_faster_run_dropped.py`) and by the replay over squiddy's record
(`README.md` section 5).
