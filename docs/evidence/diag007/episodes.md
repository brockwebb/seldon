# Each wait of factory's build queue beside what factory's passes did during it

Pass log files read: ['seldon_dispatch.20261125T235046Z.log', 'seldon_dispatch.20261202T011227Z.log', 'seldon_dispatch.20261205T215713Z.log', 'seldon_dispatch.log']; passes 8947, first 2026-11-01T12:03:09Z, last 2026-12-10T03:32:35Z. Window from 2026-12-03T13:32:44Z. Point to look 0.196 h (11.8 min; factory state/age_watch.json, computed 2026-12-09T09:19:02Z).

## 1. The pass cadence in the window

- Passes: 1285. Fire to next fire, passes that held nothing in the foreground: median 308 s (5.1 min), p80 388 s, n 1223.
- The point to look is 2.29 polls.

| what the pass did | passes |
|---|---|
| stopped | 681 |
| nothing eligible or launched | 307 |
| launched only a check-in | 112 |
| launched a build under a supervisor | 80 |
| launched a build in the foreground | 60 |
| refused whole for a lease | 43 |
| ran a release trial's gate and launched no build | 2 |

| day | passes | launched a build | refused whole for a lease | launched only a check-in | stopped |
|---|---|---|---|---|---|
| 2026-12-03 | 85 | 0 | 2 | 11 | 0 |
| 2026-12-04 | 222 | 0 | 9 | 38 | 0 |
| 2026-12-05 | 195 | 3 | 11 | 41 | 0 |
| 2026-12-06 | 180 | 17 | 2 | 5 | 157 |
| 2026-12-07 | 272 | 0 | 0 | 0 | 272 |
| 2026-12-08 | 253 | 1 | 0 | 0 | 252 |
| 2026-12-09 | 64 | 33 | 18 | 14 | 0 |
| 2026-12-10 | 14 | 6 | 4 | 5 | 0 |

## 2. The count's factory `queue_not_moving` rows since the window's start, by length

Letters: a stop, b scheduled gate, t release trial's gate, d refused whole for a lease, L launched only a check-in, n nothing eligible, x crashed, o other, e overlapped a seldon scheduled run.

**Longer than the point to look (0.196 h): 27 rows, 10.4 counted hours.**

- Lost passes inside the wait: none 1, one 12, two 4, three 3, four or more 7.
- Start to the first pass that fired: median 317 s, max 1110 s (n 27). Inside the launching pass, fire to launch: median 82 s, max 1017 s (n 21).
- Waits with one or more lost pass of each kind (a wait can have several): a 1; t 2; d 10; L 24; n 5; e 1; none 1.

**At or under the point to look: 167 rows, 12.7 counted hours.**

- Lost passes inside the wait: none 152, one 12, two 1, three 0, four or more 2.
- Start to the first pass that fired: median 271 s, max 379 s (n 128). Inside the launching pass, fire to launch: median 95 s, max 1795 s (n 121).
- Waits with one or more lost pass of each kind (a wait can have several): a 3; b 1; d 4; L 5; n 2; o 1; e 12; none 141.

**Longer than the point, since the stop's lift (2026-12-08T22:56Z): 16 rows, 6.1 counted hours.**

- Lost passes inside the wait: none 1, one 7, two 3, three 3, four or more 2.
- Start to the first pass that fired: median 318 s, max 1110 s (n 16). Inside the launching pass, fire to launch: median 86 s, max 1017 s (n 16).
- Waits with one or more lost pass of each kind (a wait can have several): t 2; d 8; L 14; e 1; none 1.

**At or under the point, since the stop's lift (2026-12-08T22:56Z): 26 rows, 2.9 counted hours.**

- Lost passes inside the wait: none 20, one 6, two 0, three 0, four or more 0.
- Start to the first pass that fired: median 312 s, max 333 s (n 25). Inside the launching pass, fire to launch: median 44 s, max 1795 s (n 24).
- Waits with one or more lost pass of each kind (a wait can have several): a 1; b 1; L 4; o 1; e 1; none 20.

### Every row longer than the point to look

| start | end | counted h | ended by | to first fire, s | lost passes | in the launching pass, s (ran first) | holders the refused passes named | seldon scheduled run overlapped |
|---|---|---|---|---|---|---|---|---|
| 2026-12-04T02:56:19Z | 2026-12-04T03:11:00Z | 0.24 | dispatcher (by itself) | 171.0 | L n | none (-) |  |  |
| 2026-12-04T05:27:53Z | 2026-12-04T05:53:37Z | 0.43 | dispatcher (by itself) | 310.0 | n L n n | none (-) |  |  |
| 2026-12-04T11:50:13Z | 2026-12-04T12:27:06Z | 0.61 | dispatcher (by itself) | 494.0 | n n n L n | none (-) |  |  |
| 2026-12-04T14:34:11Z | 2026-12-04T15:28:46Z | 0.91 | a task session (SEL-134) | 234.0 | L n L n n L n n | none (-) |  |  |
| 2026-12-05T20:26:13Z | 2026-12-05T20:42:49Z | 0.28 | dispatcher (by itself) | 226.0 | d | 303.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-05T21:27:31Z | 2026-12-05T21:59:49Z | 0.54 | dispatcher (by itself) | 270.0 | L n n n n | none (-) |  |  |
| 2026-12-05T22:46:22Z | 2026-12-05T22:59:36Z | 0.22 | dispatcher (by itself) | 318.0 | L | 74.0 (-) |  |  |
| 2026-12-06T00:02:03Z | 2026-12-06T00:15:48Z | 0.23 | dispatcher (by itself) | 328.0 | L | 53.0 (-) |  |  |
| 2026-12-06T13:11:33Z | 2026-12-06T13:23:40Z | 0.20 | a Desktop thread | 316.0 | L | 51.0 (-) |  |  |
| 2026-12-06T13:57:10Z | 2026-12-06T14:11:47Z | 0.24 | dispatcher (by itself) | 333.0 | L | 159.0 (-) |  |  |
| 2026-12-06T17:52:56Z | 2026-12-08T22:50:29Z | 0.40 | dispatcher (by itself) | 320.0 | a a a L d L a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a | none (-) | environment_in_flight: seldon task 6dded45d phase pass |  |
| 2026-12-09T01:07:26Z | 2026-12-09T01:22:15Z | 0.25 | dispatcher (by itself) | 317.0 | L | 124.0 (-) |  |  |
| 2026-12-09T01:59:39Z | 2026-12-09T02:25:30Z | 0.43 | dispatcher (by itself) | 323.0 | d d L | 47.0 (-) | environment_in_flight: seldon task eaf02d89 phase merge; environment_in_flight: seldon task none phase pass |  |
| 2026-12-09T04:40:57Z | 2026-12-09T05:05:58Z | 0.42 | dispatcher (by itself) | 333.0 | d d L | 37.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-09T06:24:39Z | 2026-12-09T07:01:24Z | 0.61 | dispatcher (by itself) | 323.0 | d d d L | 63.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-09T08:07:50Z | 2026-12-09T08:34:21Z | 0.44 | dispatcher (by itself) | 332.0 | L d | 113.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-09T10:56:01Z | 2026-12-09T11:48:01Z | 0.43 | dispatcher (by itself) | 321.0 | d d L | 154.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-09T13:05:42Z | 2026-12-09T14:34:24Z | 1.18 | dispatcher (by itself) | 322.0 | L d d d d d d d L | 40.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-09T16:20:46Z | 2026-12-09T16:33:03Z | 0.20 | dispatcher (by itself) | 311.0 | L | 82.0 (-) |  |  |
| 2026-12-09T16:46:49Z | 2026-12-09T16:59:34Z | 0.21 | dispatcher (by itself) | 316.0 | L | 59.0 (-) |  |  |
| 2026-12-09T20:13:39Z | 2026-12-09T20:49:06Z | 0.28 | dispatcher (by itself) | 1110.0 | - | 1017.0 (-) |  |  |
| 2026-12-09T21:34:27Z | 2026-12-09T21:47:20Z | 0.21 | dispatcher (by itself) | 318.0 | L | 91.0 (-) |  | gate_run scheduled full pass 1179.879 s |
| 2026-12-09T23:07:55Z | 2026-12-09T23:35:04Z | 0.20 | dispatcher (by itself) | 314.0 | tL | 103.0 (-) |  |  |
| 2026-12-10T00:00:51Z | 2026-12-10T00:25:05Z | 0.40 | dispatcher (by itself) | 312.0 | tL | 143.0 (-) |  |  |
| 2026-12-10T01:11:50Z | 2026-12-10T01:29:13Z | 0.29 | dispatcher (by itself) | 312.0 | d d | 36.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-10T01:48:02Z | 2026-12-10T02:05:30Z | 0.29 | dispatcher (by itself) | 313.0 | L d | 51.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-10T02:39:42Z | 2026-12-10T02:52:52Z | 0.22 | dispatcher (by itself) | 312.0 | L | 103.0 (-) |  |  |

## 3. The family's events as the watch counts them (family_rows.md section 4)

An event made of a raise ends at the raise; the wait itself is the count's row with the same start (within 5 s), read to its own end. An event with no such row is read to the event's end.

| # | start | raised or ended | the wait's end | counted h | to first fire, s | lost passes | in the launching pass, s (ran first) | holders named by the refused passes | e |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-04T07:23:00Z | 2026-12-04T08:05:22Z | 2026-12-04T08:05:22Z (no row) |  | 320.0 | n n n L n n | none (-) |  |  |
| 2 | 2026-12-04T08:45:50Z | 2026-12-04T09:26:23Z | 2026-12-04T09:26:23Z (no row) |  | 330.0 | n L n n n n | none (-) |  |  |
| 3 | 2026-12-04T10:52:20Z | 2026-12-04T10:58:10Z | 2026-12-04T10:58:10Z (no row) |  | 350.0 | - | 0.0 (-) |  |  |
| 4 | 2026-12-04T11:50:13Z | 2026-12-04T12:06:10Z | 2026-12-04T12:27:06Z | 0.61 | 494.0 | n n n L n | none (-) |  |  |
| 5 | 2026-12-04T14:32:31Z | 2026-12-04T14:47:39Z | 2026-12-04T14:47:39Z (no row) |  | 334.0 | L n | none (-) |  |  |
| 6 | 2026-12-05T01:33:58Z | 2026-12-05T02:08:33Z | 2026-12-05T02:08:33Z (no row) |  | 333.0 | L L L L n | 0.0 (-) |  |  |
| 7 | 2026-12-05T18:00:17Z | 2026-12-05T18:18:35Z | 2026-12-05T18:18:35Z (no row) |  | 403.0 | d L | none (-) | lease_held:  task  phase  |  |
| 8 | 2026-12-05T21:27:32Z | 2026-12-05T21:37:09Z | 2026-12-05T21:59:49Z | 0.54 | 270.0 | L n n n n | none (-) |  |  |
| 9 | 2026-12-06T03:00:07Z | 2026-12-06T10:28:35Z | 2026-12-06T10:28:10Z | 0.09 | 327.0 | a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a | none (-) |  |  |
| 10 | 2026-12-06T13:11:33Z | 2026-12-06T13:23:40Z | 2026-12-06T13:23:40Z | 0.20 | 316.0 | L | 51.0 (-) |  |  |
| 11 | 2026-12-06T13:57:11Z | 2026-12-06T14:05:49Z | 2026-12-06T14:11:47Z | 0.24 | 333.0 | L | 159.0 (-) |  |  |
| 12 | 2026-12-06T17:52:59Z | 2026-12-06T18:18:58Z | 2026-12-08T22:50:29Z | 0.40 | 320.0 | a a a L d L a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a | none (-) | environment_in_flight: seldon task 6dded45d phase pass |  |
| 13 | 2026-12-08T22:50:29Z | 2026-12-08T23:12:19Z | 2026-12-08T23:26:42Z | 0.08 | 74.0 | a | 1795.0 (b) |  |  |
| 14 | 2026-12-09T01:59:40Z | 2026-12-09T02:13:34Z | 2026-12-09T02:25:30Z | 0.43 | 323.0 | d d L | 47.0 (-) | environment_in_flight: seldon task eaf02d89 phase merge; environment_in_flight: seldon task none phase pass |  |
| 15 | 2026-12-09T04:40:58Z | 2026-12-09T05:01:36Z | 2026-12-09T05:05:58Z | 0.42 | 333.0 | d d L | 37.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 16 | 2026-12-09T06:24:41Z | 2026-12-09T06:40:48Z | 2026-12-09T07:01:24Z | 0.61 | 323.0 | d d d L | 63.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 17 | 2026-12-09T10:56:04Z | 2026-12-09T11:45:48Z | 2026-12-09T11:48:01Z | 0.43 | 321.0 | d d L | 154.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 18 | 2026-12-09T13:05:43Z | 2026-12-09T13:19:59Z | 2026-12-09T14:34:24Z | 1.18 | 322.0 | L d d d d d d d L | 40.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 19 | 2026-12-09T23:07:57Z | 2026-12-09T23:22:37Z | 2026-12-09T23:35:04Z | 0.20 | 314.0 | tL | 103.0 (-) |  |  |
| 20 | 2026-12-10T00:00:53Z | 2026-12-10T00:18:46Z | 2026-12-10T00:25:05Z | 0.40 | 312.0 | tL | 143.0 (-) |  |  |
| 21 | 2026-12-10T01:11:51Z | 2026-12-10T01:26:07Z | 2026-12-10T01:29:13Z | 0.29 | 312.0 | d d | 36.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 22 | 2026-12-10T01:48:03Z | 2026-12-10T02:01:50Z | 2026-12-10T02:05:30Z | 0.29 | 313.0 | L d | 51.0 (-) | environment_in_flight: seldon task none phase pass |  |

- Of events 1 to 14 (the task's count), 14: a 3; b 1; d 3; L 11; n 6; none 1.

- Of events 15 on (after filing), 8: t 2; d 6; L 7.

## 4. seldon's scheduled runs on record

- 4 record(s): 2026-12-05T00:32:03Z to 2026-12-05T01:12:49Z gate_run scheduled full pass 2445.004 s; 2026-12-05T03:18:27Z to 2026-12-05T04:02:22Z gate_run scheduled full pass 2634.09 s; 2026-12-09T21:06:11Z to 2026-12-09T22:10:56Z gate_run scheduled full pass 1179.879 s; 2026-12-09T22:10:56Z to 2026-12-09T22:10:56Z gate_reach_recorded 0 s.
