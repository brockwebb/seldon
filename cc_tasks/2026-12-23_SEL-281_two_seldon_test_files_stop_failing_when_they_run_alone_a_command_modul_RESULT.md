# RESULT: SEL-281, both test files pass when they run alone

**Both faults are fixed.** Each file, run alone in a fresh process, passed five times out of five. Before the change each
had failures when run alone.

Recall used: seldon:2026-12-23_SEL-277_seldon_s_reach_table_is_recorded_again_a_test_that_runs_an_interpreter_RESULT, seldon:LESSON-004

**Failure class:** tests/test_a_false_shell_check_is_a_failure.py | seen before: first | cause: `seldon.commands.dispatch_stations` could not be the first command module imported: it imported `dispatch`, whose last lines import `dispatch_worktree`, which reads `ST.holder_inspector` before `dispatch_stations` has defined it (record: seldon seldon/commands/dispatch_worktree.py:103; docs/evidence/tests_that_fail_alone/red.txt) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.
**Not run:** the full suite (the merge gate selects its own tests).

## What was wrong in each

**The import** (`tests/test_a_false_shell_check_is_a_failure.py`). Three command modules imported each other in a circle,
and it only worked if `dispatch_stations` was not the first one in. `dispatch_stations` needed `dispatch` only for the
click group its commands register on, the actor name and the clock. The group and the actor name now live in a small new
module, `seldon/commands/dispatch_root.py`, which imports no other command module. The clock is imported where it is used.
`SUPERVISOR_INSPECTOR` is still the holder's inspector, and `stations_live()` reads it as before.

**The race** (`tests/test_dispatch_first_article.py`). The test inspected once after 0.3 s, before a cold process had
written its record. It now waits for the `first_article` record. The wait is bounded at 60 s and fails naming the record.
The same helper had the opposite race: the session gives up after three polls of 0.5 s, so a slow inspection would have
failed the test too. The session's pause now lasts until the inspection has ended. Two tests use the helper; the file's
other three do not wait on another thread.

## Evidence

- **The new test** imports each of the command modules first, in its own process. Before the fix only `dispatch_stations`
  failed (1 failed, 40 passed); now 42 pass. No module fails for another cause.
- **Before and after:** `red.txt` and `green.txt` in `docs/evidence/tests_that_fail_alone/`.
- **Related tests:** 42 files that reach the changed modules, 813 passed, 0 failed.

## One file outside the declared Touches

`seldon/commands/dispatch_root.py` is new and is not in the task's `Touches` line. Breaking the circle needed a module that
none of the three declared ones imports back.
