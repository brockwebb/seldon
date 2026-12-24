# SEL-289 Part A step 6: the real recording of 2026-12-23, replayed

The checkpoint of the scheduled run on `1f1939947339` was still under the primary's `.seldon/reach_record/`. It was
copied to `/tmp`, and the table was built and planned from in a scratch clone (`tools/replay.py`). Nothing was written
into the primary.

| | the run of 2026-12-23, as it happened | the same checkpoint, with this change |
|---|---|---|
| rows written | 0 (`not_recorded`) | 408 of 409 |
| left out | the whole table | 1, `tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py` |
| a one-file change to `seldon/core/filing_look.py` (012ad7df) | n/a: the committed table was stale | scoped, 25 of 416 test files |
| a one-file change to `seldon/core/prior_art.py` (cb4efce7) | n/a: the committed table was stale | scoped, 296 of 414 test files |

The left-out file is in both selections. The other files that ran for want of a row are newer than the recording.

- The plans were made with no gate history (`events=[]`), so the budget took no file out: a file with no run on record
  always runs. A real merge gate has a history and may leave some for the scheduled run.
- Only the changes under `seldon/core/` of each commit were planned, without its tests or documents.
- `held_reach` is empty here because the committed table is from an older recorder (`recorder_changed`), whose pairs are
  never reused. The tests cover the case where it is not.

## Output

```
checkpoint: commit 1f1939947339, 409 rows, 409 units, recorder ['df64e9c52664']; this recorder df64e9c52664
previous table: commit b44dbc6a5097, recorder edc2b555eda8, 389 units
table: 408 test files written, 3529 (file, function) rows, 512354 bytes; carry {'from': 'b44dbc6a5097011a58662d6fd7d502a64ea3ccad', 'pairs': 0, 'reason': 'recorder_changed: the previous table was made by recorder edc2b555eda8, this one is df64e9c52664; a changed instrument reuses no old row', 'units': 0}
left out (refused_rows): {'tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py': "coverage_unavailable: ran under ['/opt/anaconda3/bin/python'] without coverage.py: tests/sel172_child_tree/sitecustomize.py"}
held for their return (held_reach): {}

change 012ad7df: fix(SEL-285): the look at filing searches a title that holds a double quote, and names a graph that refused
  changed ['seldon/core/filing_look.py']
  tier scoped: scoped: reach
  selected 25 of 416
  reach.paths {'seldon/core/filing_look.py': {'by': ['functions', 'source_read'], 'skipped': 5, 'tests': 18}}
  always run, not in the table: {'tests/test_a_declared_reader_runs_for_a_new_settings_file.py': 'newer than the recording', 'tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py': 'left out', 'tests/test_a_receipt_that_passed_on_a_release_passes_on_it_again.py': 'newer than the recording', 'tests/test_a_tasks_scratch_goes_when_its_task_ends.py': 'newer than the recording', 'tests/test_an_answer_no_one_acts_on_starts_no_session.py': 'newer than the recording', 'tests/test_an_expired_sign_in_after_a_sleep_resumes.py': 'newer than the recording', 'tests/test_each_test_gets_its_own_scratch_home.py': 'newer than the recording'}
  budget: 1000 s, selected 1367.8 s, planned 1367.8 s, left for the scheduled run 0

change cb4efce7: fix(SEL-282): a graph receipt is judged under the segment rule its search ran under
  changed ['seldon/core/prior_art.py']
  tier scoped: scoped: reach
  selected 296 of 414
  reach.paths {'seldon/core/prior_art.py': {'by': ['functions', 'names', 'source_read'], 'skipped': 28, 'tests': 292}}
  always run, not in the table: {'tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py': 'left out', 'tests/test_a_tasks_scratch_goes_when_its_task_ends.py': 'newer than the recording', 'tests/test_an_expired_sign_in_after_a_sleep_resumes.py': 'newer than the recording', 'tests/test_each_test_gets_its_own_scratch_home.py': 'newer than the recording'}
  budget: 1000 s, selected 22925.8 s, planned 22925.8 s, left for the scheduled run 0
```
