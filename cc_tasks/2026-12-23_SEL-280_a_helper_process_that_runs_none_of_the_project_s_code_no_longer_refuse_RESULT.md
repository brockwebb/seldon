# RESULT: SEL-280, a helper process that runs none of the project's code no longer refuses the whole reach table

**The cause is fixed.** All seven of factory's Hive test files now give rows the table accepts, and a table was written
from them in a scratch clone. Factory's own table is still the old one: its next scheduled run, on a release with this
fix, makes the new one.

Recall used: seldon:2026-12-23_SEL-277_seldon_s_reach_table_is_recorded_again_a_test_that_runs_an_interpreter_RESULT, seldon:2026-12-18_SEL-267_filing_38940c97_is_answered_the_recorder_runs_under_the_projects_declared_interpreter_and_fails_without_coverage_RESULT, seldon:2026-12-22_SEL-274_a_gate_counts_only_what_ran_and_a_record_accepts_only_what_was_read_RESULT

**Failure class:** coverage_unavailable | seen before: 1 (seldon:SEL-277) | cause: `sitecustomize._start_coverage` wrote `no_coverage` for every interpreter without coverage.py, whether or not that process ran project code, and `table_from_checkpoint` then refused the whole table (record: factory .git/seldon/events.jsonl gate_reach_recorded of 2026-12-21T06:36, 2026-12-22T07:00 and 2026-12-23T08:13; docs/evidence/helper_without_coverage/before.txt) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What was found

The reading in the task is right, and is now measured. In `test_hive.py` and `test_fac60.py` two processes each ran
without coverage.py: `msgboard init` and `msgboard serve`. They ran 161 and 512 code files, none of them factory's, and
started no other process (`before.txt`). The two rows were not short.

## What changed

- **The hook** (`gate_reach_hook/sitecustomize.py`) now writes down each code file that a process without coverage.py
  runs, from Python's `exec` audit event. That event also covers imports from a cached `.pyc`.
- **The driver** (`gate_reach._reads`) refuses the row when one of those files is project code. It decides with
  `_relname`, the function that fills the row, so the two cannot disagree. This covers `code_roots`, `copies` and also
  `copy_roots`, which the task did not name but the table measures.
- **When the hook cannot tell, the row is still refused.** That includes a helper that starts another process without
  the recorder's environment.
- **An accepted row names the helper's interpreter** in a new field, `helpers`. A refusal now names the project files
  that ran.

No file, project or interpreter is exempt by name.

**One existing test changed.** SEL-277's test of an unmeasured child ran `-c pass`, which runs no project code and is now
accepted. It runs `pkg.child` instead and is still refused. That file is not in the task's Touches.

## Evidence

| Check | Result |
|---|---|
| New test file before the fix (`red.txt`) | 18 failed, 2 passed |
| New, SEL-267's and SEL-277's test files after (`green.txt`) | 32 passed |
| Seven other test files that use the recorder or its table | 161 passed |
| Factory's seven files on the fixed code (`after.md`) | 0 of 7 refused, all their tests pass, table written |

Only the three cases of an accepted helper failed for the fault itself. The refusal cases were refused before too; they
failed because they read the new row fields. The full suite was not run here; the merge gate selects its own tests.

## What the new recorder version costs

The version changed, from `82ac04201892` to `df64e9c52664`, so each project's table is re-recorded once.

| Project | Its table now | Extra cost of this change |
|---|---|---|
| factory | made by an older version, past its age limit | none: it needs a new table anyway (7 to 19 min in its last three runs) |
| seldon | made by an older version | none, unless it re-records before taking this release (then 55 to 80 min again) |
| squiddy | made by the version before SEL-274's | none, on the same condition (then about 36 min again) |

Until a project's re-record finishes, its plans that need the table are full gates, as they are now.

## Ruling amended

AD-034-R30, by AD-034 ADDENDUM 47, Amendment 47.1. SEL-267's rule was in the code and in no ruling, so the amendment
states it and its limit. `seldon decision check` is clean. `seldon prior-art verify` exits 2 on 10 old receipts, all in
other addenda; none is in this one.

## Still not seen

A Python child started with `-I`, `-S` or `-E` does not load the hook, so the recorder cannot see it in any process.
Before this change, such a child of a coverage-less helper was refused only because its parent was. None was seen in the
two factory files that were traced.

## What to watch

Factory's first `gate_reach_recorded` event after factory's link moves to a release with this fix reads `recorded`. If it
reads `not_recorded`, its `reason` names the test file and the project code that ran unmeasured. This is not proven yet:
seven of factory's 319 files were recorded here, and the other 312 rest on its run of 2026-12-23, which refused only
these seven.
