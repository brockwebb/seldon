# SEL-258 decision: a return is not sequenced after a dated wait, and a pass that launches nothing names what it holds

Answers factory filing `6321c318` (DIAG-028, condition 1), which asked two questions.

## 1. May a return be sequenced after a task whose `at: launch` premise waits for a later date?

**No.** `seldon.core.returns.latest_open` passes over such a task, as SEL-052 passes over a filing and a FUTURE task,
and takes the next open task, or None when no other is open.

**What makes a task a dated wait** (`dated_wait_until`):
- It has a `check:` premise marked `at: launch`. Only such a premise waits (AD-038-R27, R47). A registration-time
  premise that names a date held at registration, so the task is live work.
- That premise's date (`premise_until`) is **after** the return's own date (UTC, the date in the return's file name).
- Its file is read under the consumer's root from the graph's `source_file`, with station (a)'s `parse_premises`.
  The date comes from `premise_until`, the reading `dispatch status` shows and SEL-070's timeout counts from. No new
  regular expression is used.

**Still chosen (a live wait is not skipped):**
- a date today or earlier;
- a launch premise that names no date (a wait on a file or another repository's state);
- a file that is not on disk (the task is kept, as before SEL-258).

The premise check is not run. Whether a wait is over is the check's to say at launch. The return's sequencing needs
only to know that the task cannot launch before a named date, and the date is a deterministic reading of the file.

**Why.** SEL-052's reason holds: a return written `After:` a task that will not run soon waits "with nothing saying
it would". SEL-137 holds too: a waiting premise holds no other task. The `After` a return carries exists to keep it
behind the consumer's queue of live work. A return does not consume a dated task's output.

**Prior art implemented.** Airflow's `DateTimeSensor` in `reschedule` mode releases its worker slot and gates only its
own downstream tasks. Make and Bazel order a target only on its declared inputs. A dated wait is a time gate on its own
task, not on the queue. So a return draws no edge to it, as a build draws no edge to a target whose output it does not
read. This is the same move SEL-052 made for a FUTURE task.

**Departure.** Seldon does not resequence an existing return when a dated wait newer than it appears, or when its
predecessor turns out to be one. The rule applies when `seldon cc return` writes the `After`. Factory FAC-446 removed
the one existing edge by hand (`seldon task unprecede`).

## 2. Should a pass that launches nothing print the tasks it holds behind a predecessor?

**Yes.** Two early returns used to print one line and no refusal lines:
- the serial pass's `nothing launched: every eligible task has a false premise`;
- the parallel pass's `nothing launched: every task this pass would launch has a false premise`.

Each now also prints one line per candidate refused `predecessor_unfinished`, with `waits on <id8> <code> (<state>)`
lines under it (`_held_behind_predecessor_lines`). These are the same lines `_refusal_lines` prints on a
`nothing eligible` pass (SEL-241) and the same tasks the pass record (`dispatch_last_pass.json`) already lists. No
event is written: a refusal is a standing condition (DN-006 decision 7).

## Evidence

- `red.txt`: 8 failed before the change.
- `green.txt`: 8 passed after it.
- `tests/test_sel052_returns.py`, `tests/test_sel013r_answers_files_its_return.py`,
  `tests/test_premise_wait_releases_parallel_slot.py`, `tests/test_sel126_return_declares_its_concurrency.py` and
  `tests/test_return_prefix_skips_coordination_lane.py`: 58 passed together with the new file, against Neo4j.
