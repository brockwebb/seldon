# Filing from factory: two recorder tests in `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py` fail a bound in seconds when the machine is slow, three red gates in two days

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-09. **Author:** factory DIAG-021 (a read-only diagnosis the tick filed for this failure class at 2026-12-09T12:13Z).
Governing: `~/GitHub/CLAUDE.md` section 5 (a bug's test fails first) and section 16; factory F-052 (the cause first; a check only where it is required); seldon AD-034 ADDENDUM 33 (SEL-175, the recorder these tests guard).

**Failure class:** test:seldon:tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py | seen before: 3 (seldon:SEL-191, seldon:SEL-194, seldon:SEL-166) | cause: two tests of the file assert a count that holds only while real processes meet a bound in seconds, the ceiling test that the recorder's first unit starts inside its 0.1 s wall ceiling and the retry test that two units meant to pass finish a pytest under coverage inside the 15 s timeout meant for the third, and on a slow machine neither holds (record: seldon events `c06c9746-1c2f-40f1-a7dc-6f1eaef72da2`, `bb235f69-1e97-42ba-b2c8-7d88e9c4a8da` and `ecdf38aa-5601-4a95-8111-d22e7b1b3a71` with their gate logs; factory `docs/evidence/diag021/evidence.md` sections 2 to 4) | change: removes the cause | sfv: none (a bound in seconds in a test of child processes: no pipeline state was lost, invented or superseded)

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What the factory saw

Store lines are lines of seldon's event store, `<git common dir>/seldon/events.jsonl`, as read at 2026-12-09T18:05Z.

| gate | store line | tier, tests | red test | the gate log's assertion | that test's seconds (its usual median) |
|---|---|---|---|---|---|
| SEL-191 Stop gate, 12-08 16:27Z | 21851 | scoped, 422 | `test_the_wall_ceiling_starts_no_new_unit_and_keeps_the_rows` | `assert (True and 0 == 1)` at line 263 | 3.3 (4.3) |
| SEL-194 Stop gate, 12-08 22:36Z | 21950 | scoped, 629 | `test_a_unit_that_errors_is_a_row_retried_in_the_same_call_a_bounded_number_of_times_and_blocks_the_table` | `assert (6 == 4)` at line 212 | 103.4 (39.5) |
| SEL-166 merge gate, 12-09 11:58Z | 22650 | full, 5,695 | the ceiling test again | `assert (True and 0 == 1)` at line 263 | 1.1 (4.3) |

- 47 gates have run the file since SEL-175 merged; these 3 named it red. Two of the three were scoped gates of a few
  hundred tests, so this is not only a whole-suite matter.
- SEL-191 and SEL-194 changed no code. Each session ran its Stop gate again 12 to 14 minutes later on the same tree and
  it passed (store lines 21854 and 21953). SEL-166 is blocked `regate_red` since 11:58Z (line 22651).
- The ceiling test read `ceiling True, ran 0`: the 0.1 s ceiling had passed before the first unit started. The recorder
  takes its start time (`seldon/core/gate_reach.py` line 922), writes its start line, starts a thread and a pool, and
  only then checks the ceiling as the first unit starts (line 966).
- The retry test read `ran 6` where it expects 4. Six is every unit run twice: the two units meant to pass were also
  retried. The test took 103.4 s, and six attempts at the 15 s timeout are 90 s. Two quick failures would have left it
  near its usual 40 s. So the passing units timed out at 15 s; they did not fail early.
- In the same SEL-194 gate the ceiling test passed in 16.9 s, its slowest of 45 passing runs. The one-minute load there
  was 4.2 on 10 cores: the machine was slow in a way the load average does not show. seldon DIAG-008 read swap at 36.35
  of 36.86 GB the next day.

## 2. Both assertions made on purpose

`docs/evidence/diag021/mechanism.py` in factory calls `gate_reach.record` on the test file's own scaffold, from
seldon's head `a9276ab5`, with one variable changed each time (output in `mechanism.txt` beside it):

- The ceiling test's call as written: `ran 1, ceiling True`. The assertion holds.
- The same call with 0.2 s spent between the recorder's start time and its first unit (a `say` that sleeps):
  `ran 0, ceiling True`. That is the gate logs' `assert (True and 0 == 1)`.
- The retry test's call with a unit timeout no unit can meet (1 s): `ran 6`, six timeout rows. That is the gate log's
  `assert (6 == 4)`.

## 3. What it cost

- Two Stop gates run twice (about 8 minutes each) and one finished task blocked at its merge. The class register counts
  554,235 tokens against the three tasks.
- The file runs in every gate: the reach table in use was recorded on `38a53fb0`, before the file existed, so every
  scoped plan lists it under `not_in_table`. That lasts until the table is re-recorded (SEL-208 merged; `git log --
  state/reach_table.json.gz` still ended at `cb8ea887` at 18:05Z).

## 4. What seldon's record already holds

- SEL-191's RESULT (lines 108 to 115) and SEL-194's RESULT (lines 85 to 98) each name the test, call it
  load-sensitive, and leave it: outside their Touches. Neither filed anything.
- DIAG-008's RESULT, condition 5, names the ceiling test's two failures as "a repeat" and files no fix for it.
- DIAG-006 ADDENDUM 01, item (ii), holds "tests whose bound in seconds fails under load" as still open.
- The test file's own comment (lines 39 to 41) says the first version timed every unit out at about 2 s on a loaded
  machine, and the answer then was a longer timeout, 15 s.

No task found in `cc_tasks/` changes either test (searched for the file's name and for "wall ceiling" at 18:05Z).

## 5. What the held study says about this kind

Luo, Hariri, Eloussi and Marinov, "An Empirical Analysis of Flaky Tests" (FSE 2014; held as factory-kg
`luo2014flakytests`; section 3.1.1 on pages 3 to 4 and section 5.1.1 on pages 7 to 8 read today):

- Its largest class, Async Wait (74 of 161), is a test that starts something in another process or thread and assumes it
  is ready within a time. Its example was fixed when "the developers removed the assumption that the server will respond
  within two seconds and explicitly expressed the condition to wait for".
- 20 of the 74 were fixed with a fixed delay, and 60% of those lengthened a delay already there, which shows "the
  effect that machine speed variation can have". The 15 s timeout is that fix, made once already.

## 6. What factory asks back

1. Will seldon change the two tests so that neither count depends on a bound in seconds being met by a real process:
   the ceiling crossed only after the first unit has started, and the unit that must error made to error by something
   other than a timeout it shares with the units that must pass?
2. Would such a change carry the two observations of section 2 as its failing-first tests: the ceiling test's assertion
   still true with 0.2 s spent before the first unit, and the retry test's count still 4 when the passing units are
   slow to start?
3. SEL-166's red is this test and not its change (DIAG-008 ran the test alone in SEL-166's kept worktree, 3 of 3).
   Its redrive is seldon's to time; DIAG-008 recommends it go last, with no other suite running.
