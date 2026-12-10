# SEL-217 replay: factory's passes that launched only a check-in, and the build the next pass launched

Read-only over factory `/Users/brock/GitHub/factory`. Pass log files: ['seldon_dispatch.20261125T235046Z.log', 'seldon_dispatch.20261202T011227Z.log', 'seldon_dispatch.20261205T215713Z.log', 'seldon_dispatch.log']. Event store `.git/seldon/events.jsonl`. Window from 2026-12-08T22:56:00Z to 2026-12-10T03:32:00Z (DIAG-007's). Tool: `docs/evidence/serial_lane_and_build/tools/replay.py` (DIAG-007's readers).

## 1. Each pass that launched only a check-in

A build "eligible at the check-in's pass" is one the record shows no reason to have waited: registered before that pass fired, and named by no event between that fire and the fire of the pass that launched it (a refusal of a whole pass for a sibling's lease, `environment_in_flight` or `lease_held`, is the pass's and not the build's: the check-in's own pass passed that review). When the next pass launched no build, the first later pass that did is read the same way, with the passes between named by DIAG-007's letters.

| pass fired | check-in | next pass fired | s to next | build launched by | build | registered | events on the build between | verdict |
|---|---|---|---|---|---|---|---|---|
| 2026-12-09T01:12:43Z | OODA-340 | 2026-12-09T01:20:11Z | 448 | the next pass | FAC-325 (31374e1f) | 2026-12-06T17:36:01Z | none | eligible at the check-in's pass |
| 2026-12-09T02:17:03Z | OODA-341 | 2026-12-09T02:24:43Z | 460 | the next pass | FAC-309 (3f13100a) | 2026-12-06T00:53:41Z | none | eligible at the check-in's pass |
| 2026-12-09T04:58:55Z | OODA-343 | 2026-12-09T05:05:21Z | 386 | the next pass | FAC-316 (b267fa44) | 2026-12-06T14:06:43Z | none | eligible at the check-in's pass |
| 2026-12-09T06:53:47Z | OODA-344 | 2026-12-09T07:00:21Z | 394 | the next pass | FAC-324 (6f3fb598) | 2026-12-06T17:28:34Z | none | eligible at the check-in's pass |
| 2026-12-09T08:13:22Z | OODA-345 | 2026-12-09T08:20:09Z | 407 | 2026-12-09T08:32:28Z, after d | FAC-322 (0e8045f6) | 2026-12-06T16:45:02Z | none | eligible at the check-in's pass |
| 2026-12-09T11:38:38Z | OODA-347 | 2026-12-09T11:45:27Z | 409 | the next pass | FAC-328 (b349f4ca) | 2026-12-08T23:51:49Z | none | eligible at the check-in's pass |
| 2026-12-09T13:11:04Z | OODA-349 | 2026-12-09T13:19:36Z | 512 | 2026-12-09T14:33:44Z, after d d d d d d d L | FAC-329 (e5bef084) | 2026-12-09T01:19:52Z | none | eligible at the check-in's pass |
| 2026-12-09T14:27:32Z | OODA-350 | 2026-12-09T14:33:44Z | 372 | the next pass | FAC-329 (e5bef084) | 2026-12-09T01:19:52Z | none | eligible at the check-in's pass |
| 2026-12-09T16:25:57Z | OODA-353 | 2026-12-09T16:31:41Z | 344 | the next pass | FAC-334 (730f0a5a) | 2026-12-09T03:42:10Z | none | eligible at the check-in's pass |
| 2026-12-09T16:52:05Z | OODA-354 | 2026-12-09T16:58:35Z | 390 | the next pass | FAC-335 (3229cb2e) | 2026-12-09T05:02:12Z | none | eligible at the check-in's pass |
| 2026-12-09T18:04:12Z | OODA-356 | 2026-12-09T18:09:58Z | 346 | the next pass | FAC-338 (015634d7) | 2026-12-09T06:24:20Z | none | eligible at the check-in's pass |
| 2026-12-09T21:39:45Z | OODA-361 | 2026-12-09T21:45:49Z | 364 | the next pass | FAC-351 (895e257e) | 2026-12-09T19:31:51Z | none | eligible at the check-in's pass |
| 2026-12-09T22:14:54Z | OODA-362 | 2026-12-09T22:20:39Z | 345 | the next pass | FAC-352 (c7562451) | 2026-12-09T19:32:47Z | none | eligible at the check-in's pass |
| 2026-12-09T23:13:09Z | OODA-363 | 2026-12-09T23:33:21Z | 1212 | the next pass | FAC-339 (7540b7cb) | 2026-12-09T07:06:50Z | none | eligible at the check-in's pass |
| 2026-12-10T00:06:03Z | OODA-364 | 2026-12-10T00:22:42Z | 999 | the next pass | FAC-340 (69fb0fe8) | 2026-12-09T07:40:04Z | none | eligible at the check-in's pass |
| 2026-12-10T00:48:08Z | OODA-365 | 2026-12-10T00:53:55Z | 347 | the next pass | FAC-355 (0eedb639) | 2026-12-09T22:16:53Z | none | eligible at the check-in's pass |
| 2026-12-10T01:53:15Z | OODA-366 | 2026-12-10T01:58:52Z | 337 | 2026-12-10T02:04:39Z, after d | FAC-357 (f4ee05ee) | 2026-12-10T00:25:44Z | none | eligible at the check-in's pass |
| 2026-12-10T02:17:50Z | OODA-367 | 2026-12-10T02:23:27Z | 337 | the next pass | FAC-358 (5dbf8d50) | 2026-12-10T00:27:27Z | none | eligible at the check-in's pass |
| 2026-12-10T02:44:54Z | OODA-368 | 2026-12-10T02:51:09Z | 375 | the next pass | FAC-359 (ad2fdc15) | 2026-12-10T00:29:25Z | none | eligible at the check-in's pass |

Passes that launched only a check-in, with a next pass: **19** (DIAG-007's count: 19). The next pass launched a build eligible at the check-in's pass: **16**. A later pass did, after passes that launched no build: **3**. The build became eligible later: 0. No build launched since: 0.

For the 16, fire to next fire: median 380 s, min 337 s, max 1212 s.

Under SEL-217 the pass that launched the check-in launches that build too, so the passes that launched only a check-in while a build was eligible fall from 19 to 0 (predicted 19 to 0; 0 of the 19 had no build eligible at that pass by the record).

Refutation condition (the task's): fewer than 15 of the 19 had a build the same evaluation held eligible. Read: 19. Not refuted.

## 2. The count's long rows that include such a pass, replayed

Point to look 0.196 h (factory `state/age_watch.json`, computed 2026-12-09T09:19:02Z). A row is replayed from its first check-in-only pass whose build was eligible there (section 1): under SEL-217 the build launches in that pass just after the check-in, so the wait ends at the check-in's `dispatch_launched` record instead of the row's end, and the replayed hours are the counted hours less (row end - that record). The count's hours are the watch's, not the wall's, and can start after the row's start; a replayed 0.00 is a row whose counted hours began after the check-in's launch, which the count would not hold at all.

| start | end | counted h | lost passes | check-in pass that would launch the build | saved s | replayed h | under the point |
|---|---|---|---|---|---|---|---|
| 2026-12-09T01:07:26Z | 2026-12-09T01:22:15Z | 0.25 | L | 2026-12-09T01:12:43Z | 446 | 0.12 | yes |
| 2026-12-09T01:59:39Z | 2026-12-09T02:25:30Z | 0.43 | d d L | 2026-12-09T02:17:03Z | 366 | 0.33 | no |
| 2026-12-09T04:40:57Z | 2026-12-09T05:05:58Z | 0.42 | d d L | 2026-12-09T04:58:55Z | 362 | 0.32 | no |
| 2026-12-09T06:24:39Z | 2026-12-09T07:01:24Z | 0.61 | d d d L | 2026-12-09T06:53:47Z | 378 | 0.51 | no |
| 2026-12-09T08:07:50Z | 2026-12-09T08:34:21Z | 0.44 | L d | 2026-12-09T08:13:22Z | 1196 | 0.11 | yes |
| 2026-12-09T10:56:01Z | 2026-12-09T11:48:01Z | 0.43 | d d L | 2026-12-09T11:38:38Z | 497 | 0.30 | no |
| 2026-12-09T13:05:42Z | 2026-12-09T14:34:24Z | 1.18 | L d d d d d d d L | 2026-12-09T13:11:04Z | 4821 | 0.00 | yes |
| 2026-12-09T16:20:46Z | 2026-12-09T16:33:03Z | 0.20 | L | 2026-12-09T16:25:57Z | 392 | 0.10 | yes |
| 2026-12-09T16:46:49Z | 2026-12-09T16:59:34Z | 0.21 | L | 2026-12-09T16:52:05Z | 390 | 0.10 | yes |
| 2026-12-09T20:13:39Z | 2026-12-09T20:49:06Z | 0.28 | - | - | - | 0.28 | no |
| 2026-12-09T21:34:27Z | 2026-12-09T21:47:20Z | 0.21 | L | 2026-12-09T21:39:45Z | 427 | 0.10 | yes |
| 2026-12-09T23:07:55Z | 2026-12-09T23:35:04Z | 0.20 | tL | 2026-12-09T23:13:09Z | 416 | 0.08 | yes |
| 2026-12-10T00:00:51Z | 2026-12-10T00:25:05Z | 0.40 | tL | 2026-12-10T00:06:03Z | 454 | 0.28 | no |
| 2026-12-10T01:11:50Z | 2026-12-10T01:29:13Z | 0.29 | d d | - | - | 0.29 | no |
| 2026-12-10T01:48:02Z | 2026-12-10T02:05:30Z | 0.29 | L d | 2026-12-10T01:53:15Z | 707 | 0.09 | yes |
| 2026-12-10T02:39:42Z | 2026-12-10T02:52:52Z | 0.22 | L | 2026-12-10T02:44:54Z | 417 | 0.10 | yes |

Long rows: 16 (DIAG-007: 16). Including a check-in-only pass: 14 (DIAG-007: 14), of which 7 lost only such passes (`L`, or `tL` where a release trial's gate ran first; DIAG-007 named 5 with `L` alone). Replayed shorter: 14. Replayed at or under the point to look: 9; of the 7 that lost only such passes, 6. The hypothesis predicted DIAG-007's 5 `L`-only rows under the point (about 0.10 h each) and the other 9 rows one poll shorter.
