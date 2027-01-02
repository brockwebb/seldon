# SEL-400: what the design-note reading counted before and counts now

**The filing's case: 24 before, 0 after.** 23 were recorded by `coordinator-tick` and 1 was a filing (`438f8b25`). In the 14 days before, no
task a Desktop session filed stopped being counted, except filings.

Read on 2027-01-01 from factory's own event store and task files, read only, with `coordinator-tick` named as the code actor:

```
PYTHONPATH=. python docs/evidence/sel400/replay.py ~/GitHub/factory coordinator-tick --last 2026-12-30
```

One row per factory handoff, newest first. The windows are the ones seldon's code derives today. Times are UTC.

| Handoff | Window | Before | After | Left out: the tick's | Left out: filings |
|---|---|---|---|---|---|
| FCT-43 (the filing's case) | 2026-12-29T13:29 to 2026-12-30T16:00 | 24 | 0 | 23 | 1 |
| FCT-42 | 2026-12-29T11:20 to 2026-12-29T13:29 | 5 | 2 | 3 | 0 |
| FCT-42, the earlier file | 2026-12-27T11:54 to 2026-12-29T11:20 | 54 | 5 | 47 | 2 |
| FCT-41 | 2026-12-25T22:57 to 2026-12-27T11:54 | 28 | 1 | 23 | 4 |
| FCT-40 | 2026-12-25T12:01 to 2026-12-25T22:57 | 13 | 4 | 9 | 0 |
| FCT-39 | 2026-12-24T21:02 to 2026-12-25T12:01 | 21 | 4 | 17 | 0 |
| FCT-38 | 2026-12-24T13:01 to 2026-12-24T21:02 | 15 | 4 | 10 | 1 |
| FCT-37 | 2026-12-23T00:00 to 2026-12-24T13:01 | 49 | 13 | 36 | 0 |
| FCT-36 | 2026-12-22T12:00 to 2026-12-23T00:00 | 22 | 11 | 11 | 0 |
| FCT-35 | 2026-12-22T21:03 to 2026-12-23T13:04 | 16 | 3 | 13 | 0 |
| FCT-34 | 2026-12-22T15:25 to 2026-12-22T21:03 | 8 | 2 | 6 | 0 |
| FCT-33 | 2026-12-21T17:34 to 2026-12-22T15:25 | 27 | 11 | 16 | 0 |
| FCT-32 | 2026-12-20T20:40 to 2026-12-21T17:34 | 25 | 9 | 16 | 0 |
| FCT-31 | 2026-12-20T12:54 to 2026-12-20T20:40 | 22 | 12 | 10 | 0 |
| FCT-30 | 2026-12-19T18:25 to 2026-12-20T12:54 | 13 | 4 | 9 | 0 |
| FCT-29 | 2026-12-17T15:11 to 2026-12-19T18:25 | 5 | 4 | 1 | 0 |
| FCT-28, the second | 2026-12-17T15:09 to 2026-12-17T15:11 | 0 | 0 | 0 | 0 |
| FCT-28, the first | 2026-12-15T23:24 to 2026-12-17T15:09 | 14 | 0 | 14 | 0 |

## Was anything left out a Desktop decision?

- **The tick's tasks: no.** From 2026-12-15 to 2026-12-30 they are 207 check-ins (OODA), 22 diagnoses (DIAG) and 13 reviews (REVIEW), and
  nothing else.
- **The eight filings: no, with one near case.** I read each one's opening sections. They report something seen and ask for an answer, and a
  filing is never launched. The near case is `18aaab71`, from arnold: its section 4 records what the operator had decided about his health app.
  The task that acted on it, `b7085fce` (FAC-734), is still counted.
- **Only one window went quiet because of a filing,** the filing's own case. In the other three that held filings, tasks the session filed
  itself are still counted (5, 1 and 4).

## Limits

- The counts are the tasks the reading sees. Whether the notice would have fired also depends on design notes written in the window. That is read
  from file times, which a later edit changes, so it is not replayed here.
- Two windows overlap others, because a handoff whose file time is not on its named date is placed at midnight of that date. This is as the code
  did it before.
- Five tasks in the FCT-31 window have no task file recorded. They are counted, before and after.
