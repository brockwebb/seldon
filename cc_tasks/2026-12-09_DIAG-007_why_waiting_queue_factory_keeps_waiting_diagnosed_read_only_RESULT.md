# RESULT: DIAG-007. Factory's queue is not stuck. With one slot, every pass that fires and launches no build adds five to six minutes, the watch's point to look sits at one such pass, and two designed acts lose most of them: a check-in's launch and seldon's pass lease

**What keeps producing this kind.** A wait of factory's one-slot queue is quantized by the dispatcher's poll. A
build finishes, and the next fire comes a median of 312 s later and launches the next build 44 s into that pass:
0.10 h, which is the median of the family in every repository. Each pass that fires in between and launches no
build adds 5 to 6 minutes. The point to look is 0.196 h, so one lost pass reaches it and two always cross it. Since
factory's stop was lifted (2026-12-08T22:56Z), 16 queue waits crossed it and 26 did not. Of the 26, 20 lost no
pass. Of the 16, 15 lost one or more, and four things lost them:

1. **A check-in's launch takes the pass (14 of the 16).** In a serial project the coordination lane's task goes
   first and the pass returns after launching it. The build that was eligible waits for the next fire.
2. **seldon's pass lease refuses factory's pass whole (8 of the 16).** Station (a) holds a consumer for the whole
   of its producer's `pass` and `merge` phases. Since seldon runs two lanes its lease is in those phases about a
   third of the day.
3. **A gate inside factory's own pass (2 of the 16, and event 13).** A release trial's gate or the scheduled gate
   runs 17 to 27 minutes in the pass's foreground. seldon records it on the pass lease; the watch does not read
   the lease.
4. **The operator's stop** (events 9, 12 and 13 of the task's 14). FAC-316 has taken it out.

Behind all four is the rule that raises them. The point is the 80th percentile of about 1,000 self-cleared queue
waits, and a third event in 14 days files a diagnosis. Factory's queue has about 30 waits a day, so the kind is
past its repeat count the day it is watched.

**What I am sure of** (each from a record, below).

- The contrast above: 152 of 167 short rows since 2026-12-03T13:32Z lost no pass; 26 of 27 long rows lost one or
  more. The dispatcher ended every one of the 16 since the lift. No person freed anything.
- The cause of condition 1 is three lines of seldon's serial pass, and it departs from AD-038-R40's own words.
- The episode this task was filed for (2026-12-09T01:59:40Z) was two passes refused naming seldon and one pass
  that launched only OODA-341. ADDENDUM 02 read all three and classed only the first two as holders.
- (c) is not a holder in factory, and (e) has not happened yet: no dispatcher has started a seldon scheduled run.
- When (e) does happen it will refuse factory's passes, and not for the gate. The gate marks the lease `gate`,
  which holds no consumer. The reach-table re-record that follows runs with the lease in `pass`: 2,703 s on the
  one run on record.
- 8 more events were raised after this task was filed, 4 of them (19 to 22, the last at 2026-12-10T01:48Z) after
  FAC-316, FAC-344 and FAC-345 had all merged. Those fixes changed the watch's words and took out the stop. They
  did not remove a lost pass.

**What I am not sure of.**

- Events 1 to 8 (2026-12-04 and 12-05, when factory had two slots) were classed by their passes' letters, and I
  opened two of their blocks. The passes printed their holders (`waits_on_unsatisfied`, `exclusive_waits`). I
  did not trace which fix answered each.
- Whether the stretches of seldon's `pass` phase, other than the re-record, write anything a consumer pinned to a
  release still reads. R17's stated reason is that consumers import the producer's primary checkout. SEL-114 and
  SEL-161 changed that, and no record re-reads R17 since. SEL-218 measures it.
- One long row with no lost pass (2026-12-09T20:13:39Z: 1,110 s to the first fire, 1,017 s inside the launching
  pass, the machine asleep for part of it). Not read.
- Why FAC-173, the recount DN-015 section 7 relies on to correct the percentile and the repeat count, was
  withdrawn on 2026-12-02T11:39Z by a Desktop thread. It has no replacement on record.

**The one observation that would settle the rest.** Factory's pass log for the first whole day after the releases
holding SEL-217 and SEL-218 are promoted there: the passes that fire between a build's finish and the next
build's launch. I expect none except a trial's or a scheduled gate's own pass, and the long rows to fall from 16 in
29 hours to about 3. If check-in-only passes or refusals naming seldon in phase `pass` are still there, a
condition is missing from this diagnosis.

**SFV class:** factory:queue | sfv: none (deterministic rules in the dispatcher's code and one in the watch's; no state of the pipeline was lost, invented or superseded: the boundary factory DIAG-020 drew for the same family in seldon; I did not re-read the taxonomy)

**Failure class:** factory:queue | seen before: first | cause: with one build slot a queue's wait is one poll plus one more for every pass that fires and launches no build, the watch's point to look sits at one such pass, and passes are lost to a check-in's launch that ends the serial pass, to station (a) holding factory for the whole of seldon's pass phase, and to a gate run in the pass's foreground that the watch does not read from the lease (record: seldon docs/evidence/diag007/counts.md sections 2 and 3; seldon seldon/commands/dispatch.py lines 2343 to 2349, seldon/core/stations.py lines 2508 to 2529 and seldon/commands/dispatch_gate.py lines 233 and 292 to 300 at commit f37d09c6) | change: removes the cause | sfv: none (deterministic rules in code; no state of the pipeline was lost, invented or superseded)

Recall used: none

- The hit `seldon:2026-12-03_DIAG-002_..._RESULT` was not opened. Its lesson (check the count's rows against what
  the passes printed before believing them) reached this session through its own notes and is the method here.
- What changed the approach was not a hit: factory DIAG-020's RESULT (the same family in seldon) and its evidence
  tools, which `family_rows.py` and `episodes.py` are adapted from; FAC-316's, FAC-344's and FAC-345's RESULTs;
  DN-015; and FAC-146's page, read for sections 2 to 7.
- The held copy of superpowers' `systematic-debugging` in factory-kg was not read: this task's `Network: none`
  gates the MCP call. The installed skill's text was read instead, phases 1 to 3.

Evidence, all under `docs/evidence/diag007/`: `counts.md` (every count cited here, and the addenda's (a) to (e));
`episodes.md` and `.json` (each wait beside its passes); `family_rows.md` and `family_events.json` (the 22 events);
`refusals.md`; `checkins_since_lift.md`; `seldon_lease_holds.md`; `silent_intervals_14d.md`, `.json` and `.csv`
(the re-run of `scripts/silent_intervals.py count --days 14` at 2026-12-10T03:45:36Z); `tools/` (nine scripts,
each read-only, each with its usage); `drafts/` (the three tasks as filed).

## The 22 events

The task counts 14 from 2026-12-03T13:32:44Z. The record now holds 22 (`counts.md` section 1).

| What it was | Events | Which | A real wait? |
|---|---|---|---|
| Two slots; the pass printed its holders | 8 | 1 to 8 | not read closely |
| The operator's stop | 2 | 9, 13 | no (his stop; FAC-316 takes it out) |
| A check-in-only pass, one each | 2 | 10, 11 | 5 to 6 minutes each, by design |
| Three lost passes between two stops | 1 | 12 | 0.40 h |
| Refused for seldon's lease, and a check-in-only pass | 7 | 14 to 18, 21, 22 | yes: up to 1.18 h (event 18) |
| A release trial's gate, then only a check-in | 2 | 19, 20 | 20 and 17 minutes, by design |

## The conditions

### 1. A wait with no lost pass is already half the point to look

- Rows since the lift that lost no pass: 312 s from the wait's start to the first fire, 44 s inside the launching
  pass (`episodes.md` section 2). The record fits launchd counting its `StartInterval` of 300 s from the exit of
  the pass that held the build; I did not read launchd's rule.
- Fire to fire with nothing in the foreground: median 308 s. The point to look is 2.29 polls. After FAC-345's
  recount it will be 0.147 h, 1.72 polls (FAC-345's RESULT). Then every wait that loses one pass is raised.
- `state/age_watch.json` was last computed at 2026-12-09T09:19Z and still holds 0.196 h.
- Where it could have been caught: FAC-189, which put `queue_not_moving` under DN-015's percentile (as factory
  DIAG-020's RESULT has it; `scripts/age_watch.yaml` gives the kind its own pool of the count's rows). DN-015
  section 3 chose the 80th percentile for waits that are "few and heavy-tailed" and kept DN-013's rule for
  samples that are "many and narrow". The queue pool has 1,014 samples that lie one poll apart.
- **Fix:** none filed. See "Not filed, and why".

### 2. A check-in's launch ends the serial pass

- `seldon/core/dispatch.py:3563` (`fifo`): the lane's tasks go first. `seldon/commands/dispatch.py:2322`:
  `review_launches(..., want=1)`. Lines 2344 to 2347: `if chosen.get("lane"): LANE.launch(...); return`, under
  "this pass ends and the next may launch a build".
- AD-038-R40 says a lane task takes no `max_parallel` slot and does not hold a build back. The parallel pass and
  the in-place holder both launch a lane task beside a build. The serial pass with no claim in flight is the one
  path that does not.
- Since the lift: 32 check-ins, 19 launched by a pass that launched nothing else, the next fire a median of 386 s
  later (`checkins_since_lift.md`). 14 of the 16 long rows include one; 5 lost only that pass.
- Example: 2026-12-10T00:48:08Z launched OODA-365 alone; FAC-355 launched at 00:53:55Z.
- 6 of the 32 check-ins were asked about factory's own queue. So a raise costs the queue a pass now and then, but
  the check-in runs about hourly whatever is raised.
- Where it could have been caught: SEL-054, whose serial pass ends at a lane launch by its own comment (I did not
  read its tests); and factory DIAG-004 (2026-12-02), which counted 143 check-in-only passes in 14 days and read
  them as a question for the watch.
- **Fix, in seldon:** SEL-217.

### 3. Station (a) holds factory for the whole of seldon's pass phase

- `seldon/core/stations.py:2508` to `:2529`: `HOLDING_PHASES = ("pass", "merge")`, because "each consumer's seldon
  and squiddy are editable installs of the producers' primary checkouts" (AD-037-R17, measured 2026-11-24).
- 46 of factory's 1,286 passes since 2026-12-03T13:32Z were refused whole: 25 naming seldon in phase `pass`, 2 in
  `merge`, 5 squiddy, 14 factory's own lease (`refusals.md`). 16 of the 25 fell on 2026-12-09, of 64 passes.
- What changed is seldon's second lane (2026-12-08T06:54Z). Before it, seldon's lease was released about 20 times
  a day after about an hour each, in the `session` phase, which holds no consumer. On 2026-12-09 it was released
  115 times, median 68 s, 17 over 300 s, 8.3 h in all (`seldon_lease_holds.md`; an upper bound, the journal does
  not split a hold by phase). 8.3 of 24 hours is 35%; factory was refused on 28% of its passes.
- Factory's filing `d59d94e1` (2026-12-09) reports the same refusals from the timers' side: both launchd jobs fire
  every 300 s, in step. It was open with no task answering it.
- Where it could have been caught: SEL-114 and SEL-161, which changed what a consumer reads without re-reading
  R17; SEL-181, which changed what seldon's lease does in a day.
- **Fix, in seldon:** SEL-218, which answers the filing.

### 4. A gate in the pass's foreground is on the lease, and the watch reads the last pass that finished

- Event 13: `scheduled gate: pass in 1634 s` inside the pass of 2026-12-08T22:56:47Z; raised at 23:12:19Z.
  Events 19 and 20: `release trial: running the full gate` in the passes of 2026-12-09T23:13:09Z (1,212 s) and
  2026-12-10T00:06:03Z (999 s); raised at 23:22:37Z and 00:18:46Z.
- `_gate_phase` marks the pass lease `phase: gate` with `gate: {call_site, log, offset, started_at}`
  (`seldon/commands/dispatch_worktree.py:1990`; call sites at `seldon/commands/dispatch_gate.py:233` and `:292`).
  `scripts/age_watch.py` reads no lease.
- **Fix, in factory:** FAC-373.

### 5. The re-record after seldon's scheduled gate runs in phase `pass` (ADDENDUM 03)

- `run_scheduled` runs the gate inside `_gate_phase` (`dispatch_gate.py:292`) and calls `record_reach` after the
  block closes (`:300`). `GR.record` then runs in the scratch checkout with the lease in `pass`. Only lines 147
  to 152 of `record_reach` write the primary: one file copied, one commit.
- The one re-record on record took 2,702.6 s (`gate_reach_recorded`, 2026-12-09T22:10:56Z, actor `human`). Run by
  the dispatcher, that is about eight factory fires refused in a row, and every other consumer's with them.
- **Fix, in seldon:** SEL-218, hypothesis 1.

## What the addenda asked

**ADDENDUM 01.** Item 1: `counts.md` section 2. (a) 3 of the 14, of which FAC-316 removes 2 (events 9 and 13;
event 12 keeps 0.40 h). (b) 1 (event 13). (c) 0: with one slot the wait begins at the build's finish, so no
foreground session lies inside it; FAC-327's session began after its episode ended. Item 2: (b) is neither
repository's missing line. seldon's pass already records the gate on its lease while it runs, and factory's watch
reads the last finished pass. The one fix for both repositories is factory's: read the lease (FAC-373). Nothing is
asked of seldon for it.

**ADDENDUM 02.** Item 1: (d) 3 of the 14 (one of them factory's own lease), 6 of the 8 raised since. Item 2: (b)
cannot take FAC-344's route as built, because FAC-344 reads the refusal line of a pass that has finished and a
gate's pass has not. It takes the route next to it: the lease of the pass in flight. (c) needs nothing.

**ADDENDUM 03.** Item 1: (e) 0 of the 22 events; 13 of the count's rows overlap one of three scheduled-site gate
runs, none started by a dispatcher, and in none did a factory refusal name seldon while the gate ran. No window
after SEL-208's promotion holds a dispatcher-started run yet. Item 2: both, in order. The gate is not a wait at
all for factory (phase `gate`). The re-record is a wait R17 does not intend, and the answer belongs to seldon:
mark the recording as the gate is marked (SEL-218). What is left, the table's copy and commit, is seconds, and
FAC-344 already names it. No change to the schedule is filed. Item 3: FAC-344 covers `scheduled_run_held` by its
rule and not by a test: "a reason outside the list is named by its code with no holder". The line is printed only
in a repository that declares `record`, which is seldon, and no pass has printed it yet, so no real block has been
read. FAC-344 is listed below with that gap.

## Is / is not

| | is | is not |
|---|---|---|
| Where | factory: 99 of 453 queue rows in 14 days past the point; 16 of 42 since the lift | hazbrief-mcp 0 of 36, aacps-ai-policy 0 of 11, squiddy 4 of 109 |
| When | a pass fires between a finish and the next launch and launches no build | no pass is lost: 152 of 167 short rows |
| Which pass | a check-in's launch; a refusal naming seldon in `pass`; a trial's or scheduled gate | a pass holding a foreground session; seldon's gate phase |
| How it ends | the dispatcher, at the next pass that is free to launch | a person or a Desktop thread, in any of the 16 |
| What the fixes so far changed | the watch's words (FAC-344), the stop (FAC-316), seldon's slots (FAC-345) | the number of lost passes: 8 raises since |

## Hypotheses, one at a time

1. The long waits are lost passes, not stuck work. Confirmed: `counts.md` section 3.
2. The unnamed holder is a stop (ADDENDUM 01 (a)). Confirmed for 3 of 14; fixed.
3. An exclusive session in the foreground holds the queue (ADDENDUM 01 (c)). Refuted: 0 of 22.
4. The lease refusal is the holder (ADDENDUM 02). Confirmed for 9 of 22, and not alone: 8 of those 9 also lost a
   check-in-only pass.
5. A check-in's launch costs the queue a pass. Confirmed by the code and by 19 of 32 check-ins.
6. seldon's scheduled run holds factory (ADDENDUM 03). Not yet seen. Refuted for the gate by the code and by three
   runs; predicted for the re-record by the code.
7. The check-ins the watch's own raises file are what take the passes. Mostly refuted: 6 of 32.

## Not filed, and why

- **The percentile and the repeat count.** DN-015 section 6 says the design is wrong if more than half of the aged
  facts are closed by their check-in as "nothing to do", and section 7 gives the correction to a recount 14 days
  after landing, which is 2026-12-16. That recount's task, FAC-173, was withdrawn. I did not count how the
  check-ins closed the queue's raises, so I cannot say the falsifier is met, and a diagnosis does not set a
  threshold (F-052). With SEL-217, SEL-218 and FAC-373 the lost passes mostly go, and the rule stops mattering
  for this kind. It will still matter for any kind with tens of waits a day. The next check-in can re-file the
  recount; it is three lines of DN-015.
- **The timers in step** (the filing's Floyd and Jacobson remedy). SEL-218 rules first on whether the hold is
  needed. A random part in the interval treats the refusals that remain.
- **Events 1 to 8.** Factory no longer runs two slots.

## Fixes already filed by others

- factory: cc_tasks/2026-12-06_FAC-316_a_stopped_dispatcher_is_not_a_queue_wait_and_its_lift_ends_the_wait.md
- factory: cc_tasks/2026-12-09_FAC-344_a_pass_refused_whole_for_another_dispatcher_s_hold_names_that_holder_i.md
- factory: cc_tasks/2026-12-09_FAC-345_a_repository_s_queue_is_read_by_that_repository_s_own_rules_its_slots.md
- factory: cc_tasks/2026-12-04_FAC-256_a_task_waiting_on_another_repositorys_open_task_is_not_read_as_a_queue_not_moving.md

## Filed

- seldon: cc_tasks/2026-12-10_SEL-217_a_serial_pass_that_launches_a_check_in_in_the_coordination_lane_launch.md
- seldon: cc_tasks/2026-12-10_SEL-218_filing_d59d94e1_is_answered_a_consumer_s_pass_is_held_on_its_producer.md
- factory: cc_tasks/2026-12-10_FAC-373_a_queue_that_waits_while_its_repository_s_pass_runs_a_scheduled_gate_o.md

## About the three filed, and the four already filed

- **SEL-217** (seldon task `854ccc53`, est. 0.6M, `Exclusive: no`). After a lane launch the serial pass goes on to
  launch the first eligible build. Predicted: check-in-only passes with a build eligible fall from 19 to 0, and 5
  of the 16 long rows become one-poll waits. Its test is written first on a real project.
- **SEL-218** (seldon task `1d60c796`, est. 0.8M, `Exclusive: yes` because it writes an AD-037 addendum). It
  answers filing `d59d94e1`. It builds the re-record's phase whatever it finds. For the rest of the pass phase it
  rules on a replay: which of factory's 16 refused passes of 2026-12-09 fell in a stretch that writes nothing a
  pinned consumer reads. If none did, the ruling is "keep".
- **FAC-373** (factory task `eff75ea0`, est. 0.5M, `Exclusive: no`, after this task). The watch reads the pass
  lease of a pass in flight and names a gate it is running, in FAC-345 Part B's form. Predicted: the three raises
  of events 13, 19 and 20 are not raised.
- Each draft was linted in memory with factory's `touches_lint.findings` and `failure_classes.parse_line` before
  it was filed: 0 findings. The lookup for `factory:queue` answers "no class holds" it, so each line says `first`.
- Registration printed that each estimate is 2.6 to 4.2 times its reference class's median actual (190k). They
  stand as filed: SEL-211's basis for the serial pass is the nearest record, and a registered header is not edited.
- None of the three has been built, so no hypothesis has been tested. Each task's replay is its first test.
- FAC-316, FAC-344 and FAC-345 are merged. FAC-344's gap for ADDENDUM 03 is named above. FAC-256 is listed for
  events 1 to 6, on its title and its merge time (2026-12-04T08:45Z); I did not read its RESULT.

## Checks

Run from this worktree on the commit that holds the evidence and this file, 2026-12-10T04:09Z:

- `sh -c "ls cc_tasks/*DIAG-007_*_RESULT.md"`: exit 0, this file.
- `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
  exit 0. The branch changes only `docs/evidence/diag007/` (23 files) and this file.
- `coordinator_tick.py verify-diag … --home seldon --root /Users/brock/GitHub/factory`: exit 0, "3 new task(s): OK"
  (SEL-217 600k, SEL-218 800k, FAC-373 500k; the four under "Fixes already filed by others" each "filed by another
  session: not counted"), and "1 cc_tasks/ file(s) changed: OK" (this file).

No test suite was run: the branch holds no code.

## Spend

340,271 tokens at Part A's `part_complete` record (wall 1,605 s) against an estimate of 450k: 76 percent.
