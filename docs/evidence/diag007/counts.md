# DIAG-007: the counts the base task and ADDENDA 01 to 03 ask for

Every number is from `episodes.md` (tools/episodes.py), `family_rows.md` (tools/family_rows.py), `refusals.md`,
`checkins_since_lift.md` and `seldon_lease_holds.md` in this directory, made on 2026-12-10 between 03:45Z and
04:06Z from factory's pass log (four files, 8,947 passes), factory's and seldon's event stores, factory's
`state/tick.json` and `state/age_watch.json`, and the re-run of `scripts/silent_intervals.py count --days 14`
(`silent_intervals_14d.*`, to 2026-12-10T03:45:36Z).

## 1. The events

The task says "the 14th of its kind in 14 days, counted from 2026-12-03T13:32:44Z" (FAC-214's close). Merged as
`age_watch.family_events` merges them, the record now holds 22 events from that time: the 14 the task counted
(numbers 1 to 14; number 14 is the episode of 2026-12-09T01:59:40Z the task was filed for) and 8 the watch raised
after it (15 to 22, to 2026-12-10T01:48Z). `family_rows.md` section 4 lists them; `episodes.md` section 3 lays each
beside its passes.

| events | what factory was | lost passes that explain the wait |
|---|---|---|
| 1 to 8 (2026-12-04 and 12-05) | two build slots, the parallel pass | the pass printed its holders: `waits_on_unsatisfied` for candidates that read another repository's open task (1, 2, 3, 5, 6), `exclusive_waits` behind FAC-304 (8), factory's own lease held (7); 4 was read by its letters only |
| 9 (2026-12-06T03:00Z, 7.47 h) | one slot, the serial pass | the operator's stop for all of it |
| 10, 11 (2026-12-06T13:11Z, 13:57Z) | one slot | one pass each that launched only a check-in |
| 12 (2026-12-06T17:52Z) | one slot | three stopped passes, a check-in-only pass, a refusal naming seldon in phase `pass`, a second check-in-only pass, then the stop for two days |
| 13 (2026-12-08T22:50Z) | one slot | one stopped pass, then the scheduled gate, 1,634 s, inside the pass that launched |
| 14 (2026-12-09T01:59Z) | one slot | two passes refused whole naming seldon (phase `merge`, then `pass`), then a check-in-only pass |
| 15 to 18 (2026-12-09) | one slot | passes refused whole naming seldon in phase `pass` (2, 3, 2 and 7 of them) and one or two check-in-only passes each |
| 19, 20 (2026-12-09T23:07Z, 12-10T00:00Z) | one slot | a release trial's gate in a pass (1,212 s and 999 s) that then launched only a check-in |
| 21, 22 (2026-12-10T01:11Z, 01:48Z) | one slot | two refused passes naming seldon in phase `pass`; a check-in-only pass and one refused |

## 2. ADDENDUM 01 (a), (b), (c); ADDENDUM 02 (d); ADDENDUM 03 (e)

| holder | events 1 to 14 | events 15 to 22 | the count's long rows since 2026-12-03T13:32Z (27) | long rows since the lift (16) |
|---|---|---|---|---|
| (a) a stop file | 3 (9, 12, 13) | 0 | 1 | 0 |
| (b) a scheduled full gate inside a pass | 1 (13) | 0 | 0 (13's row is now 0.08 h) | 0 |
| a release trial's gate inside a pass (the same shape; no addendum names it) | 0 | 2 (19, 20) | 2 | 2 |
| (c) a pass holding an `Exclusive: yes` session in its foreground | 0 | 0 | 0 | 0 |
| (d) a pass refused whole for `environment_in_flight` or `lease_held` | 3 (7 factory's own lease, 12, 14) | 6 (15, 16, 17, 18, 21, 22) | 10 | 8 |
| (e) overlapped a seldon scheduled gate run or reach record | 0 | 0 | 1 (2026-12-09T21:34Z) | 1 |
| a pass that launched only a check-in (not asked for; found) | 4 of the 6 one-slot events (10, 11, 12, 14) | 7 (15 to 20, 22) | 24 | 14 |

- **(a) and FAC-316.** FAC-316 takes the stop out of events 9 and 13: their rows are now 0.09 h and 0.08 h, under
  the point to look. Event 12's row is still 0.40 h: three passes that were not stopped were lost between two stops.
  So FAC-316 removes 2 of the 14.
- **(c) is not a holder in factory.** With one slot, a queue's wait begins at the running build's finish and ends
  at the next launch, so no foreground session lies inside it. What lies inside is the tail of the pass that held
  the finished build (its merge round) and the wait for launchd's next fire: a median of 317 s from the wait's
  start to the first pass that fired. ADDENDUM 01 item 3's FAC-327 session began after its episode ended.
- **(d).** Since 2026-12-03T13:32Z, 46 of factory's 1,286 passes were refused whole: 25 naming seldon in phase
  `pass`, 2 seldon in `merge`, 5 squiddy, 14 factory's own lease (`refusals.md`). 16 of the 25 are among the 64
  passes of 2026-12-09.
- **(e).** seldon's store holds three `gate_run` records with call site `scheduled` and one
  `gate_reach_recorded`. None was made by the dispatcher: the actors are `cc` (2026-12-05T00:32Z and 03:18Z) and
  `human` (2026-12-09T21:06Z, gate 1,180 s, re-record 2,703 s). seldon's pass log holds no `scheduled gate:` or
  `scheduled_run_held` line. 13 of the count's factory rows overlap one of the three runs (12 short, 1 long). In
  none did a factory pass print a refusal naming seldon while the gate ran. One refusal naming seldon in phase
  `pass` came at 2026-12-05T03:16:05Z, 142 s before that run began.

## 3. Is / is not, from the rows

| | is | is not |
|---|---|---|
| Length and lost passes | 27 long rows: 26 lost one pass or more (12 one, 4 two, 3 three, 7 four or more) | 167 short rows: 152 lost none |
| Since the lift, one slot | 16 long rows: 14 include a check-in-only pass, 8 a refused pass, 2 a trial's gate | 26 short rows: 20 lost none; 4 lost one check-in-only pass and still ended inside the point |
| What a wait with no lost pass costs | about 312 s to the first fire and 44 s inside the launching pass: 0.10 h, the family's median in every repository | nothing a pass printed |
| Who ended it | the dispatcher, in every one of the 16 | a person or a Desktop thread |
| The one long row with no lost pass | 2026-12-09T20:13:39Z: 1,110 s to the first fire (the machine slept, 0.308 h not counted) and 1,017 s inside the launching pass; not read further | |

## 4. The check-ins

Since the lift factory registered 32 check-ins. 19 were launched by a pass that launched nothing else; the next
fire came a median of 386 s later. 13 were launched beside a running build or never by a lone pass. 6 of the 32
list factory's own queue as a change needing judgment (`checkins_since_lift.md`).

## 5. seldon's pass lease

`seldon_lease_holds.md`: releases of the pass lease per day. To 2026-12-05, about 20 a day, median about an hour
(a session). 2026-12-09: 115, median 68 s, 64 over 60 s, 17 over 300 s, 8.3 h in all. The journal does not split
a hold by phase.
