# RESULT: SEL-288, SEL-280's last test no longer spoils its own recording

**The cause is fixed.** The test file, recorded alone, now gives a row the table accepts, and a table was written from
it. Seldon's own table is still the one of 2026-12-18: the next scheduled run makes the new one.

Recall used: seldon:2026-12-23_SEL-280_a_helper_process_that_runs_none_of_the_project_s_code_no_longer_refuse_RESULT, seldon:2026-12-23_SEL-277_seldon_s_reach_table_is_recorded_again_a_test_that_runs_an_interpreter_RESULT

**Failure class:** coverage_unavailable | seen before: 2 (seldon:SEL-277, seldon:SEL-280) | cause: `test_the_hook_does_nothing_new_when_it_is_not_recording` left the recorder's variables out of its child's environment, and while the file was itself being recorded the outer hook gave them back, so a python without coverage.py ran `tests/sel172_child_tree/sitecustomize.py` under the outer recording and the row was refused (record: seldon .git/seldon/events.jsonl gate_reach_recorded of 2026-12-23T22:18; docs/evidence/recording_of_the_hook_test/before.txt and red.txt) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What changed

One test, in `tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py`. Nothing under `seldon/`
changed, and the recorder's version is still `df64e9c52664`.

- The test's child now names any of the recorder's variables it was started with, and the test asserts there are none.
- The child is started through `GR._UNMEASURED_SH`, as `coverage_probe` starts its own, so the variables are taken off
  inside the child's process.

## Evidence

The file recorded alone in scratch clones, on 2026-12-24 (`docs/evidence/recording_of_the_hook_test/`):

| Version of the test | Its tests | Its row |
|---|---|---|
| base, 6151caec (`before.txt`) | 20 passed | refused: `no_coverage`, ran `tests/sel172_child_tree/sitecustomize.py` |
| the new assertion alone (`red.txt`) | 1 failed, 19 passed | refused, same reason; the child had five of the six variables |
| the fix, committed as e9b55769 (`after.txt`) | 20 passed | accepted, and a table was written |

The accepted row holds as many (file, function) pairs as the refused one, 112. Outside a recording the file also passes
(20 passed).

## The same shape elsewhere (step 4)

No other test file has it, so nothing else was changed.

- **By reading:** the only other tests that start an interpreter without coverage.py are SEL-267's file and
  `test_a_nested_recording_does_not_spoil_the_outer_one.py`. Both hand it to the recorder, or to a unit inside a nested
  recording. `test_sel172_a_tests_child_imports_the_tree_under_test.py` builds a small environment for its children, but
  they have coverage.py.
- **By the record:** the scheduled run of 2026-12-23 kept 409 rows, and this file's is the only one refused.
- **Files newer than that run:** the 16 test files added or changed since were recorded here. All 16 rows are accepted
  (`files_since_the_scheduled_run.txt`).

## What to watch

Seldon's next `gate_reach_recorded` event reads `recorded`. If it reads `not_recorded`, its `reason` names the test file.
It is not proven until then: no full recording was made here, as the task asks, and a test file merged after this task's
base has not been recorded.
