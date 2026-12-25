# RESULT: SEL-301, a closed task with no closing time is left out of the count and named in the line

- **Done: Part A.** arnold's line now shows its numbers. It ends `104 closed this week (not counted: 19 closed tasks have no closing time).`
- **Two repositories had the fault, not one:** icsp_notebook has 48 such tasks and arnold 19. The other eight registered repositories have none, and their line reads as before.
- **Cause of the missing times:** `seldon rebuild`. It replays the event store into a fresh graph and does not carry over when each event happened. All 67 nodes were written after their own task had closed.
- **It can still happen** to a new task, at the next rebuild. That fix is in `seldon/core/sync.py`, outside this task, and is filed as Issue `d088cc3c`.
- **Needs him:** nothing.

---

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-301_one_closed_task_without_a_closing_time_no_longer_hides_the_line_that_s.md`. No addendum exists.
**Failure class:** none (no class holds seldon/core/moving.py) | seen before: first | cause: `moving_counts` raised on the first closed task with neither time, and `seldon go` then printed no count (record: seldon/core/moving.py:85 at `69b6b2c2`) | change: removes the cause | sfv: unclassed

Recall used: none

## What changed

`seldon/core/moving.py`: a closed task with neither `completed_at` nor `updated_at` goes into a fifth count, `closed_without_time`. When that count is above zero, the line adds `(not counted: <n> closed tasks have no closing time)`. At zero the line is the same text as before.

**A time that is there but unreadable still stops the line.** The error names the task and the value. A rebuild leaves a time out; it does not garble one, so an unreadable value means damaged data that someone should look at. None of the ten graphs holds one today.

**Who reads the line.** `seldon go`, `seldon go --json` and the MCP `seldon_go` all take it from `_get_moving_line`, as one string. `seldon status` calls the same two functions, and it does not catch errors, so before this change the whole command failed in arnold and icsp_notebook. Nothing else reads the counts.

## How the nodes came to have no time

- A live write puts `updated_at` on the node but not in the event. A rebuild applies the event's new state and ignores the event's own timestamp.
- arnold's `14a1d5ae` closed at 2026-06-12T00:22:45Z. Its node was created at 2026-06-26T13:26:52Z. icsp_notebook's nodes listed in the count were created on 2026-07-18, between 20:09:19Z and 20:09:36Z.
- `seldon cc complete` records `completed_at` in the event store, so tasks closed that way keep their time through a rebuild. Tasks superseded, withdrawn or rejected do not, nor do those completed by plain state changes.
- **A quieter form of the same fault remains.** After a rebuild, a task can keep an older `updated_at` from an earlier edit. It then reads as closed earlier than it was, and the line cannot tell. I read this from the code and did not count cases. It is in the Issue.

No graph's task was given a time.

## Tests

- `docs/evidence/moving_line_undated/red.txt`: 5 failed, 16 passed, before the change. Two failures are the new tests for this fault; three are existing tests that now expect the fifth count.
- `docs/evidence/moving_line_undated/green.txt`: 86 passed, after it. It covers `tests/test_moving.py` (the acceptance check) and the three other test files that read the line. The whole suite was not run.
- `test_a_closed_task_without_a_timestamp_fails_loud` expected the old error. It is replaced by a test that the other counts stand and the line names what it left out. A new test holds that an unreadable time still raises.

## Evidence

In `docs/evidence/moving_line_undated/`: `count.md` (all ten repositories and the 67 tasks), `count.py` (the read-only script that wrote it) and `lines_after.txt` (this branch's line for each live graph).

**Files outside Touches:** none changed. `seldon/core/sync.py` needs the fix in Issue `d088cc3c`.
**The number to watch:** the count in the brackets. If it rises in a repository, its graph was rebuilt before `d088cc3c` was fixed.
