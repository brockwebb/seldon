# RESULT: SEL-247, filing 4eb6980e is answered: a waiting premise's date is the date its check compares against

**Task:** 5b5aa636. **Branch:** `worktree-lucky-bouncing-newt`. **Part A:** done.
**Answers:** seldon:4eb6980e (factory FAC-429's filing).

Recall used: none

**Built:** `premise_until` (`seldon/core/stations.py`) now reads the command first, because the command is what the
check compares against. When the command names no valid date, it reads the latest valid date in the statement. Within
one text, the latest valid date is taken. On factory FAC-349's premise it now gives `2026-12-16` (it gave `2026-12-08`
before). SEL-065's four cases are unchanged.

## Evidence

- `docs/evidence/premise_until_date/before.md`: the readings before the change, at base `8b71f2dc`. They cover FAC-349
  lines 14-16 (one dated premise and one undated) and SEL-065's four inputs. FAC-349's dated premise read `2026-12-08`.
- Red first: `tests/test_a_premise_wait_date_is_its_checks_date.py` (5 tests) ran before the change with **4 failed,
  1 passed**. The test that passed is the one where an invalid date in the command falls back to the statement; the old
  code also gave that result.
- `docs/evidence/premise_until_date/green.md`: the new file, `tests/test_sel065_seven_filings.py` and
  `tests/test_sel070_part_a.py` ran together with **65 passed in 47.75 s**. `tests/test_sel070_part_a.py` is the only
  SEL-070/SEL-137 file that `grep -l` finds naming either function. The file also holds the after-state readings
  (FAC-349 → `2026-12-16`).
- SEL-137's `tests/test_premise_wait_releases_parallel_slot.py` asserts an `until` but names neither function, so
  `grep -l` misses it. It was run anyway: **6 passed**. Its fixture's command names no date, so it still reads
  `2099-01-01`.
- The whole suite was not run, as the task says.

## Decided here, with grounds

- **The form follows SEL-061 and SEL-065.** SEL-061 fixed the dated check as `date +%Y%m%d` compared to `YYYYMMDD`.
  SEL-065's `_COMPACT_DATE_RE` already read that form from the command, but only after the statement. The order is now
  reversed, as in the prior art the task names: Airflow's `DateTimeSensor` is shown and timed by the `target_time` its
  `poke` compares against, and its prose has no date of its own.
- **Latest date, not first, within one text.** The due date of a wait is the last date it names. FAC-349's prose ("on
  2026-12-08 (2026-12-16 or later)") is the case. A command with two dates (for example an upper bound `-lt`) would
  also give its later one. No premise on disk has that form; the RESULT records it as a limit, not a defect.
- **No register amendment.** AD-038-R27 already says the timeout counts from "the date the premise names". This change
  settles which date that is and does not change the rule's text. The task's Touches do not include `docs/decisions/`.
  The docstring no longer says "display only". It now names SEL-070's `premise_wait_expired`, `dispatch status`'s
  `premise_waits` and factory's readers (FAC-189, FAC-422R, FAC-429) as users of this date.

## Failure class

**Failure class:** queue_not_moving:queue_not_moving | seen before: 3 (factory:FAC-256, factory:FAC-344, factory:FAC-429) | cause: `seldon/core/stations.py` `premise_until` returns the first date found in the statement before the command, so factory FAC-349's statement "... opted seldon in on 2026-12-08 (2026-12-16 or later)" yields 2026-12-08 while its check waits for 20261216 (record: seldon `cc_tasks/2026-12-13_filing_from_factory_premise_until_reads_the_first_date_in_a_premise_s.md` section 1; factory event `dispatch_refused` of FAC-349 at 2026-12-09T21:05:16Z, `waiting[0].until: 2026-12-08`) | change: removes the cause | sfv: unclassed

Cause confirmed: `before.md` shows `2026-12-08` for FAC-349 at base `8b71f2dc`, and the after-state reading in
`green.md` shows `2026-12-16`.

## For factory

Filing `4eb6980e` is answered. When a premise's statement and command name different dates, `premise_until` now gives
the command's date, which is the one the dispatcher's check compares against. A premise whose command names no date
gives the latest date in its statement. FAC-349 reads `2026-12-16`; FAC-414 and FAC-415 read as before. No change is
needed on factory's side: FAC-189, FAC-422R and FAC-429 call `seldon.core.stations.premise_until` and pick up the new
reading once seldon's main is installed. Once the merge lands, factory's next tick should settle FAC-349 as a dated
wait until 2026-12-16 and stop counting it in `queue_not_moving`. Check it with factory's own age watch on the next
check-in.

## Return

The filing is answered through the dispatcher: its `file_return_at_merge` files the return from `## For factory` when
this branch merges (SEL-232's and SEL-233's way). `seldon cc return --dry-run` was run here; nothing was written.
