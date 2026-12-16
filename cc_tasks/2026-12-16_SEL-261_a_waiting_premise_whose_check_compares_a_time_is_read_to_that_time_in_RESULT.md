# RESULT: SEL-261, a waiting premise whose check compares a time is read to that time, in the zone its check runs in, and registration says when a dated check's moment cannot be read

**Task:** 76a968ec. **Branch:** `worktree-quizzical-foraging-swing`. **Part A:** done (commit `d64d559a`).
**Date:** 2026-12-16 (UTC). No addenda (globbed).

Recall used: seldon:2026-12-13_SEL-247_filing_4eb6980e_is_answered_a_waiting_premise_s_date_is_its_check_s_date_RESULT, seldon:2026-12-15_SEL-258_filing_6321c318_is_answered_a_return_is_not_sequenced_after_a_task_whose_premise_waits_for_a_later_date_RESULT, seldon:LESSON-004

- SEL-247's RESULT: kept its order (the command before the statement) and its rule (the latest value in one text),
  and its five tests were copied unchanged into the new file.
- SEL-258's RESULT: `latest_open(today=)` and its tests pass a whole day, so `dated_wait_until` still takes a `date`,
  read as the end of that local day, and `write_return` now passes the moment.
- LESSON-004: every compound shell command was written to a `/tmp` script and run as one command.

## What changed

- **`premise_until`** (`seldon/core/stations.py`) now answers two forms:
  - a bare `YYYY-MM-DD` when the check compares a whole day in the machine's zone, as before;
  - an RFC 3339 moment with its offset (`2026-12-16T18:03:00Z`) when the check compares an hour or a minute
    (`date +%Y%m%d%H`, `%H%M`, `%H%M%S`), or a whole day under `date -u`, which gives UTC midnight.

  Details:
  - The command is read in UTC only when its `date` runs in UTC: `-u`, `--utc`, `--universal`, or `TZ=UTC`/`GMT`.
    Otherwise the moment carries the machine's offset.
  - A compact value with an hour is read only from a command that runs `date +`. A 12-digit number in any other
    command is not a time.
  - An ISO moment in the text keeps the offset it was written with. One written with no offset is read in the
    machine's zone (RFC 3339 section 4.4), as factory reads a bare date (FAC-465).
  - An impossible hour is not read.
  - SEL-247's rules hold. The command is read before the statement, and the latest value in one text is taken, with
    days and moments compared as moments.
  - `until_moment` reads either answer back as an aware moment.
- **`returns.dated_wait_until`** compares each answer with the moment of the return, so a wait later the same day
  still counts. `write_return` passes `latest_open(now=...)`. A `date` given as `now`, SEL-258's form, is read as the
  end of that local day, so a bare date waits exactly when it falls after that day.
- **`stations.premise_wait_expired`** keeps a given offset, and reads `Z` on Python 3.10. A bare date still counts
  from UTC midnight, as it has since SEL-070. The task asked only for the offset, so that was left alone.
- **Registration** (`cc._register_task_file`) prints one line, `undated_wait: line N: ...`, from
  `stations.undated_wait_lines`. It prints it for each `at: launch` check whose command runs `date +` and for which
  `premise_until` answers None. It refuses nothing, and a filing is skipped. Tests cover both the line and its
  absence.
- **The other users in `seldon/commands/dispatch.py`** only print or record the value; none was changed. They are
  `dispatch status`'s `waiting` line (1202), `_premise_timeouts`'s rows (4373), and `_premise_wait`'s record and line
  (4390-4391). Line 4418 passes the value to `premise_wait_expired`, which is changed above.

## Evidence (`docs/evidence/premise_until_time/`)

- `red.txt`: the new test before the change. **16 failed, 9 passed.** The 9 that passed are SEL-247's copied cases,
  the impossible-hour and 12-digit cases (the old reader gave None for them too), and the absence cases.
- `hypothesis.md`: written before the change. `before.txt` holds the three tools' readings at base `1713432e`.
- `after.txt` and `after.md`: predicted beside actual. Every prediction was met:
  - `forms.py forms`: 0 of 8 premises read as no date (before: 2 of 8). The five local whole days are unchanged, and
    FAC-397 reads `2026-12-13T00:00:00Z`.
  - `replay.py --at 2026-12-16T06:27:33Z`, as it is: FAC-468 is held and the age is 15 s (before: 457 s). Replayed at
    06:48:47Z, no waiting work is read.
  - `dated_wait_until(FAC-468)`: `2026-12-16T18:03:00Z` at 12:00Z; None at 18:03Z and at 18:04Z.
- Not refuted. No local whole-day premise changed, and each of the 8 answers is the first moment its own check passes.
- Tests run with this worktree on `PYTHONPATH` and Neo4j from `.env`: **137 passed in 157.93 s**. The run covered:
  - the new file;
  - `test_a_premise_wait_date_is_its_checks_date.py`, `test_sel065_seven_filings.py`, `test_sel070_part_a.py` and
    `test_premise_wait_releases_parallel_slot.py`;
  - `test_a_return_is_not_sequenced_after_a_dated_wait.py`;
  - `test_sel052_returns.py` and `test_sel013r_answers_files_its_return.py`. These two were added because they drive
    `write_return`.

  The whole suite was not run.
- The stop gate's scoped run first failed 1 of 419: the new test reads `write_return` and `_register_task_file` as
  text (`inspect.getsource`) but was not in `coverage_map.source_readers`
  (`test_sel171_..._is_a_declared_source_reader`). It is now declared in `seldon.yaml` over `seldon/core/returns.py`
  and `seldon/commands/cc.py`. After that, `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`
  passed 29 of 29. Outside the Touches list: `seldon.yaml`, one entry.
- Acceptance checks, run as written: the new test file, **25 passed**; `test -f .../after.md`, exit 0.

## Decided here, with grounds

- **The answer's form follows the task.** A whole local day stays a bare date, so every current reader of a day reads
  it unchanged. Everything else is RFC 3339 section 5.6 with UTC written `Z`, which factory's `premise_until_time`
  already reads (DIAG-012 `consumers.txt`).
- **No register amendment.** AD-038-R27 says a timeout counts from "the date the premise names". This change settles
  how that date is read when it carries a time; it does not change the rule. The task's Touches exclude
  `docs/decisions/`. SEL-247 made the same call.
- **Limits recorded, not built:**
  - A command whose `date` calls run in two zones is read in one zone.
  - Factory's `plan_page.refusal_until` takes the string max of a refusal's `until` values. That misorders two
    moments on the same day with different offsets. No task on disk has more than one dated premise, and factory is
    not this task's to change.

## Failure class

**Failure class:** queue_not_moving:queue_not_moving | seen before: 8 (factory:FAC-256, factory:FAC-344, factory:FAC-429, seldon:SEL-247, factory:FAC-452, factory:FAC-465, factory:FAC-469, factory:FAC-470) | cause: `seldon/core/stations.py` `premise_until` reads a date only when a word boundary follows the day, so a date with a time after it (`2026-12-16T18:03Z`, `202612161803`) is read as no date, and factory's age watch counts a task waiting for that time as build work that could launch (record: seldon/core/stations.py lines 2765 to 2793 at 9e6c592d; factory `.seldon/dispatch_last_pass.json` of 2026-12-16T06:25:15Z, FAC-468 `waiting[0].until: null`; seldon docs/evidence/diag012/evidence.md sections 2 and 3) | change: removes the cause | sfv: none (a pattern in seldon's code that does not match a form its callers write; no state of the pipeline was lost, invented or superseded)

Cause confirmed. Before the change, `forms.py` read FAC-468 and FAC-341 as None and the replay gave 457 s. After it,
they read as their moments and the replay gives 15 s. Nothing else changed between the two runs.

## For factory's next check-in

Factory needs no change. Its watch imports seldon from the primary checkout, so it reads this fix once the branch
merges.

- A task shaped like FAC-468, waiting for a time later today, should be listed under "cannot launch" with
  `its premise waits until 2026-12-16T18:03:00Z`, not under "waiting". It should raise no `queue_not_moving` when it
  stands alone in the queue.
- A raise of that kind whose waiting work holds a task with a later launch premise would mean a reader is still
  missing. The prediction is 0 such raises in the 14 days after the merge.
- FAC-397's form (`date -u +%Y%m%d`) now reads UTC midnight, not the machine's midnight.
- A new dated check that seldon cannot read is named by an `undated_wait:` line when it is registered.
