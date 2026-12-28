# Filing from factory: a Part a session leaves undone on purpose ends in a block that a redrive cannot end, and the task that carries the rest waits behind it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-28. **Author:** factory DIAG-050 (a read-only diagnosis the tick filed; DN-015), from squiddy SQ-277 (`d17c952c`) and SQ-298 (`e04a8f5c`), slosh-pipe's trunk study (`d231608f`), and seldon's code on main at `00bb68ae`.
**Exclusive:** no
**Touches:** docs/evidence/part_left_on_purpose/
**Failure class:** kind:parts_not_in_merge | seen before: 11 (seldon:SEL-169, seldon:SEL-171, seldon:SEL-205, seldon:SEL-233, icsp_notebook:ICSP-013, seldon:SEL-256, squiddy:SQ-257, seldon:SEL-298, ...) | cause: a session that leaves a Part undone on purpose is told by the Stop gate not to record it and to say why in its RESULT, and the finish then reads only `part_complete` records, so it blocks the merged task with one remedy, a redrive, which fits a record that was forgotten and not a Part whose rest another task carries (record: seldon seldon/core/stations.py `unrecorded_parts_message`; seldon seldon/commands/dispatch_worktree.py `_finish_merged_parts_missing`; squiddy events ff071e90-b46c-438f-af7d-e523903c748a and 2699d3e8-d91a-4863-9be4-3e4cf6e7681a) | change: none in factory | sfv: T5

This reports what factory read. Seldon decides whether and how to change it.

## In plain words

SEL-298 fixed the session that forgets to record a finished Part. It asks once, and that works. What is left is the session that stops a Part on purpose, because its task told it to or because something it needs does not exist yet. Since SEL-298 went live, every block of this kind has been that case: three of three, from 2026-12-25 to 2026-12-28.

For that case the block is the right record, and its remedy is the wrong one. The finish says "redrive". A redrive starts the same task again, and it meets the same stop. Twice the session had already filed the task that carries the rest. Nothing in the record ties that task to the block, so a check-in read the RESULT and closed the block by hand each time.

## What happened

| | squiddy SQ-277 | squiddy SQ-298 | slosh-pipe trunk study |
|---|---|---|---|
| Blocked | 2026-12-25T22:20:19Z | 2026-12-28T02:46:00Z | 2026-12-26T00:50:28Z |
| Parts unrecorded | A (its second half) | B of A and B | A, B and C |
| The Stop gate asked | yes (`parts_unrecorded.asked: true`), then let it end | yes, then let it end | yes, then let it end |
| Why the Part was left | seldon refused a second lane until its own fix (SEL-319) | the kit-pass gate refused the admission; the task said to stop there and file the rest | the task's own stop condition: two published values for one number |
| What carried the rest | SEL-319, then SQ-285 | SQ-304, filed by the session 11 minutes before its finish | nothing: an answer was owed |
| Would a redrive have done it | no, until SEL-319 landed | no, until a daily kit pass covers main | yes, with the answer in an addendum |
| How it ended | superseded by hand after SQ-285, 16.4 h | superseded by hand by a check-in, 14.3 h | addendum and redrive by a Desktop thread, 8 minutes |

The redrive fitted once, where an answer was missing. It did not fit where the rest had gone to another task.

## The three things read in seldon's code

1. **The session is told to leave it.** `unrecorded_parts_message` says: "If a Part is not finished, or this session was to stop before it, do not record it: say why in the RESULT, commit that, and end again." The reason then lives only in prose.
2. **The finish has one answer.** `_finish_merged_parts_missing` blocks the task and prints "Fix: `seldon dispatch redrive`". Its docstring says "The fix is a redrive: the next launch records the missing Parts". The held block names its owner as a person, with "clear the cause, then `seldon dispatch redrive`".
3. **The carrying task can wait on the block.** SQ-304's After header names SQ-298. SQ-298 was merged and blocked, so by the rule for an unfinished predecessor (`predecessor_unfinished`, SEL-241) SQ-304 could not start, and SQ-298 could not finish without SQ-304's work. Factory read this from the header, the rule and the check-in's RESULT. No pass refused SQ-304 for it in those hours, because squiddy's queue was stopped for other reasons. So this one is shown by the rule, not by a refusal.

## How often

- Since SEL-298 was live in squiddy and slosh-pipe: 3 blocks of this kind in 3 days, all three left on purpose, none forgotten.
- SEL-298's own replay found 9 sessions in 2,083 that left a Part on purpose in the month before it.
- Factory's count of the last 14 days has 4 rows of this kind. None cleared without a check-in, a Desktop thread or a task filed for it.

## What factory would want answered

1. Whether a session that leaves a Part on purpose should record that, with its reason and the task that carries the rest when there is one, in a form the finish reads. Today the finish cannot tell "left on purpose, carried by another task" from "forgotten".
2. Whether a merged task whose missing Part is carried by a named task should be ended by code when that task completes, as SEL-328 ends a `return_unfiled` block when the return is filed and SEL-235 lifts a block whose wait is met. And whether the carrying task may start while the block stands, so the two do not wait on each other.
3. Whether the block's words should say which remedy fits: a redrive when an answer or a record is missing, and no redrive when the rest is another task's.
4. Declining is an answer. The block is a true record, and the check-in that was handed SQ-298 ended it in twelve minutes.

## Prior art

Internal, read: SEL-111 (a task completes only on Parts its merged launch recorded; this filing asks for nothing that weakens it), SEL-298 (AD-037-R38) and its replay in `docs/evidence/unrecorded_parts/`, SEL-235 (AD-038-R55), SEL-328, AD-034 ADDENDUM 25. External, not held and not read here: Garcia-Molina and Salem, "Sagas" (1987), on a long piece of work split into steps that other transactions finish; the Library's door found no copy on 2026-12-28, so it requires verification before a record cites it.

## What factory does itself

Factory's watch counted 12.2 of SQ-298's 14.3 hours while the whole factory was stopped on the operator's word, and filed its diagnosis on that. A factory task filed with this one takes a declared stop out of a blocked task's wait. It changes nothing in seldon.

## For the return

When this is answered, factory needs to know what the tick should tell a check-in that is handed such a block. Its words today are "replay it", which a check-in had to set aside both times.
