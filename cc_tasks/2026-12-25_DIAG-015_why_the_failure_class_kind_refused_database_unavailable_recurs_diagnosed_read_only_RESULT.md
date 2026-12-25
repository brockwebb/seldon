# RESULT: DIAG-015. Neo4j was stopped from outside twice: by the operator's restart of the machine on 2026-12-09 and by a session's mistyped `pkill` on 2026-12-25. The dispatchers refused as designed both times, and every refusal cleared at the next pass

**What keeps producing this kind.** One Neo4j process serves every repository's graph. When something stops it, each
dispatcher that fires while it is down, with dispatch on, refuses `database_unavailable`. Two different things stopped
it in 30 days:

1. *2026-12-09, two refusals.* The operator restarted the machine, as he said he would at 08:12 EST, with dispatch
   on. Neo4j was asked to stop at 14:06:53Z and the machine booted at 14:08:59Z. Two dispatchers fired in between.
   No session's `pkill` or `kill` did this.
2. *2026-12-25, five refusals.* SEL-298's session ran a mistyped `pkill` at 10:12:39Z. Neo4j was asked to stop one
   second later. SEL-302 removes this cause and is merged.

No refusal is a fault of the dispatcher. Each names no task, each was reported when it happened, and each ended by
itself at the first pass after Neo4j was back. I filed no fix.

**What I am sure of.**

- The seven refusals are these two episodes and nothing else. No store on disk holds another one.
- Neo4j's own log shows an orderly stop "by request" each time, not a crash and not a lack of memory.
- On 2026-12-09 no session signalled anything: 178 tool calls in the 67 minutes before the stop, none a `pkill`,
  `killall` or `kill`, and none naming Neo4j.
- Dispatchers refuse only with dispatch on. On 2026-12-11 Neo4j was down for eight hours around a second restart.
  Every dispatcher was held by a stop file or disabled, 506 fires in all, and none refused.
- Memory was not the cause on 2026-12-25. Swap was higher 37 minutes earlier, when nothing stopped.

**What I am not sure of.**

- Whether macOS stopped Neo4j as part of the restart on 2026-12-09, or he quit Neo4j Desktop by hand first. The log
  says only "by request". Either is his restart.
- The boot time of 14:08:59Z. Two check-ins read it that day with `sysctl kern.boottime`. I could not read it again:
  the machine has booted since, the system log refused me, and the login record begins today.
- Calls made inside a script file or by a Desktop thread are not in the transcripts I read. The two scripts SEL-205
  ran in that hour hold no signal.
- Why the machine was restarted on 2026-12-11, and who set the stop files the day before.
- Whether the other repositories' dispatchers already run a seldon release that holds SEL-302's guard. Seldon's does.
- The SFV code below is my reading of the taxonomy, not a measured one.

**The one observation that would settle the rest.** The next restart of the machine. With the machine's stop file set
first, I expect no `database_unavailable` refusal in any store. With dispatch on, I expect one refusal for each
dispatcher that fires between Neo4j's stop and its start, and its boot time beside it. A refusal at a time when
Neo4j's log shows no stop would be a cause not named here.

**SFV class:** kind:refused:database_unavailable | sfv: none (the database process was stopped from outside the pipeline; no state of the pipeline was lost, invented or superseded)

**Failure class:** kind:refused:database_unavailable | seen before: 7 (aacps-ai-policy:, critical-thinking-ai:, icsp_notebook:, factory:, arnold:, squiddy:, seldon:SEL-302) | cause: Neo4j, the one database process every repository's dispatcher opens, was stopped from outside the dispatchers twice, and each dispatcher that fired with dispatch on while it was down refused as designed: on 2026-12-09 the operator restarted the machine with dispatch on, which stopped Neo4j at 14:06:53Z, two refusals; on 2026-12-25 a dispatched session's mistyped `pkill` stopped it at 10:12:40Z, five refusals, and SEL-302 removes that one; nothing is changed for a restart (record: seldon cc_tasks/2026-12-09_DIAG-008_why_every_merge_gate_since_sel199_runs_the_whole_suite_diagnosed_read_only_ADDENDUM_01_the_operator_read_fseventsd_at_24_gb_and_it_is_the_second_time.md:5; seldon docs/evidence/diag015/neo4j_lifecycle.txt lines 2 and 17; seldon docs/evidence/diag015/evidence.md sections 3 to 5; seldon cc_tasks/2026-12-25_SEL-298_filing_ad943b1d_is_answered_a_session_that_ends_with_a_result_and_an_u_RESULT.md:55) | change: removes the cause | sfv: none (the database process was stopped from outside the pipeline; no state of the pipeline was lost, invented or superseded)

Recall used: seldon:2026-12-22_DIAG-013_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT

- DIAG-013's RESULT gave this file its form and the rule that the two list sections hold list lines only. The other
  hits were not opened: no task was filed, so squiddy's R-12, R-267 and R-353 had nothing to govern.
- What changed the approach most was not a hit: Neo4j's own log, which dates every stop to the millisecond, and the
  addenda of SEL-204 and SEL-205, which already named the restart.

**Date:** 2026-12-25 (UTC). **Addenda:** 01 and 02 read (globbed). **Evidence:** `docs/evidence/diag015/`,
`evidence.md` first.

## The conditions

### 1. One Neo4j serves every repository, and nothing starts it again

- `neo4j_lifecycle.txt`: four stops since 2026-12-01, each "shutdown initiated by request". It was down 6.8 minutes,
  8 hours, 1.8 minutes and 9.1 minutes. Nothing on record starts it again by itself. On 12-25 SEL-298's session
  started it. Who or what started it the other three times the log does not say.
- `refusal_lines.txt`: all seven refusals carry the same error, `Couldn't connect to localhost:7687`.
- Where it could have been caught: nowhere earlier. This is how the machine is set up, and the refusal is the
  dispatcher saying so.
- **Fix:** none filed. Whether Neo4j runs under something that restarts it is the operator's choice for his machine.

### 2. A dispatched session's `pkill` reached every process of the user (2026-12-25, five refusals)

- seldon `cc_tasks/2026-12-25_SEL-298_..._RESULT.md` line 55: the command, at 10:12:39Z.
- `neo4j_lifecycle.txt` line 17: stop asked at 10:12:40.145Z. Started again at 10:21:44Z.
- `refusal_lines.txt`: icsp_notebook 10:12:49Z, factory 10:14:24Z, arnold 10:17:33Z, squiddy 10:17:41Z,
  critical-thinking-ai 10:17:44Z. One line in each store, as ADDENDUM 01 item 1 asks. Not investigated again.
- `swap_2026-12-25.txt` (ADDENDUM 01 item 2): swap used 31.2 GB at 09:35Z with nothing stopped, 21.2 GB at 10:02Z.
- Where it could have been caught: at the tool gate, before the command ran. SEL-302 puts the refusal there.
- **Fix, in seldon:** SEL-302, filed by another session and merged at 16:02:52Z. Seldon's release moved to its
  commit `13a4c86b` (seldon `logs/seldon_dispatch.log` line 9397).

### 3. The machine was restarted with dispatch on (2026-12-09, two refusals)

- seldon DIAG-008 ADDENDUM 01 line 5: at 08:12 EST he reported `fseventsd` at about 24 GB and "He is restarting it."
- seldon SEL-204 ADDENDUM 01 line 7 and SEL-205 ADDENDUM 01 line 7, and squiddy SQ-206 ADDENDUM 01: boot at
  14:08:59Z by `sysctl kern.boottime`, read by factory OODA-352 and OODA-358 that day.
- `neo4j_lifecycle.txt` lines 2 to 6: stop asked at 14:06:53.114Z, stopped 14:07:55Z, started 14:13:30Z.
- `events_2026-12-09.txt`: no event in any store from 14:07:46Z to 14:16:04Z, then two `holder_gone` finishes.
- `fires_2026-12-09.txt`: four dispatchers fired from 14:06:53Z to 14:06:55Z. aacps-ai-policy and
  critical-thinking-ai had dispatch on and refused. arnold was disabled and hazbrief-mcp was held by its stop file.
  factory and seldon did not fire until 14:15:56Z.
- aacps-ai-policy `logs/seldon_dispatch.log` lines 33998 to 34007: refused, "notify: sent", then "database available
  again after 1 refused pass(es)" nine minutes later. That repository had no open task.
- `signal_words_2026-12-09_1300_to_1407.txt` and `calls_2026-12-09_1404_to_1407.txt`: no signal from any session.
- Where it could have been caught: factory OODA-352 read this restart the same day for the two `holder_gone` blocks
  and wrote "an expected interruption and not a failure kind to diagnose" (its RESULT, line 31). The two refusals of
  the same minute, in two other repositories, got no such line. The class held them with no cause for 16 days, so
  the five of 12-25 made "seven with no cause".
- **Fix:** none filed. A restart is his act, the refusals harmed no task, and both cleared by themselves. A way to
  restart with no refusal is under "For Brock" below.

### 4. Seen beside the class: a finish that failed 31 minutes after Neo4j was back

- seldon `logs/seldon_dispatch.log` lines 9239 to 9272. The pass that launched SEL-298 opened its connection at
  10:01:52Z. At 10:53:01Z it wrote to that connection and got `BrokenPipeError`. It blocked the task
  `database_unavailable`, though Neo4j had been up since 10:21:44Z. The next pass redrove it and a second launch
  landed the work.
- This is a `dispatch_finished` event, so this class does not count it. Seen once.
- **Fix:** none filed. ADDENDUM 01 item 4 limits new fixes to the 2026-12-09 pair. It is item 2 under "For the next
  check-in".

## Is / is not

| | is | is not |
|---|---|---|
| What stopped | Neo4j, asked to stop from outside: a restart of the machine, then a signal from a session | a crash, a lack of memory, or a fault in a dispatcher |
| Who refuses | a dispatcher that fires while Neo4j is down, with dispatch on | one held by a stop file or disabled (2026-12-11: 506 fires, no refusal), or one that does not fire in those minutes |
| What a refusal is | a pass that could not open the graph, with no task, one event for each outage | a task that failed |
| How a refusal ends | by itself, at the first pass after Neo4j is back: all seven, in 0.08 to 0.36 h | by a person or a Desktop thread acting on the queue: none |
| How the outage ends | something outside the dispatchers starts Neo4j: SEL-298's session on 12-25; after a boot on 12-09 and 12-11, by whom the log does not say | by any act of a dispatcher |
| Where the harm was | in sessions the same stop ended (`holder_gone`: SEL-204, SEL-205 and SQ-206 on 12-09; SQ-265 on 12-25) and in SEL-298's blocked finish | in the seven refusals |

## Hypotheses, one at a time

1. The five of 2026-12-25 follow the `pkill` of 10:12:39Z. Confirmed: Neo4j's stop is one second later and the first
   refusal ten seconds later.
2. Lack of memory stopped Neo4j on 2026-12-25. Refuted: swap was 10 GB higher at 09:35Z with nothing stopped, and the
   log shows an orderly stop by request.
3. A session's `pkill`, `killall` or `kill` stopped Neo4j on 2026-12-09, as ADDENDUM 01 item 3 says to check first.
   Refuted: no such call in 178, in the five transcripts open in that hour.
4. The operator's restart stopped Neo4j on 2026-12-09. Confirmed by his words at 08:12 EST, the boot time 126 s after
   the stop, the silence in every store for eight minutes, and three sessions that ended in the same two minutes.
5. Only a dispatcher with dispatch on refuses. Confirmed twice: on 2026-12-09 the two that were on refused and the
   two that were off did not, and on 2026-12-11 none of 506 fires refused.
6. A refusal needs a person to end it. Refuted: all seven ended at the next pass after Neo4j was back.

## Fixes already filed by others

- seldon: cc_tasks/2026-12-25_SEL-302_a_dispatched_session_stops_only_what_it_started_so_one_pkill_no_longer_takes_down_the_machine.md

## Filed

- none

## For Brock

Nothing is asked. If you want a restart that leaves no refusal, in a shell, before it:

```
touch /Users/brock/.local/share/seldon/DISPATCH_STOP
```

and after Neo4j is running again:

```
rm /Users/brock/.local/share/seldon/DISPATCH_STOP
```

- That is the machine's one stop file (AD-038-R57). No dispatcher opens the database while it is there.
- It stops new passes only. A session already running is still ended by the restart.
- I did not try it. The evidence is 2026-12-11, when each repository's own stop file did the same thing.

## For the next check-in

1. Until this RESULT merges, the register reads all seven refusals under SEL-302's cause. Two of them are the
   restart. The failure-class line above gives both causes.
2. Condition 4 is a real fault in seldon and nobody has filed it. A pass that lives across a Neo4j stop fails its
   finish on the old connection after the database is back. The redrive covered it at the price of a second launch.
3. The next restart with dispatch on will add refusals to this class after SEL-302's close. Read the boot time
   (`sysctl kern.boottime`) before reading them as SEL-302 not working.
4. Factory's count has no row for critical-thinking-ai's refusal of 2026-12-25 (`silent_intervals_rows.csv`). I did
   not find why.
5. The register still names seldon's store as partly unread (9 lines). The tool here parsed every line of that store
   that names this reason.

## Checks

- `sh -c "ls cc_tasks/*DIAG-015_*_RESULT.md"`, the changed-paths check and `coordinator_tick.py verify-diag`: run on
  the commit that holds this file. Their output is `docs/evidence/diag015/checks.txt`, committed alone after the run.
- No test suite was run: the branch holds no code seldon runs, only this file and `docs/evidence/diag015/`.
- Nothing was reproduced live. Stopping Neo4j to watch a refusal would stop every repository's dispatcher. The record
  was replayed with the tools in `docs/evidence/diag015/tools/`, each of which only reads.
- FAC-146's page and the held copy of `systematic-debugging` (factory `corpus/inbox/`) were read first, as the task
  asks. Phases 1 to 3 were followed and nothing after them.
- Factory's `silent_intervals.py count --days 30` was re-run at 20:55:33Z; its seven rows for this reason are
  `silent_intervals_rows.csv`.
