# Each wait of factory's build queue beside what factory's passes did during it

Pass log files read: ['seldon_dispatch.20261125T235046Z.log', 'seldon_dispatch.20261202T011227Z.log', 'seldon_dispatch.20261205T215713Z.log', 'seldon_dispatch.log']; passes 9562, first 2026-11-01T12:03:09Z, last 2026-12-13T02:46:02Z. Window from 2026-12-11T23:33:34Z. Point to look 0.152 h (9.1 min; factory state/age_watch.json, computed 2026-12-12T09:28:04Z).

## 1. The pass cadence in the window

- Passes: 193. Fire to next fire, passes that held nothing in the foreground: median 316 s (5.3 min), p80 317 s, n 168.
- The point to look is 1.73 polls.

| what the pass did | passes |
|---|---|
| held by the machine's usage-limit record | 164 |
| launched a build in the foreground | 22 |
| refused whole for a lease | 4 |
| ran a release trial's gate and launched no build | 2 |
| ran the scheduled gate and launched no build | 1 |

| day | passes | launched a build | refused whole for a lease | launched only a check-in | stopped |
|---|---|---|---|---|---|
| 2026-12-11 | 3 | 2 | 1 | 0 | 0 |
| 2026-12-12 | 176 | 20 | 4 | 1 | 0 |
| 2026-12-13 | 14 | 0 | 2 | 0 | 0 |

## 2. The count's factory `queue_not_moving` rows since the window's start, by length

Letters: a stop, b scheduled gate, t release trial's gate, d refused whole for a lease, L launched only a check-in, u held by the machine's usage-limit record, n nothing eligible, x crashed, o other, e overlapped a seldon scheduled run.

**Longer than the point to look (0.152 h): 5 rows, 16.0 counted hours.**

- Lost passes inside the wait: none 1, one 2, two 0, three 0, four or more 2.
- Start to the first pass that fired: median 310 s, max 316 s (n 5). Inside the launching pass, fire to launch: median 137 s, max 236 s (n 4).
- Waits with one or more lost pass of each kind (a wait can have several): b 1; t 3; d 4; L 1; o 1; e 3.

**At or under the point to look: 18 rows, 1.7 counted hours.**

- Lost passes inside the wait: none 18, one 0, two 0, three 0, four or more 0.
- Start to the first pass that fired: median 310 s, max 314 s (n 18). Inside the launching pass, fire to launch: median 30 s, max 97 s (n 18).
- Waits with one or more lost pass of each kind (a wait can have several): none 18.

**Longer than the point, since the stop's lift (2026-12-08T22:56Z): 5 rows, 16.0 counted hours.**

- Lost passes inside the wait: none 1, one 2, two 0, three 0, four or more 2.
- Start to the first pass that fired: median 310 s, max 316 s (n 5). Inside the launching pass, fire to launch: median 137 s, max 236 s (n 4).
- Waits with one or more lost pass of each kind (a wait can have several): b 1; t 3; d 4; L 1; o 1; e 3.

**At or under the point, since the stop's lift (2026-12-08T22:56Z): 18 rows, 1.7 counted hours.**

- Lost passes inside the wait: none 18, one 0, two 0, three 0, four or more 0.
- Start to the first pass that fired: median 310 s, max 314 s (n 18). Inside the launching pass, fire to launch: median 30 s, max 97 s (n 18).
- Waits with one or more lost pass of each kind (a wait can have several): none 18.

### Every row longer than the point to look

| start | end | counted h | ended by | to first fire, s | lost passes | in the launching pass, s (ran first) | holders the refused passes named | seldon scheduled run overlapped |
|---|---|---|---|---|---|---|---|---|
| 2026-12-11T23:33:34Z | 2026-12-11T23:45:19Z | 0.20 | dispatcher (by itself) | 312.0 | d | 39.0 (-) | environment_in_flight: squiddy task none phase pass | gate_run scheduled full pass 1679.089 s |
| 2026-12-12T08:25:27Z | 2026-12-12T22:21:18Z | 13.93 | dispatcher (by itself) | 310.0 | tuL u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u d | 118.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-12T23:14:56Z | 2026-12-12T23:38:03Z | 0.39 | dispatcher (by itself) | 305.0 | td | 156.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2026-12-12T23:52:52Z | 2026-12-13T00:02:04Z | 0.15 | dispatcher (by itself) | 316.0 | - | 236.0 (-) |  | gate_run scheduled full pass 1887.107 s |
| 2026-12-13T00:35:07Z | 2026-12-13T02:47:39Z | 1.38 | dispatcher (by itself) | 307.0 | btu u u u u u u u u u u u d d o | none (-) | environment_in_flight: seldon task none phase pass; environment_in_flight: squiddy task none phase pass | gate_run scheduled full pass 1887.107 s; gate_reach_recorded 0 s |

## 3. The family's events as the watch counts them (family_rows.md section 4)

An event made of a raise ends at the raise; the wait itself is the count's row with the same start (within 5 s), read to its own end. An event with no such row is read to the event's end.

| # | start | raised or ended | the wait's end | counted h | to first fire, s | lost passes | in the launching pass, s (ran first) | holders named by the refused passes | e |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-12T08:25:28Z | 2026-12-12T08:42:25Z | 2026-12-12T22:21:18Z | 13.93 | 310.0 | tuL u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u u d | 118.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 2 | 2026-12-12T23:14:56Z | 2026-12-12T23:34:49Z | 2026-12-12T23:38:03Z | 0.39 | 305.0 | td | 156.0 (-) | environment_in_flight: seldon task none phase pass |  |
| 3 | 2026-12-13T00:35:07Z | 2026-12-13T01:28:36Z | 2026-12-13T02:47:39Z | 1.38 | 307.0 | btu u u u u u u u u u u u d d o | none (-) | environment_in_flight: seldon task none phase pass; environment_in_flight: squiddy task none phase pass | gate_run scheduled full pass 1887.107 s; gate_reach_recorded 0 s |

- Of events 1 to 14 (the task's count), 3: b 1; t 3; d 3; L 1; o 1; e 1.

- Of events 15 on (after filing), 0: .

## 4. seldon's scheduled runs on record

- 8 record(s): 2026-12-05T00:32:03Z to 2026-12-05T01:12:49Z gate_run scheduled full pass 2445.004 s; 2026-12-05T03:18:27Z to 2026-12-05T04:02:22Z gate_run scheduled full pass 2634.09 s; 2026-12-09T21:06:11Z to 2026-12-09T22:10:56Z gate_run scheduled full pass 1179.879 s; 2026-12-09T22:10:56Z to 2026-12-09T22:10:56Z gate_reach_recorded 0 s; 2026-12-11T22:17:30Z to 2026-12-11T23:45:50Z gate_run scheduled full pass 1679.089 s; 2026-12-11T23:45:50Z to 2026-12-11T23:45:50Z gate_reach_recorded 0 s; 2026-12-12T23:46:22Z to 2026-12-13T01:35:57Z gate_run scheduled full pass 1887.107 s; 2026-12-13T01:35:57Z to 2026-12-13T01:35:57Z gate_reach_recorded 0 s.
