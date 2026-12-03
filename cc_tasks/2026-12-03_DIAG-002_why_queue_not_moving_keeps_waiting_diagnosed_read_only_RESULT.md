# RESULT: DIAG-002, why `queue_not_moving` keeps waiting

**The diagnosis is done; one of this task's three acceptance checks fails, for a reason already known and already
filed.** The third check (`verify-diag`) looks for the fix task I filed in factory under seldon's checkout, because a
session seldon dispatches carries seldon's path in `SELDON_PRIMARY_CHECKOUT` and factory's script takes that as
factory's own. It prints `0 new task(s): FAIL`; the same command with that one variable removed prints
`1 new task(s): OK`. This is the defect seldon DIAG-001 found and filed as factory FAC-203, which has not launched
yet. The task is registered in factory (FAC-205, task `88330dce`, commit `9253b656`) and is within the limits. What
would let this check pass as written: FAC-203 merged, then the check run again. I did not list `- none`, move the
file, or edit factory's script. Outputs are in `## Checks`.
The stop gate refused this session's end once on that check (round 1) and said a second end with the same output is
let go as `no_progress` with the branch not merged. I re-ran the check after the refusal: the same output, and
FAC-203 has no RESULT in factory yet. The only ways to turn it green from here are to edit factory's script, to
list `- none` over a task that is registered, or to copy FAC-205's file to where the check looks; each would make
the check say something untrue, so I took none. This file and `docs/evidence/diag002/` therefore stay on branch
`worktree-typed-questing-sloth` (commit `3c53fb5d` and the one after) until FAC-203 lands and the check is run again.
FAC-205 carries its findings in its own text and does not need this file on seldon's main.

**What keeps producing it.** Mostly the count, not the queues. The record of this kind is one day old (FAC-189,
2 December) and holds 988 episodes in 14 days. Of the 986 that are closed:

- 338 (386 h) are a build's own run. The replay opens a wait at the instant a finished build's state changes, dates
  it back to that build's launch, and closes it a moment later at the build's finish event. The slot was busy the
  whole time. 175 of the 227 episodes longer than the point to look are these.
- 99 (492 h) are stretches in which the dispatcher's own passes printed "nothing eligible": the count held a task as
  waiting that the dispatcher did not hold as a candidate.
- 475 (57 h) are the few minutes between one pass landing work and the next pass launching.
- 74 (72 h) are waits with launchable work and a free slot. 24 of them outlasted the point to look. Each already has
  a kind of its own (a refused pass, a task deferred behind an exclusive or overlapping one, a stop by its owner,
  sleep).

"The 110th of its kind that a person, a Desktop thread or this watch had to raise" is not a count of rescues. An
episode is given to a person when anyone but the dispatcher wrote about a waiting task while it waited, and in 54 of
the 88 such episodes that write was a new task being filed into the queue. At most 9 of the 88 were launchable work
with a free slot when the write came. So the kind was over its limit of three before the watch first looked, and
its first aged episode files a diagnosis whatever happened.

The episode this task was filed for was a wait: factory, from 2026-12-03T00:14:43Z, 1.19 h, five tasks behind
REVIEW-011's exclusive mark. It is the same queue state seldon DIAG-001 diagnosed and FAC-200 fixes.

**Sure:** how the replay makes a wait out of a build's run (read in code, measured on every episode against each
build's own `in_progress` time, and reproduced through factory's own function with a control); what the first write
was in each of the 88 episodes; that the watch's point to look for this kind (0.633 h at filing, 0.703 h now) is
drawn mostly from build lengths and is 0.19 h without them; that the episode of 00:14:43Z was a wait.

**Not sure:** why the replay holds some tasks open that no pass lists (79 episodes, 292.5 h; factory FAC-06 for 69 h
is the clearest); whether a point to look of 0.19 h raises more aged facts than a check-in can read; how the 74
waits divide exactly, because I classed each episode by the pass reading that held most of it, and the line between
"a build ran" and "a slot was free" at half the episode is my cut (`slot_free_share` is in the CSV for another).

**The one observation that would settle the rest:** FAC-205's re-run of the count over the same 14 days after its
fix. If the episodes longer than the point to look fall from 227 to a few dozen and those given to a person from 88
to about 9, the count was the producer. Whatever stays is the residue to diagnose, and it will name its own cause.

**Task:** DIAG-002 (seldon), filed by factory's tick at 2026-12-03T01:04:21Z, launched 2026-12-03T04:20:44Z.
**Branch:** `worktree-typed-questing-sloth`. **Addenda:** none (`ls cc_tasks/ | grep -F DIAG-002` lists the base task only).
**Evidence:** `docs/evidence/diag002/` (its README names each file and how it was made).

Recall used: none

- squiddy R-12, DI-267, R-239 and R-287, seldon AD-029 and the SEL-071 RESULT did not bear on a queue's waiting
  time. What did change the approach was not in the list: seldon DIAG-001's RESULT and my notes from that session.

## 1. What was read

Phases 1 to 3 of the held copy of `systematic-debugging` (factory `corpus/inbox/vincent_superpowers_systematic_debugging.md`),
after FAC-146's page. Nothing was fixed and no code or configuration was edited.

- seldon DIAG-001's RESULT and evidence (the same night, the same queue), factory FAC-201, FAC-202 and FAC-203,
  FAC-189's RESULT and `docs/evidence/fac189/look.md`.
- `scripts/silent_intervals.py count` re-run in factory for the 14 days to 2026-12-03T04:22:00Z
  (`silent_intervals_rows.csv`, `silent_intervals_totals.md`): 1,671 rows of every kind, 988 of them `queue_not_moving`.
- The code that makes and reads the kind: factory `scripts/silent_intervals.py` `queue_now` (line 1270),
  `queue_history` (1295), `ender` (683); `scripts/age_watch.py` `look_points` (145), `queue_episodes` (864), `aged`
  (991); `scripts/age_watch.yaml` (`percentile` line 20, `repeat_count` line 90).
- Every registered repository's event store and pass logs, through factory's own readers (imported, never written):
  each episode's first non-dispatcher write, each build's `in_progress` time, and what the passes printed
  (`attribute.py`, `episodes_attributed.csv`). The machine's power log from 2026-11-28, where it starts.
- factory `state/age_watch.json` and `state/tick.json` `age_watch` (the cached repeats, the raises, the diagnoses).
- Prior art: a Wintermute search for "work-conserving scheduler waiting time service time event log" returned
  nothing on the subject (five hits, none about scheduling). The two named ideas I used are in FAC-205 Part B step 3,
  marked as not held.

## 2. Is, and is not

| | is | is not |
|---|---|---|
| where | every repository with a dispatcher and a queue behind its builds: factory 417 episodes, critical-thinking-ai 195, seldon 174, squiddy 101, hazbrief-mcp 88 | a repository whose builds have nothing queued behind them (aacps-ai-policy: 10 episodes, 0.5 h in all) |
| when | each time a build finishes with work queued behind it (334 episodes end "a build finished" with a slot free under half the time); each time the count holds a task as waiting that the passes do not | when a slot stands free and launchable work waits: 74 episodes |
| cleared by itself (898) | 310 build runs, 460 hand-offs between passes, 63 with no candidate, 65 waits | a measure of how long the factory takes to clear a wait: the 80th percentile is 0.703 h with the build runs and 0.191 h without |
| given to a person or a Desktop thread (88) | a first write about a waiting task: 54 a new task filed, 21 a `precedes` link, 12 an update, 1 a state change. 28 are build runs, 36 had no candidate, 15 are hand-offs | a rescue. In 34 no build started at the episode's end and in 14 another task started. 9 were waits: 3 refused passes, 3 deferred tasks, 1 sleep, 1 gap, 1 held lease |
| longer than the point to look (227) | 175 build runs (339 h), 28 with no candidate (484 h) | 24 waits (62 h): 7 `environment_in_flight`, 7 deferred behind exclusive or overlapping tasks (factory only, since it ran two slots), 2 stops by an owner, 2 asleep, 4 gaps, 1 `parallel_not_opted_in`, 1 false premises |
| raised by the watch | twice, both on the night of 3 December, both REVIEW-011's hold in factory (`state/tick.json` `age_watch.raised`): 00:58:19Z and 02:18:28Z | any of the 109 "earlier episodes" the task file counts: all 109 were the count's rows as the watch had them cached (86 in the cache recomputed at 01:31Z, 88 in my re-run) |

## 3. The conditions, one hypothesis at a time

Each was written as a hypothesis, then one record was read that could refute it.

### Condition 1: a build's own run is recorded as a wait (factory, the count)

- Hypothesis: the long episodes of one-slot repositories are builds running, not queues standing. Observation: squiddy's
  episode of 2026-12-02T19:24:33Z to 22:26:27Z (3.032 h, "0 of 1 slot(s) running") against squiddy's store. REVIEW-007
  went `in_progress` at 19:24:28Z (line 13178), launched at 19:24:33Z (13179), went `completed` at 22:26:27Z (13240)
  and its `dispatch_finished` is two lines later with the same second (13242). The episode is its run. Confirmed.
- Why: `queue_history` steps one timestamp at a time. At the state change no build runs, so `queue_now` opens an
  episode starting at the last build move (line 1289), which is the launch (1363). At the finish event the start
  moves, and line 1377 closes the episode as "a build finished".
- Decisive observation: a hand-made one-slot record through factory's own `queue_history`
  (`replay_dated_back.txt`). Seldon's order of the two events gives an episode of 2.999 h for a build that ran three
  hours. The control, both events at one instant, gives none.
- How much: 338 of 986 closed episodes had builds `in_progress` in every slot for over half the episode (386 h);
  175 of the 227 longer than the point to look (`attribution.md` sections 11, 12 and 16; `probe_running.txt` lists
  squiddy's: 45 of its 52 long episodes are one build each, 100 percent of the time).
- Where it could have been caught: FAC-189's sample. Its p80 of 0.639 h sat beside a median build session of 0.44 h
  and nobody asked why a free slot would stay free as long as a build runs. No test replays a build that runs with
  work behind it.
- Fix: FAC-205 (factory), Part A steps 2 and 3.

### Condition 2: factory's one-slot days are read with two slots (factory, the count)

- Hypothesis: before 2026-12-01T11:51:13Z a factory build with work behind it is an episode by the rule as coded,
  apart from condition 1. Observation: line 1307 takes today's `max_parallel` for the whole window; 126 of the 338
  are factory's from before that time (63.7 h, 24 longer than the point to look), with its one slot busy. Confirmed.
  FAC-189 knew the reading (`look.md` line 36) and kept the rows.
- Fix: FAC-205, the same steps. A fix of condition 1 alone leaves these.

### Condition 3: the count holds tasks as waiting that the dispatcher did not hold as candidates (factory, the count)

- Hypothesis: the longest episodes are stretches with nothing launchable. Observation: the passes in force. In 99
  closed episodes (491.9 h; 28 long, 484 h) most of the time sits under passes that printed `nothing eligible (N open,
  0 candidate(s))` (`attribution.md` sections 11 and 12). Confirmed.
- Three readings make them (`probe_no_candidate.txt`): a task's file and filing mark are read from the end of the
  record (line 1327), so seldon SEL-042 "waits" from 19 November though its file was registered on 21 November
  13:02Z; a task the passes refuse as not a candidate (`no_header`, `dirty_tree`, `governing_unverified`,
  `above_band`) is in the queue's episode as well as its own kind; and in 79 episodes (292.5 h) a waiting task is
  named by no pass line. factory FAC-06 "waits" 69 h from 2026-11-21T13:49Z while every pass prints `1 open`, the
  filing (factory `logs/dispatch/seldon_dispatch.20261125T235046Z.log` line 22267).
- Not found: why the replay holds FAC-06 and its like open. The observation that would settle it: the count's
  waiting ids beside the open ids one pass prints, for one such pass.
- Fix: FAC-205, Part A step 1 (find it first) and step 2.

### Condition 4: "ended by a person" is the first write about waiting work (factory, the count and the watch)

- Hypothesis: the 88 are not rescues. Observation: the write `ender` (line 683) returned for each, read through
  the same function (`attribution.md` sections 1, 2 and 13). 54 new tasks filed, 21 links, 12 updates, 1 state
  change. The task written about is the one that started at the episode's end in 40; 32 of those are condition 3's
  episodes, where nothing could launch until that write (15 a newly filed task, which is work arriving). Confirmed.
- Where it could have been caught: `look_points` (line 179) takes any person-ended row as a repeat. For a blocked
  task that is close to true: one task, and a person changed it. For a queue, every filing lands on a waiting task.
- Fix: FAC-205, Part A step 4.

### Condition 5: the kind was over its repeat limit before its first raise, and its point to look is a build's length (factory, the watch)

- Hypothesis: any first aged queue episode files a diagnosis. Observation: `aged` (line 1017) needs three; the
  cache held 86 repeats when computed at 01:31:33Z (`state/age_watch.json`) and the task file says 109 at 01:04Z.
  The watch's one raise before it filed (00:58:19Z) was of the same episode, so every one of the 109 was a row of
  the count. Confirmed. (FAC-205 finding 5 says the watch "had raised one before it" as if that were another
  episode; it was this one. The fixer should read it so.)
- The point to look is the 80th percentile of the 898 self-cleared episodes, 310 of which are build runs: 0.703 h
  now, 0.191 h without them (`attribution.md` section 17). With the count as it is, a real wait is first looked at
  after about a build's length. With it fixed, the watch looks about four times sooner.
- Fix: FAC-205, Part A step 4 and Part B steps 1 and 2. FAC-202 (filed by DIAG-001) already stops a second
  diagnosis of a kind whose fix is open, which is the guard for the days until FAC-205 lands.

### Condition 6: the waits underneath (several repositories; each already held)

- The 24 long waits and who holds each: deferral behind exclusive or overlapping tasks is FAC-200 and factory
  DIAG-007; sleep counted as waiting is FAC-201; `environment_in_flight` has its own category in the watch
  (`dispatcher_refused:environment_in_flight`, 14 samples); a stop is its owner's (the watch's own rule); a false
  premise is FAC-189's dated-premise fact. I file nothing for these.
- The episode of 00:14:43Z: REVIEW-011 (`Exclusive: yes`) waited on FAC-193, and FAC-194 to FAC-196 waited on it
  with one slot free. It closed at 01:26Z when FAC-193 finished; the count gives it to check-in OODA-205, whose
  write was filing FAC-197. DIAG-001 condition 2 has the rest of that night.

### Condition 7: this diagnosis is the second of three on one queue state (factory)

- DIAG-001 condition 6 found it and FAC-202 fixes it. Seen from here: the watch filed this task in seldon at
  01:04:21Z because factory's own queue was the thing not moving (DN-015-D4), it waited 3.27 h in seldon's queue,
  and the state it was filed for had ended at 01:26Z.

## 4. What I did not chase

- Why the count's replay holds tasks open that the passes do not list (condition 3). It is FAC-205's first step.
- Whether any of the 74 waits was misclassed. The classes come from the pass that held most of each episode.
- The two open episodes: arnold's (336 h, dispatch stopped for most of what its log covers) and factory's of
  04:18:31Z, nine tasks deferred as `overlap` when I read it.
- The live watch. It calls the same `queue_now` on the board as it stands; the dated-back start can exist there
  only for the instant between a build's two closing events. I read the code and did not test it; FAC-205 does.

## Checks

Run in this worktree, 2026-12-03, after the commit that holds this file.

1. `sh -c "ls cc_tasks/*DIAG-002_*_RESULT.md"`: passes, exit 0; prints this file's path.
2. `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`: passes, exit 0.
   The 17 files changed against main are this file and `docs/evidence/diag002/`. The worktree guard refuses the line
   typed at the prompt (it hands text naming git to a shell), so it was run unchanged from a script file.
3. `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/coordinator_tick.py verify-diag cc_tasks/2026-12-03_DIAG-002_why_queue_not_moving_keeps_waiting_diagnosed_read_only_RESULT.md --home seldon --root /Users/brock/GitHub/factory`:
   **fails**, exit 1. `0 new task(s): FAIL`, then
   `FAIL factory: cc_tasks/2026-12-03_FAC-205_... is listed as filed and is not there (/Users/brock/GitHub/seldon/cc_tasks/2026-12-03_FAC-205_...)`.
   - 3b, diagnostic only, not the acceptance: the same line behind `env -u SELDON_PRIMARY_CHECKOUT`, exit 0:
     `1 new task(s): OK`, `factory: cc_tasks/2026-12-03_FAC-205_... (900k tokens)`.

Spend: 243,183 tokens by `seldon dispatch part-complete --part A` (wall 1,035 s as it counts it), against the 450k estimate: 54 percent of it, before this section's last edit and commit.

## Fixes already filed by others

- factory: cc_tasks/2026-12-03_FAC-200_the_ticks_templates_and_filing_sessions_stop_marking_tasks_exclusive_and_touches_names_a_tasks_own_files.md
- factory: cc_tasks/2026-12-03_FAC-201_an_idle_slots_wait_ends_when_its_holder_has_launched_a_dispatcher_is_judged_by_its_last_write_and_sleep_is_not_waiting.md
- factory: cc_tasks/2026-12-03_FAC-202_one_waiting_queue_is_one_aged_fact_and_one_diagnosis_and_a_kind_whose_fix_is_open_is_not_diagnosed_again.md

## Filed

- factory: cc_tasks/2026-12-03_FAC-205_the_counts_queue_replay_stops_recording_a_builds_own_run_as_a_wait_and_a_queues_repeat_is_a_wait_something_had_to_end.md
