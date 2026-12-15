# RESULT: SEL-258, filing 6321c318 is answered: a return is not sequenced after a task whose launch premise waits for a later date, and a pass that launches nothing names the tasks it holds behind a predecessor

**The decision.** A task whose `at: launch` check premise names a date after the return's own date cannot launch
before that date. So `latest_open` no longer picks it as a return's `After`, as SEL-052 passes over a FUTURE task. It
takes the next open task, or None when there is no other.

The premise is read from the task file the graph names (`source_file`), with station (a)'s `parse_premises` and
`premise_until`. No new regular expression is used, and the check is not run. A live wait is still chosen:
- a date today or earlier;
- a launch premise naming no date;
- a registration-time premise;
- a file not on disk.

A pass that launches nothing because every eligible task's premise waits or is false now prints one line per task it
holds `predecessor_unfinished`, with `waits on <id8> <code> (<state>)` under it. This applies to the serial pass and the
parallel one.

This implements Airflow's `DateTimeSensor` (reschedule mode gates only its own downstream) and Make/Bazel's
order-only-on-declared-inputs. The departure: an existing return is not resequenced. Decision:
`docs/evidence/return_after_dated_wait/decision.md`. Code commit `3088faac`.

Returned to factory as FAC-462 (`e0186d4d`, `factory/cc_tasks/2026-12-15_FAC-462_filing_6321c318_is_answered_a_return_is_not_sequenced_after_a_task_who.md`).
It was filed with this branch's code (`PYTHONPATH=<worktree> python -m seldon cc return ... --to factory`). The
installed seldon's dry run would have written it `After:` FAC-415 (the 2026-12-20 dated wait), which is the defect
itself. This branch wrote `After:` OODA-381, a live open task: the fix, seen on factory's live graph. Filing 6321c318
closes when this task merges.

**Failure class:** predecessor_unfinished | seen before: first | cause: `latest_open` returned the consumer's newest open, non-filing, non-FUTURE task, and `write_return` wrote it as the return's `After`. A task whose `at: launch` premise waits for a later date is such a task, so factory FAC-433 was held behind FAC-415's 2026-12-20 wait, and FAC-434 behind FAC-433. The serial pass's `nothing launched: every eligible task has a false premise` return printed no refusal lines, so neither was named (reproduced red: `docs/evidence/return_after_dated_wait/red.txt`) (record: seldon/core/returns.py:544 before this change, cc_tasks/2026-12-14_filing_from_factory_a_return_is_sequenced_after_a_task_whose_premise_w.md:8) | change: removes the cause

Recall used: seldon:2026-12-04_SEL-137_filings_0cb59fb7_and_de4c18d2_are_answered_a_task_whose_premise_waits_gives_its_slot_to_the_next_task_in_the_same_parallel_pass_RESULT, seldon:AD-038-R27, seldon:LESSON-004

## What changed

- **`seldon/core/returns.py`**
  - New `dated_wait_until(root, source_file, today)`.
  - `latest_open(driver, database, root, *, today=None)` skips a dated wait.
  - `write_return` passes the consumer's root and the return's own date.
- **`seldon/commands/dispatch.py`**
  - New `_held_behind_predecessor_lines` / `_echo_held_behind_predecessor`, which are `_refusal_lines` limited to
    `predecessor_unfinished` candidates.
  - These are printed after the serial pass's early `nothing launched` line.
- **`seldon/commands/dispatch_worktree.py`**: the same is printed after the parallel pass's early `nothing launched`
  line.
- **`tests/test_a_return_is_not_sequenced_after_a_dated_wait.py`**: 8 tests. They need no database: a stand-in driver
  returns the graph's rows, and the task files are real files. The tests cover:
  - a later date is skipped;
  - None when it is the only open task;
  - today and past dates, a dateless launch premise and a registration premise are still chosen;
  - a FUTURE task is still skipped (SEL-052);
  - the held lines' text;
  - both early returns print them. This last one is a wiring check on the source, because a real pass needs Neo4j.
- **`docs/evidence/return_after_dated_wait/`**: `red.txt` (8 failed), `green.txt` (8 passed) and `decision.md`.

The task's Touches named `seldon/core/dispatch.py`. The pass summary is printed in `seldon/commands/dispatch.py` and
`seldon/commands/dispatch_worktree.py`, so those were changed instead. `seldon/core/dispatch.py` is unchanged.

## Verification

- `/opt/anaconda3/bin/python -m pytest tests/test_a_return_is_not_sequenced_after_a_dated_wait.py -q`: 8 passed.
- Against Neo4j (`python -m dotenv -f .env run --`), 58 passed together with the new file:
  - `tests/test_sel052_returns.py`
  - `tests/test_sel013r_answers_files_its_return.py`
  - `tests/test_premise_wait_releases_parallel_slot.py`
  - `tests/test_sel126_return_declares_its_concurrency.py`
  - `tests/test_return_prefix_skips_coordination_lane.py`
- Acceptance: `test -f docs/evidence/return_after_dated_wait/decision.md` passes.

## Not done

- Factory is unchanged. FAC-349, FAC-414, FAC-415, FAC-433 and FAC-434 were not touched.
- A return already written `After:` a dated wait is not resequenced.

## For factory

0. Before acting on this, check that the code is merged:
   `grep -q "def dated_wait_until" ../seldon/seldon/core/returns.py`. That checks a function name, never a commit sha,
   because the dispatcher rebases.
1. Filing 6321c318's first question: a task whose `at: launch` check premise names a date after today is no longer a
   task a return is sequenced after. `seldon cc return` writes the newest open task that is not one, or no `After`
   when none is open. A launch premise with no date, or a date today or past, is still a predecessor.
2. Its second question: a pass that launches nothing now prints, under its `nothing launched: ... false premise` line,
   one line per task held `predecessor_unfinished`, with `waits on <id8> <code> (<state>)`. This happens in serial and
   in parallel mode. FAC-433/FAC-434's shape would have read
   `d8964dc7 predecessor_unfinished: c2 ...` / `waits on 0dd2723a FAC-415 (proposed)`.
3. Existing returns are not resequenced. A return already behind a dated wait still needs `seldon task unprecede`, as
   FAC-446 did. Once this is merged, factory's tick rule that raises a task registered behind a dated wait may be kept
   as a watch or retired; that is factory's call. A new return written `After:` a dated wait would be a defect in this
   change.
