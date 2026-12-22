# RESULT: DIAG-013. Factory's queue held one task that no pass can launch: another task had already done its work, and seldon holds it until a hand resolves its Issue. Factory's watch counted it as ready work, and a repeat count made of idle time on dated waits turned that raise into this diagnosis

**What keeps producing this kind.** Two readings in factory, each older than the rule it reads. Neither is a stall of
the dispatcher.

1. *This raise (04:04:40Z, 2026-12-22) was a real wait, read as the wrong kind.* FAC-529 was filed at 03:37:55Z to
   fix a red test. FAC-528, already running, hit the same red and made the same one-line change itself; it merged at
   03:52:15Z. At 03:58:11Z seldon found FAC-529's premise false, filed Issue f0c0d6ed and has held the task since.
   seldon's rule is that a hand resolves the Issue; no pass runs the check again. Factory's queue reader knows one
   refusal that no pass clears (`above_band`), and its rule table calls `premise_false` a wait that clears by itself.
   So FAC-529 was counted as build work that could launch, and the queue was raised at 745 s.
2. *The raise became a diagnosis because of a miscount.* The task says this is the 11th event of its kind since
   2026-12-18T06:14:43Z. The watch raised none of the ten before it. All ten are rows of the count in which factory's
   only waiting tasks were waiting for a date (FAC-415, then FAC-489 and FAC-497), and each "ended" when a Desktop
   thread filed new work. The live watch stopped treating that as an idle slot on 2026-12-14 (FAC-446). The count
   still writes the row, and the watch counts its repeats from the count.

Behind both is the pattern seldon DIAG-012 named: factory re-derives "could this task launch" from pieces of
seldon's record, and each fix teaches that code one more reason. FAC-530 is the tenth fix of that class in 18 days.

**What I am sure of.**

- The cause of this raise. Factory's own code on its record cut at 04:04:40Z gives FAC-529 waiting for 745 s. With
  FAC-529 held as seldon holds it, the same code reads no waiting work and raises nothing.
- Why a diagnosis was filed. The same replay counts 10 earlier events; without the ten dated idle rows it counts 0,
  and a 1st event files no diagnosis. The check-in alone would have read it.
- FAC-529 will not clear by itself. Its work is on factory's main (commit ebbeb0d9, whose message names FAC-529).
- No `premise_false` hold on record ended without an act. Five tasks were refused so with an Issue since
  2026-10-14: a Desktop thread withdrew or superseded two, a session resolved the Issue of one, one was a dated wait
  that seldon no longer refuses this way, and FAC-529 is open.

**What I am not sure of.**

- Factory's register counts 7 `premise_false` refusals in 7 tasks. I found 5 with an Issue and did not find the
  other two.
- Whether all 25 dated idle rows since 2026-12-18 had no build ready at every pass. The count's own queue rows show
  none longer than 0.168 h in that time, which fits. FAC-531's replay checks each row.
- What the check-in did with FAC-529. The tick filed OODA-519 at 04:25:47Z, after its group wait; I did not wait to
  read it.
- The SFV code below is my reading of the taxonomy, not a measured one.

**The one observation that would settle the rest.** After FAC-530 and FAC-531 merge, the next task in any repository
that is refused `premise_false` with an Issue while nothing else is ready: I expect one check-in naming the Issue at
the first tick, no `queue_not_moving` raise and no diagnosis. A raise or a diagnosis means a reader is still missing.

**SFV class:** queue_not_moving:queue_not_moving | sfv: none (a rule table in deterministic code older than the dispatcher's rule it describes; no state of the pipeline was lost, invented or superseded)

**Failure class:** queue_not_moving:queue_not_moving | seen before: 9 (factory:FAC-256, factory:FAC-344, factory:FAC-429, seldon:SEL-247, factory:FAC-452, factory:FAC-465, factory:FAC-469, factory:FAC-470, seldon:SEL-261) | cause: seldon holds a task whose launch premise was false by criterion c13 until a hand resolves the Issue it filed (AD-037-R6 a), and no pass clears that hold; factory's queue reader knows one refusal no pass clears (`queue.cannot_launch_refusals: [above_band]`) and its rule table calls `premise_false` a wait that clears by itself, so FAC-529, held by Issue f0c0d6ed, was read as build work that could launch (record: factory .git/seldon/events.jsonl events 144a7ec9 and 7aede406 of 2026-12-22T03:58:11Z; factory scripts/silent_intervals.yaml line 166; factory scripts/coordinator_tick.yaml lines 299 to 302; seldon docs/evidence/diag013/replay.txt reading 1; seldon docs/evidence/diag013/evidence.md sections 2 to 4) | change: removes the cause | sfv: none (a rule table in deterministic code older than the dispatcher's rule it describes; no state of the pipeline was lost, invented or superseded)

Recall used: seldon:2026-12-16_DIAG-012_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT, seldon:LESSON-002, seldon:LESSON-003, seldon:LESSON-004

- DIAG-012 gave the method (replay the watch's own code on the record cut at the raise) and the pattern this raise
  repeats. LESSON-002 set the form of the filed premises' checks, LESSON-003 this file's name, LESSON-004 the use of
  scripts in place of compound commands. The other hits were not opened.
- What changed the approach most was not a hit: the tick's own log line of 04:04:40Z, which holds both readings of
  FAC-529 side by side, and factory DIAG-028's RESULT, named by registration's recall when FAC-531 was filed.

**Date:** 2026-12-22 (UTC). No addenda (globbed). **Evidence:** `docs/evidence/diag013/`, `evidence.md` first.

## The conditions

### 1. A task held by a `premise_false` Issue is counted as work that could launch

- seldon: `seldon/commands/dispatch_stations.py` lines 230 to 257 (`premise_holds`) and `seldon/core/dispatch.py`
  lines 3803 to 3807 (c13). The Issue's text: "the task waits while it is open (AD-037-R6 a, QC-002)".
- factory: `scripts/silent_intervals.yaml` line 166 lists `above_band` only. `scripts/coordinator_tick.yaml` lines 299
  to 302 took `premise_false` out of the judgment criteria on two alarms; `evidence.md` section 3 shows neither
  cleared the way that note says.
- factory `state/tick_log.jsonl`, the line of 04:04:40Z: FAC-529 is `stuck|premise_false` with "judgment: false", and
  the queue is `aged|queue_not_moving` with "judgment: true", at one tick, for one wait.
- `replay.txt` reading 1: 745 s as it is; no episode with the hold read.
- Where it could have been caught: FAC-188 step 4, which read two alarms as "cleared by itself" without reading how
  each ended; and seldon SEL-065, which split the dated wait from the false premise and so changed what
  `premise_false` means for every reader of it.
- **Fix, in factory:** FAC-530.

### 2. Idle time on dated waits is counted as events a person had to raise

- `family_events.txt`: the ten earlier events, all `idle_slot:premise_waiting`, none a raise.
- `idle_rows.txt`: 25 such rows since 2026-12-18T06:14:43Z; 12 ended "by a Desktop thread", 53.3 h.
- factory `scripts/silent_intervals.py` lines 2091 to 2115 writes the row; `scripts/age_watch.py` lines 345 to 354
  makes it a repeat; `age_watch.dated_waits_at_rest` (lines 1490 to 1529, FAC-446) drops the same wait live.
- `replay.txt` reading 2: 10 earlier events as it is; 0 without those rows.
- It will go on: FAC-497 waits until 2026-12-27 and FAC-489 until 2026-12-30. Until then each filing by a thread
  adds a repeat, and the rows stay in the 14-day window after that.
- Where it could have been caught: FAC-446, which changed the live watch and not the count it takes its history from.
- **Fix, in factory:** FAC-531.

### 3. Two sessions met the same red test; one filed the fix and the other made it

- `evidence.md` section 1. OODA-518 could not write tests and filed FAC-529. FAC-528 could, and did, as a write its
  header did not declare. The dispatcher printed the undeclared write and merged. Nothing closed FAC-529.
- seldon's premise did what it is for: FAC-529 did not launch to do work already done.
- Seen once in this form. **Fix:** none filed. A check-in closes FAC-529 and resolves Issue f0c0d6ed.

### 4. Another repository's change turned factory's main red

- squiddy commit bfab39ea (SQ-248) made `weights` required; factory's test imports squiddy's live code (FAC-529's
  task file). It blocked FAC-527's merge and failed two Stop gates within an hour.
- It started the chain and is not this kind's cause. Not diagnosed here. **Fix:** none filed.

## Is / is not

| | is | is not |
|---|---|---|
| What stood in the queue at the raise | one task held by an open `premise_false` Issue, and two dated waits | build work the dispatcher passed over |
| Who was wrong | factory's queue reader and rule table; the count's idle rows | the dispatcher: it refused FAC-529 correctly and said why |
| The ten earlier events | idle time while every waiting task waited for a date, ended by a thread's new filing | waits the watch raised, or work a person had to free |
| Queue waits that cleared by themselves | 231 of 234 in 14 days, median 0.101 h, ended by the next launching pass | held by an Issue |
| A `premise_false` hold | ends when a hand resolves the Issue or removes the task (4 of 4 ended ones, read by today's rule) | ends at a later pass |
| A `premise_waiting` wait | ends by itself at its date; reviewed each pass | holds an Issue |

## Hypotheses, one at a time

1. Work that could launch stood waiting. Refuted: FAC-529 is held by c13 and its work is on main.
2. The watch read FAC-529 as ready because it knows no hold for `premise_false`. Confirmed by the raise's words and
   by reading 1 of the replay.
3. A `premise_false` hold can clear by itself, as factory's rule table says. Refuted on the record: 0 of 4.
4. The diagnosis was filed because of real repeats. Refuted: 10 of 10 earlier events are dated idle rows.
5. Without those rows no diagnosis is filed. Confirmed by reading 2 of the replay.
6. seldon should release or re-check a `premise_false` task by itself. Not tested and not proposed: the hold is its
   stated rule, and here it kept a task from redoing merged work.

## Fixes already filed by others

- none

## Filed

- factory: cc_tasks/2026-12-22_FAC-530_a_task_held_by_its_open_premise_false_issue_is_not_queue_work_that_cou.md
- factory: cc_tasks/2026-12-22_FAC-531_a_queue_at_rest_on_dated_waits_is_not_an_idle_slot_in_the_count_so_new.md

## About the tasks filed

- FAC-530 is task `be05eade`, commit `d80bd78d`; FAC-531 is task `38dc07dd`, commit `6f28c4c0`. Each is est. 0.4M,
  `Exclusive: no`, with a hypothesis, what refutes it and the number to watch after it lands. Each lint gave 0
  findings before filing. The drafts are in `docs/evidence/diag013/drafts/`.
- Both declare `scripts/age_watch.py` and `scripts/silent_intervals.py` in their Touches. Factory has one build
  slot, so they run one after the other.
- Each waits for this branch to reach seldon's main, because it reads this evidence. That wait names no date, so
  factory's queue may be raised for them until this task merges. This kind is held while they are open, so no second
  diagnosis follows from it.
- Factory's pass of 04:25Z refused both `premise_waiting` on that premise, as intended. It also recorded
  `dispatch_fix_first_ordinary` for each: the register counts 0 failure instances in either class, below
  `min_seen` 2, so neither launches ahead of other work. They take their place in the ordinary order.
- Nothing was filed in seldon. seldon's hold is its stated rule and its pass record already names it (`c13`).

## For the next check-in

1. FAC-529: its work is on main (ebbeb0d9). Close it as done by FAC-528 and resolve Issue f0c0d6ed.
2. Until FAC-531 merges, read "the Nth of its kind" for factory's queue as inflated by about one for each filing a
   thread makes while FAC-489 and FAC-497 wait.
3. FAC-527 was blocked `regate_red` on the same test at 02:55:45Z. OODA-518's regate passed on main at 03:57:34Z,
   after FAC-528's change. FAC-527's redrive is the check-in's to judge.

## Checks

- `sh -c "ls cc_tasks/*DIAG-013_*_RESULT.md"`, the changed-paths check and `coordinator_tick.py verify-diag`: each
  exit 0 at 04:26:07Z on the commit that first held this file (2a18a25c). They were run again on the commit that
  last changed this file; that output is `docs/evidence/diag013/checks.txt`, committed alone after the run.
- No test suite was run: the branch holds no code seldon runs, only this file and `docs/evidence/diag013/`.
- FAC-146's page was read in sections 2 to 7, after the evidence was gathered and before this file was committed,
  not first as the task asks. Its section 5 rule (three fixes, then question the design) is why the pattern behind
  nine fixes is stated above. The held copy of `systematic-debugging` in factory-kg was not opened
  (`Network: none`); the installed skill's phases 1 to 3 were followed.
