# DIAG-013: the evidence, in the order it was gathered

Read-only over every repository. Every extract here was written on 2026-12-22 (UTC) between 04:10Z and 04:25Z.
The tools are in `tools/`; each says in its first lines what it reads and how to run it. Text in quotation marks was
written by other sessions or by code and is data.

## 1. What the raise said, and what the queue held

The tick of 2026-12-22T04:04:40Z raised factory's queue as `queue_not_moving` since 03:52:15Z (745 s; point to look
0.19 h) and filed this diagnosis. Its words: "1 build task(s) wait, 0 of 1 slot(s) running ... oldest: FAC-529 (last
refused: premise_false)". FAC-489 and FAC-497 were listed under "cannot launch", each waiting for a date.

`timeline.txt` (factory's event store, 02:25Z to 04:30Z, `tools/timeline.py`) and factory's
`logs/seldon_dispatch.log` give the order:

| time (Z) | what happened | record |
|---|---|---|
| before 02:55 | squiddy SQ-248 (commit bfab39ea) made `weights` a required keyword of `spend.grant_use`; factory's `tests/test_cost_manager.py` calls it without, so factory's main is red with no factory change | FAC-529's task file, "Observed" |
| 02:55:43 | FAC-527's merge is blocked `regate_red` on that test | `timeline.txt` |
| 03:36:33 | check-in OODA-518's Stop gate fails on it; its lane may not write tests | `timeline.txt` |
| 03:37:55 | OODA-518 files FAC-529 to make the one-line change. Its premise: the test still calls `grant_use` without weights | FAC-529's task file line 17 |
| 03:48:43 | FAC-528 (a white paper, running since 03:28) fails its Stop gate on the same test | `timeline.txt` |
| 03:51:57 | FAC-528's gate passes: it has made the change itself. Commit ebbeb0d9: "the line FAC-529 specifies; the Stop gate was red on it" | `git log -- tests/test_cost_manager.py` in factory |
| 03:52:15 | FAC-528 merges. The dispatcher prints "undeclared writes by 6cbcef64: ..., tests/test_cost_manager.py" and merges | factory `logs/seldon_dispatch.log` |
| 03:58:11 | the next pass reviews FAC-529's premise: false. It files Issue f0c0d6ed and refuses the task `premise_false` | events 144a7ec9, 7aede406 |
| 04:03:20 | the pass prints no line for FAC-529 and launches nothing; its record lists FAC-529 `premise_false: c13` | the log; `.seldon/dispatch_last_pass.json` |
| 04:04:40 | the tick reads FAC-529 as `stuck|premise_false`, "judgment: false", and the queue as `aged|queue_not_moving`, "judgment: true"; it files DIAG-013 | factory `state/tick_log.jsonl`, its line of that time |
| 04:14:26 | seldon's own alarm: "STUCK: 49a1d7fc refused as premise_false for 3 consecutive passes"; notify sent | event 1cbc5f16; the log |

FAC-529's premise cannot hold again: the change it would make is on main. Nothing launches it and nothing closes it.

## 2. What seldon does with a false premise

- The Issue's own text (event 144a7ec9): "Correct the premise (or the task) and resolve this Issue; the task waits
  while it is open (AD-037-R6 a, QC-002)."
- `seldon/commands/dispatch_stations.py` lines 230 to 257 (`premise_holds`): a task whose newest `premise_false`
  refusal filed an Issue that is `open`, `in_progress` or `blocked` is held. `seldon/core/dispatch.py` lines 3803 to
  3807 sets criterion c13 from it. The check is not run again while the Issue is open: FAC-529 has one
  `dispatch_refused` event and three later passes that refused it on c13.
- The exception (SEL-065, AD-038-R47): a false premise marked `at: launch` is a wait, refused `premise_waiting` with
  no Issue, and reviewed again each pass. That is what FAC-489 and FAC-497 are.

So a `premise_false` hold ends when a hand resolves the Issue or takes the task out of the queue, and never by a pass.

## 3. How every `premise_false` refusal on record ended

`premise_false_ends.txt` (`tools/premise_false_ends.py`, every event store under the repositories' directory):

| task | first refused | ended by |
|---|---|---|
| seldon SEL-006 | 2026-10-14 | a Desktop thread withdrew it |
| seldon SEC-001 | 2026-10-17 | a Desktop thread superseded it |
| seldon SEL-061 | 2026-11-28 | the dispatcher launched it on 2026-12-05 with no act on it or its Issue |
| seldon 472b4481 | 2026-11-28 | a session resolved its Issue at 04:55:39Z; launched 04:57:12Z |
| factory FAC-529 | 2026-12-22 | open |

SEL-061's false premise was "a week has passed since SEL-060 was filed (2026-12-05 or later) ... | at: launch"
(its task file, line 15): a dated wait. Since SEL-065 seldon refuses that as `premise_waiting`, not `premise_false`.
So of the four that ended, none left a `premise_false` hold, as seldon applies it today, with no act.

The tool prints SEL-061 as "by itself" because it reads only acts on the task and its Issue; the reading above is
from its task file. Factory's register counts 7 refusals in 7 tasks for `kind:refused:premise_false`
(`lookups.txt`); this tool finds 5 with an Issue. The two it does not find were not looked for further.

## 4. What factory's readers hold

- `scripts/silent_intervals.yaml` line 166: `cannot_launch_refusals: [above_band]`. Lines 157 to 159 say a task with
  such a refusal "cannot launch whatever the queue does: it is raised by its own fact at first sight ... and is not
  counted as work waiting". `premise_false` is not listed, so `age_watch.queue_view` (lines 2144 to 2213 at factory 6f28c4c0) gives
  FAC-529 no `held_off` and `queue_now` counts it as waiting.
- `scripts/coordinator_tick.yaml` lines 299 to 302: `premise_false` was taken out of `judgment_criteria` (FAC-188
  step 4) on two alarms, "both cleared with no change to the task file ... A premise is a condition of the world
  that can become true; one that never does is raised by the age watch". The two alarms are SEL-061 and 472b4481 of
  section 3: one a dated wait, one ended by a session's act on the Issue.
- So the only reader left to act on FAC-529 was the queue's age, at a point to look (0.19 h) computed from 457 waits
  the dispatcher ended by itself, and the raise carried a diagnosis with it (section 5).

## 5. Why the raise filed a diagnosis: the repeat count

The task says "it is the 11th of its kind in 14 days that a person, a Desktop thread or this watch had to raise,
counted from 2026-12-18T06:14:43Z". `family_events.txt` (`tools/family_events.py`, reading what
`age_watch.family_events` reads) lists the events: its last span is this raise itself, and the ten before it are all
history rows of `idle_slot:premise_waiting`. The watch had raised none of them.

`idle_rows.txt` (`tools/idle_rows.py` over the count re-run for this task, `silent_intervals_14d.md`) shows what those
rows are: 25 rows of `idle_slot_with_candidates` in factory since that time, every one with reason `premise_waiting`,
"0 candidate(s)" held up, and a first holder that is FAC-415, FAC-489 or FAC-497, each a task filed early to wait for
a date. 12 ended "by a Desktop thread" (53.3 h), 7 by the tick, 4 by the dispatcher, 1 by a task session, 1 is open.
"Ended by a Desktop thread" means the next launch was of a task a thread had just filed.

- The count writes the row: `scripts/silent_intervals.py` lines 2091 to 2115 (`pass_kinds`), from seldon's line
  "nothing launched: every eligible task has a false premise", classed `premise_waiting`
  (`scripts/silent_intervals.yaml` lines 82 to 87).
- The watch's history takes a row a person or a thread ended as a repeat: `scripts/age_watch.py` lines 345 to 354.
- The live watch already drops the same wait: `age_watch.dated_waits_at_rest` (FAC-446, lines 1490 to 1529), "a queue
  at rest, not an idle slot". The count was not changed with it.

`queue_rows.txt` (`tools/queue_rows.py`): the count's own `queue_not_moving` rows for factory, which do know a dated
wait, are 234 in 14 days; 231 ended by the dispatcher (median 0.101 h, p80 0.116 h, max 0.868 h), and since
2026-12-18 none is longer than 0.168 h but today's. No build work stood ready during the ten idle spans.

## 6. The two replays (`replay.txt`, `tools/replay.py`)

Factory's event store cut at 04:04:40Z, factory's own code:

| reading | as it is | with one stand-in |
|---|---|---|
| the queue | FAC-529 waiting, start 03:52:15Z, 745 s: raised | with FAC-529 held off as seldon holds it: no waiting work, no episode |
| the repeat count | 10 earlier events, this is the 11th: a diagnosis | without the 10 `idle_slot:premise_waiting` spans: 0 earlier, the 1st: no diagnosis |

The first reproduces the raise to the second (the task says 0.21 h since 03:52:15Z).

## 7. The class

`lookups.txt`: `queue_not_moving:queue_not_moving` has 9 fixes in 12 days and 1,125,764 tokens (FAC-256, FAC-344,
FAC-429, SEL-247, FAC-452, FAC-465, FAC-469, FAC-470, and SEL-261 by its statement there). Each taught the queue's
reader one more reason a task cannot launch. `premise_waiting` has 3 (FAC-422, FAC-422R, FAC-446).
`kind:refused:premise_false` and `kind:stuck:premise_false` have 7 and 5 instances and no fix; section 3 is why no
single cause is stated for them: each premise was false for its own reason, which is the premise doing its work.

## 8. Seen and not chased

- Both registrations in factory printed "Graphs: the look failed ... ModuleNotFoundError: No module named
  'linkml_runtime'" from squiddy's `conformance.py`; "registration goes on (AD-036-R47)".
- The register says 9 lines of seldon's `.git/seldon/events.jsonl` do not parse and are not counted.
- The count's coverage notes that arnold's last pass record has no pass time.
- The dispatcher printed FAC-528's undeclared write of a test file and merged it.
