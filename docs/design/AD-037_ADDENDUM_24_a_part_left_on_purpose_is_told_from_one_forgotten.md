# AD-037 ADDENDUM 24: a Part left undone on purpose is told from one that was forgotten

**Date:** 2026-12-30. **Status:** Accepted. Decided in the task that builds it, SEL-386
(`cc_tasks/2026-12-30_SEL-386_filing_436c8ed4_is_answered_a_part_a_session_leaves_undone_on_purpose.md`), which answers factory's
filing 436c8ed4. The operator may override it afterwards.
**Adds:** AD-037-R39.
**Extends, by that ruling:** DN-006 decision 2's c2 (what a task waits for); AD-037-R38 (what the Stop gate says).
**Reads, does not amend:** AD-034 ADDENDUM 25 (SEL-111: a task completes only on its Parts); AD-034 ADDENDUM 30 (a task with a `lands`
edge launches first); AD-036 ADDENDUM 36 (SEL-342: a superseded task's open filings go to the one that replaces it).
**Code:** `seldon/commands/dispatch_stations.py` (`part-left`); `seldon/core/stations.py` (`parts_left`, `unrecorded_parts_message`);
`seldon/core/dispatch.py` (`left_block_reason`, `held_remedy`, `c2_criterion`); `seldon/commands/dispatch_worktree.py` (`parts_reading`,
`settle_left_parts`); `seldon/commands/dispatch.py` (`_tasks`, `_settle_left`, `_held`).
**Tests:** `tests/test_a_part_left_on_purpose_is_told_from_one_forgotten.py`.
**Evidence:** `docs/evidence/part_left_on_purpose/` (`reading.md`, `episodes.py`, `red.txt`, `prediction.md`).

## 1. What was wrong

Four merged tasks from 2026-12-25 to 12-29 were blocked for a Part their session left undone on purpose. The block's one remedy was a
redrive, which would have met the same stop in three of them. The session's reason was only in its RESULT, where no code reads it.
In one case the task registered to do the rest came after the blocked task, so each waited on the other.

## 2. Prior art

### Internal

- SEL-235 (AD-038-R55) and SEL-328 (AD-034 ADDENDUM 59): the pass ends a block when what it waits for has happened, and touches only
  a block the dispatcher wrote. *Followed.*
- SEL-142 (AD-034 ADDENDUM 30): the `lands` edge says which task finishes a blocked one. *Followed*, and reused here for a merged task
  whose rest another task does, so the queue, the held notice and a consumer keep reading one relation.
- SEL-298 (ADDENDUM 19): the session is asked once, while it can still answer. *Followed;* the ask now names a second answer.
- saved receipt: be5d43284d8ac07b

### External

- **Garcia-Molina and Salem 1987**, "Sagas", on a long piece of work split into steps that other transactions finish: not held, cited
  by its metadata as the filing has it (requires verification). *Not relied on.*
- saved receipt: afe9c2f73cf94a62

  By the lines the search printed, no row is about sagas; the "Saga" rows are a knowledge platform of that name. The task's Network
  line is `none`, so nothing was fetched.

## 3. The choice

- **Chosen: the session records the Part as left,** with its reason and the task that carries the rest. It would have ended two of the
  four blocks with no person.
- **Only the block's words change.** The finish cannot see why a Part is missing, so the words would be a guess. It ends none.
- **Nothing changes.** A check-in did end each block, but two stood 14 and 16 hours, and one held up the task that was to end it.

## 4. The ruling

- <a id="AD-037-R39"></a>**AD-037-R39. A Part a session leaves undone on purpose is recorded as left, and its block ends when the task that carries it completes.** A dispatched session records it with `seldon dispatch part-left --part <name> --reason <why>`, and `--carried-by <task>` when an open registered task of the same repository does the rest. The record never makes a Part complete. When every Part a merge lacks was left by the session that merged, the block says so and offers no redrive: it names the carrying task, or says that one is owed. A Part is also carried by a task given a `lands` edge to the blocked task after the block, which the `**Lands:**` header writes. A task that carries a Part does not wait for the blocked task. On each pass the dispatcher supersedes the blocked task by its carrying task once every left Part has a completed one, and otherwise keeps the reason true. A carrying task that is withdrawn, superseded or rejected leaves the block standing, and the reason says so. A missing Part that was not recorded as left keeps today's block and its redrive. The dispatcher touches only a block it wrote and no person has written over.

## 5. What follows from it

- **The blocked task ends superseded, never completed.** Its Parts are not in its own merge (SEL-111).
- **Work in another repository cannot be named as the carrier.** Its end does not do the Part here. The block says a task is owed, and the
  return that comes back carries the `**Lands:**` header, as squiddy SQ-285 did.
- **A Part that waits for an answer is not left.** The answer comes in an addendum, and a redrive then does the Part.
- **A carrying task launches ahead of other builds,** as every task with a `lands` edge does.
- **A block can now stand longer than before,** for as long as its carrying task waits. It needs nobody in that time.
- **Each Part is judged by its own carrier** (2026-12-31, SEL-389, REVIEW-031 F-02; amends R39 in the register). While the task a Part's
  record names is open or done, a `lands` edge says nothing of that Part; when that task has ended undone, or none was named, the edge counts.

## 6. What to watch

`docs/evidence/part_left_on_purpose/prediction.md`: the next `parts_not_in_merge` finishes, and what ended each.
