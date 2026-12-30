# RESULT: SEL-386, a Part a session leaves undone on purpose is now recorded as left, and its block ends by itself

**What a session now does.** It runs `seldon dispatch part-left --part <name> --reason "<why>"`, and adds `--carried-by <task>` when a
registered task does the rest. The Stop gate's message names the command. The Part is not counted as complete.
**What then ends the block.** The dispatcher ends it at the first pass after the carrying task completes: the blocked task becomes
superseded by that task. If no task carries the rest, the block says one is owed, and does not suggest a redrive.
**A Part that was forgotten, or that waits for an answer,** keeps today's block and its redrive.

Recall used: seldon:2026-12-25_SEL-298_filing_ad943b1d_is_answered_a_session_that_ends_with_a_result_and_an_u, seldon:AD-037-R38, factory:2026-12-28_DIAG-050_why_blocked_parts_not_in_merge_keeps_waiting_diagnosed_read_only_RESULT, seldon:2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_filings_at_the_merge_RESULT
**Failure class:** kind:parts_not_in_merge | seen before: 12 | cause: as filed; the reason for a left Part was only in prose | change: removes the cause | sfv: T5
**Ruling:** AD-037-R39 (AD-037 ADDENDUM 24). **Addenda to the task:** none. **Date:** 2026-12-30.

## What the reading found (Part A)

- **No new case** since 2026-12-29T13:52Z, in any registered repository.
- **The filing's third point is right, and it did happen.** A squiddy pass refused SQ-304 at 2026-12-28T04:07:42Z because SQ-298 had not
  finished. It was reported as a dirty tree, which is why nobody saw it.
- **The record would have ended two of the four blocks with no person:** SQ-277 and SQ-298. Changing only the words, or nothing, would
  have ended none. I set fewer than two as the number that makes a change not worth it.
- **It is not always faster.** SQ-304 still waits for a kit pass, so SQ-298's block would still stand today. It would need nobody.

## What was built (Part B)

- **The carrying task may start while the block stands.** The dispatcher writes a `lands` edge from it, and it launches ahead of other
  builds, as such tasks already do.
- **A task filed later** carries the Part through its `**Lands:** <blocked task>` header.
- **A carrying task that is withdrawn or superseded** leaves the block standing, and the reason says so.
- **A person's hold is never touched.** Nor does an older replay's completion end a newer block.

## Prediction

At the next Part left on purpose, the finish carries `parts.left`, and code closes the block once a carrying task completes. Blocks closed
by hand after the carrying task was known should fall from 3 of 4 to 0. It is refuted if two of the next four carry no `parts.left`. How
to read it is in `docs/evidence/part_left_on_purpose/prediction.md`. No task is filed for that reading.

## Checks

- **The new tests:** 11, all pass. On the old code 10 fail (`red.txt`); the eleventh checks that a forgotten Part keeps its redrive.
- **SEL-298's tests** pass with them (26 in the two files).
- **Neighbouring tests:** 24 more files pass. The whole suite was not run, as the task says.
- **The changed queue query** was run once, read only, on squiddy's live graph: 23 tasks in 0.1 s.

## Limits

- **It rests on sessions using the command.** They followed SEL-298's message each time, but that is four cases.
- **Work in another repository cannot be named as the carrier.** Its end does not do the Part here.

## Files outside Touches

- `seldon/domain/research.yaml`: a third value, `part`, for how a `lands` edge came about.
- `docs/conventions/dispatched_session_protocol.md`: three lines on the command.
- `docs/design/AD-037_ADDENDUM_24_...md`: the ruling. The prior-art records under `state/` and `governed/` are written by seldon.

## For factory

**Title:** the tick's words for a block whose Part was left on purpose
**Touches:** scripts/coordinator_tick.py, scripts/coordinator_tick.yaml, scripts/age_watch.py, scripts/age_watch.yaml, scripts/silent_intervals.py, tests/test_a_block_for_a_part_left_on_purpose_is_told_from_a_forgotten_one.py

1. **Should a session record a Part it leaves on purpose?** Yes, with `seldon dispatch part-left`. The finish now tells it from a forgotten one.
2. **Should code end the block when the carrying task completes?** Yes, by superseding it. The carrying task may start while the block stands.
3. **Should the block's words say which remedy fits?** Yes. They start `dispatcher: parts_not_in_merge (merged): left on purpose, ` and then
   `carried: ` or `owed: `. Any other `parts_not_in_merge` block is a forgotten Part or a missing answer.

**What to change.** The tick's words for a `parts_not_in_merge` block are "replay it". By the opening of the block's reason, they should be:

- **`carried:`** "Nothing to do. The task it names does the rest, and seldon then ends this block. Look at that task only if it is stuck."
- **`owed:`** "Do not redrive it. File the task that does the rest, with `**Lands:** <this task's id>` in its header. Seldon then ends this block."
- **Neither:** "Read the RESULT. If the Part was finished, or an answer was missing and is now here, redrive it. If it was left on purpose,
  file the task that does the rest and supersede this one by it."

**The age watch.** A `carried:` block can stand for as long as its carrying task waits. It should be aged by that task, not as a block nobody acts on.

**Release:** the first seldon release built after this task merges. The change is live in a repository once its own release link holds SEL-386.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
