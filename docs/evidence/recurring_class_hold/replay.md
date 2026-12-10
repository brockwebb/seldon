# SEL-213 step 4: the after-action window replayed under the recurring-class hold

`replay.py` (read only) over 2026-12-01T00:00Z to 2026-12-06T07:00Z, the after-action's window and readers
(`docs/reviews/2026-12-06_after_action/evidence/lib.py`). The hold is decided by the shipped code
(`recurring_hold.evaluate`) on factory's register as it stood at each moment (instances at or before it, a fix in
place by it). Register read 2026-12-10T04:34Z: 144 failure classes, candidate groups left out. Outputs:
`replay.out.txt` (configured values, both scopes), `replay_grid.out.txt` (counts 3 to 10, windows 6 to 48 h, both
scopes).

## The report's numbers for proposal 3

Configured: `count: 3`, `window_h: 6`, `scope: repository`.

| repository | build launches | held | share | holds placed | recurrences after the threshold | on a task the hold would have held |
|---|---|---|---|---|---|---|
| seldon | 63 | 6 | 10% | 2 | 7 | 3 |
| factory | 141 | 23 | 16% | 3 | 19 | 2 |
| squiddy | 37 | 0 | 0% | 1 | 1 | 0 |
| critical-thinking-ai | 43 | 0 | 0% | 0 | 0 | 0 |
| all four | 284 | 29 | 10% | **6** | **27** | **5** |

- **Stops placed: by the machine 6, by him 1** (the report's "0 against 1").
- The holds (`replay.out.txt`): seldon `kind:return_unfiled` (12-03 17:14 to 23:33Z, 3 launches held) and
  `kind:session_failed:no_result` (12-05 01:18 to 18:24Z, 3); factory `red re-gates redriven` (12-04 07:05 to
  10:59Z, 3), `kind:session_failed:no_result` (12-05 01:02 to 08:59Z, 12), and `red re-gates redriven` with
  `test:factory:tests/test_fac279_parts_gate.py` (12-05 19:26Z to 12-06 02:18Z, 8); squiddy
  `kind:stuck:governing_unverified` (12-03 11:42 to 15:44Z, none held).
- **Recurrences after the threshold: 27**; 5 of them fell on a task whose first launch the hold would have held. That
  5 is an upper reading of what the hold prevents: a held task runs once the hold ends and may meet the class then.
  The other 22 fell on tasks whose first launch in the window was not a held one: launched before the hold, not a
  build launch the hold holds (a fix, lane, finished work, a check-in), or with no launch the replay matches to the
  register's task code. The replay does not split the 22 among these.

## Scope: both ways (SEL-213 ADDENDUM 01 section 01.4)

At 3 in 6 h:

| scope | seldon | factory | squiddy | critical-thinking-ai | holds placed | launches held |
|---|---|---|---|---|---|---|
| repository | 10% | 16% | 0% | 0% | 6 | 29 of 284 |
| all | 38% | 38% | 35% | 40% | 28 | 108 of 284 |

Under `all`, every repository is held whenever any is (the same seven holds in each), and each holds over a third of
its launches. The 39 recurrences after the threshold it reports per repository are the same instances counted four
times. `repository` is configured (AD-034 ADDENDUM 36, amendment 36.2).

## The stop condition: a fifth of a repository's build launches

The task: if the configured values would have held more than a fifth of the window's build launches in any
repository, set the values from the distribution, not by guess. The grid (`replay_grid.out.txt`, scope repository),
largest share held across the four repositories, and recurrences prevented (sum of the last column):

| count | 6 h | 12 h | 24 h | 48 h |
|---|---|---|---|---|
| 3 | **16%, 5** | 30%, 5 | 56%, 11 | 94%, 18 |
| 4 | 13%, 4 | 23%, 4 | 38%, 7 | 78%, 10 |
| 5 | 12%, 4 | 21%, 4 | 30%, 6 | 66%, 8 |
| 6 | 11%, 4 | 21%, 4 | 26%, 4 | 30%, 7 |
| 8 | 6%, 0 | 12%, 0 | 25%, 0 | 25%, 1 |
| 10 | 6%, 0 | 12%, 0 | 23%, 0 | 25%, 0 |

Inside the fifth: every 6 h setting, and 8 or 10 in 12 h. Of those, 3 in 6 h prevents the most (5). It was chosen
by that rule; nothing was tightened past the data.

## Limits

- The register's classes and keys are today's: a class named after the window is read as if it existed then (as in
  SEL-162's replay).
- A held launch is counted once, at the time it happened; its later launch, and how the hold would have moved the
  later instances, are not modelled.
- Finished work is read as a launch after the task's own earlier `dispatch_finished`, and fix-class members with
  SEL-162's judge on the register at filing, as in SEL-162's replay.
- "Build" is the after-action's `kind_of`: check-ins, reviews, diagnoses, returns and filings are left out of the
  count, though the shipped hold holds any ordinary candidate.
