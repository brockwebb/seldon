# DIAG-012: the evidence

All times UTC. Read-only over every repository. seldon code at `9e6c592d`, factory code at its main of 2026-12-16 06:30
to 06:50. The tools are in `tools/`; each says how to run it.

| File | What it is |
|---|---|
| `replay.txt` | factory's queue as its own watch reads it at each raise, with the event store cut at that moment (`tools/replay.py`) |
| `forms.txt` | every dated `at: launch` premise on disk and the date seldon gives it (`tools/forms.py forms`) |
| `consumers.txt` | what the other readers of that date answer (`tools/consumers.py`) |
| `queue_rows.txt` | factory's queue rows since 2026-12-15T11:57:03Z, from the re-run count (`tools/forms.py rows`) |
| `silent_intervals_14d.md` | `scripts/silent_intervals.py count --days 14 --now 2026-12-16T06:27:33Z`, run with its outputs in `/tmp`; the CSV it names (1,816 rows) is not kept |
| `drafts/SEL-261.md` | the fix as filed |

## 1. The events since the kind's last fix closed (2026-12-15T11:57:03Z)

From factory `state/tick.json` `age_watch.raised.queue_not_moving`, the event store and the two check-ins' RESULTs.

| # | Wait began | Raised | What stood | Was build work able to launch? |
|---|---|---|---|---|
| 1 | 12-15T11:57:04Z | 12:19:34Z | FAC-462, a return written `After:` OODA-381, a check-in blocked since 12-12 | no, and nothing would have released it. A real stall |
| 2 | 12-15T17:09:30Z | 12-16T00:03:12Z | FAC-349, FAC-414, FAC-415: all dated waits | no, by design. A false raise |
| 3 | 12-16T06:19:55Z | 06:27:33Z | FAC-415 and FAC-468: dated waits. FAC-471, registered at 06:27:17Z | FAC-471, for 16 s. A false raise |
| 4 | 12-16T06:36:22Z | 06:48:47Z | FAC-415 and FAC-468 only | no, by design. A false raise, predicted here first |

## 2. Event 3, traced

- Event store: FAC-470 finished 06:19:55Z; check-in OODA-472 launched 06:25:55Z and registered FAC-471 at 06:27:17Z;
  FAC-471 launched 06:33:31Z, on the next pass after the check-in ended, and finished 06:36:22Z.
- The task's quoted words: "2 build task(s) wait ... oldest: FAC-468 (last refused: premise_waiting), FAC-471; FAC-415
  cannot launch: its premise...". FAC-468 is under "wait" and FAC-415 under "cannot launch". Both are dated waits.
- `.seldon/dispatch_last_pass.json` of 06:25:15Z: FAC-415's premise has `until: "2026-12-20"`; FAC-468's has
  `until: null`. The pass log prints "(until 2026-12-20)" for the first and nothing for the second.
- factory `scripts/silent_intervals.py` `queue_now` starts a wait at the later of the last build move and the moment
  the first waiting task was ready. FAC-468, read as ready since 05:33:40Z, moved that moment from 06:27:17Z back to
  06:19:55Z.
- `replay.txt`, 06:27:33Z: 457 s as it is; 15 s when the time is read.

## 3. The reader

`seldon/core/stations.py` lines 2765 to 2793. `_ISO_DATE_RE` and `_COMPACT_DATE_RE` both end in a word boundary after
the day. `T` and a digit are word characters, so `2026-12-16T18:03Z` and `202612161803` match neither.

`forms.txt`: 8 dated launch premises on disk, 2 read as no date (FAC-341, FAC-468). The 6 that are read compare whole
days. SEL-247's and SEL-065's tests hold whole days only.

FAC-341 (open from 2026-12-09, due 2026-12-10T23:00Z) was misread the same way. I replayed 10 raises from
2026-12-09T23:22:37Z to 2026-12-10T10:50:42Z both ways: FAC-341 is listed as waiting in each, and neither the start
nor the age changes, because other build work waited too. It caused no raise of those ten. (The replay cuts only
factory's store; other repositories are read as they are now.)

## 4. The prediction, and what came

Written before the tick, at about 06:39Z: FAC-471 has finished, so FAC-468 alone will be read as a moving queue and
raised at the first tick more than 0.12 h after 06:36:22Z.

| Tick | Age | Raised |
|---|---|---|
| 06:42:05Z | 0.095 h | no |
| 06:48:47Z | 0.207 h | yes: `factory\|queue\|aged\|queue_not_moving\|2026-12-16T06:36:22Z` |

`replay.txt`, 06:48:47Z: as it is, FAC-468 alone is waiting. When the time is read there is no waiting work at all.

The wait is also past 0.203 h, the point FAC-469 sets once the cache is recomputed. The new point would not have
stopped this raise.

## 5. Who else reads the date (`consumers.txt`)

- `seldon/core/returns.py` `dated_wait_until` (SEL-258) answers None for FAC-468, so a return into factory would be
  written `After:` it. It calls `date.fromisoformat`, which raises `ValueError` on a moment with a time.
- `seldon/core/stations.py` `premise_wait_expired` replaces the offset with UTC.
- factory `silent_intervals.premise_until_time` takes a bare date (local midnight, FAC-465) and a moment with an
  offset. Factory needs no change.

## 6. The point to look in force

`state/age_watch.json` was written 2026-12-15T14:02Z and is recomputed every 24 h. FAC-469 merged at 05:58:33Z with a
point of 0.203 h; event 3 was raised 29 minutes later on the cached 0.12 h. FAC-469's RESULT says it accepts that lag.

## 7. The rows that were not raised (`queue_rows.txt`)

Eleven rows since 11:57:03Z. Nine lasted 0.018 to 0.107 h and ended at a pass that launched the waiting task. The
other two are events 1 (0.868 h) and 3 (open at the count's end). Event 2 has no row: since FAC-465 and FAC-470 the
count holds off a dated wait, so it reads that stretch as no wait.
