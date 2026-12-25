# DIAG-015 evidence: what stopped Neo4j each time, and which dispatchers refused

Written by the DIAG-015 session, 2026-12-25 (UTC times throughout). Read-only: nothing here was run against a
database, and no file outside this directory and the RESULT was written. Every file named is in this directory unless a
repository is named.

## 1. The seven refusals, one line per store (`refusal_lines.txt`)

`tools/refusal_lines.py` lists every `dispatch_refused` event with reason `database_unavailable` in the nine
registered repositories on disk. It finds seven, the seven the task names, and no other:

| Repository | Store line | Time | Task |
|---|---|---|---|
| aacps-ai-policy | 191 | 2026-12-09T14:06:55Z | none |
| critical-thinking-ai | 5052 | 2026-12-09T14:06:57Z | none |
| icsp_notebook | 3833 | 2026-12-25T10:12:49Z | none |
| factory | 40174 | 2026-12-25T10:14:24Z | none |
| arnold | 18097 | 2026-12-25T10:17:33Z | none |
| squiddy | 18282 | 2026-12-25T10:17:41Z | none |
| critical-thinking-ai | 8159 | 2026-12-25T10:17:44Z | none |

Each carries the same error: `ServiceUnavailable: Couldn't connect to localhost:7687`. Each has `task_id: null`: it is
a pass that could not open the graph, not a task that failed. The dispatcher writes one event per outage, at the
first refused pass (icsp_notebook refused two fires on 12-25 and has one event).

## 2. Neo4j's own log (`neo4j_lifecycle.txt`)

One instance serves every repository (`dbms-ca4b6b06-a357-4650-8923-d175f4caa2ac` under Neo4j Desktop). Since
2026-12-01 its `logs/neo4j.log` shows four stops, each "Neo4j Server shutdown initiated by request", which is an
orderly stop that something asked for:

| Stop asked | Stopped | Started again | Down | Refusals recorded |
|---|---|---|---|---|
| 2026-12-09T14:06:53Z | 14:07:55Z | 14:13:42Z | 6.8 min | 2 |
| 2026-12-11T03:40:48Z | 03:41:03Z | 11:39:52Z | 7 h 59 min | 0 |
| 2026-12-11T11:40:29Z | 11:41:06Z | 11:42:19Z | 1.8 min | 0 |
| 2026-12-25T10:12:40Z | 10:13:20Z | 10:21:44Z | 9.1 min | 5 |

Nothing in the log says what started it each time. On 12-25 it was SEL-298's session (its RESULT, "Incident"). The start of 12-09 and the first start of 12-11 each follow a boot of the machine.

## 3. 2026-12-09: the operator's restart of the machine

- seldon `cc_tasks/2026-12-09_DIAG-008_..._ADDENDUM_01_the_operator_read_fseventsd_at_24_gb_and_it_is_the_second_time.md`
  line 5: at 08:12 EST (13:12Z) the operator reported `fseventsd` at about 24 GB and "He is restarting it."
- The boot time was read that day with `sysctl kern.boottime` by two check-ins: 2026-12-09T14:08:59Z (seldon SEL-204
  ADDENDUM 01 line 7 and SEL-205 ADDENDUM 01 line 7, from factory OODA-352; squiddy SQ-206 ADDENDUM 01, from factory
  OODA-358). Factory OODA-352's RESULT line 31: "This is his restart, so it is an expected interruption and not a
  failure kind to diagnose."
- Neo4j was asked to stop at 14:06:53Z, 126 s before that boot, and started at 14:13:30Z, 4.5 min after it.
- `events_2026-12-09.txt`: no store holds an event from 14:07:46Z to 14:16:04Z. The first events after are two
  `holder_gone` finishes in seldon (SEL-204, SEL-205).
- `calls_2026-12-09_1404_to_1407.txt`: three session transcripts were open in the three minutes before the stop
  (SEL-204, SEL-205, squiddy SQ-206). Their 16 tool calls are edits, greps, a test run and a poll. All three
  transcripts end between 14:06 and 14:08.
- `signal_words_2026-12-09_1300_to_1407.txt`: of 178 tool calls in five transcripts in the 67 minutes before the stop,
  none holds `pkill`, `killall`, `kill`, `neo4j`, `launchctl`, `reboot` or `osascript`. The one line printed holds the
  word "shutdown" in a description of a `sample` call. The two scripts SEL-205 ran in that time
  (`docs/evidence/sel205/tools/launch.sh` and `run.sh`) hold neither `kill` nor `neo4j`.
- `fires_2026-12-09.txt`: four dispatchers fired while Neo4j was stopping (14:06:53Z to 14:06:55Z). The two with
  dispatch on refused (aacps-ai-policy, critical-thinking-ai). arnold's was `disabled` and hazbrief-mcp's was held by
  its stop file. factory's and seldon's last fires were at 14:02 and their next at 14:15:56Z.
- aacps-ai-policy `logs/seldon_dispatch.log` lines 33998 to 34007: "refused: database_unavailable ... pass 1 of this
  outage", "notify: sent", and at the next fire (14:15:56Z) "database available again after 1 refused pass(es)".
  That pass read "nothing eligible (0 open, 0 candidate(s))".

Not read: the system log (`log show` answered "Operation not permitted") and the login record (`last reboot` begins
2026-12-25). Today's `sysctl kern.boottime` gives the later boot, 2026-12-11T04:31:14Z.

## 4. 2026-12-11: Neo4j down for eight hours and nothing refused

- Every repository's dispatch was stopped by a stop file from 2026-12-10T11:36Z to 11:52Z (one after another) until
  2026-12-11T22:16Z. The machine booted at 04:31:14Z (today's `sysctl kern.boottime`).
- `fires_while_neo4j_was_down.txt`, second block: 422 fires in five repositories read "dispatch is stop_file; nothing
  evaluated", 84 in arnold read "dispatch is disabled", and none refused.
- `events_2026-12-11_counts.txt`: one event in all stores in those eight hours.
- Why the machine was restarted that night, and who set the stop files, I did not find in the records I read.

## 5. 2026-12-25: a session's `pkill` (ADDENDUM 01 item 1, confirmed and not investigated again)

- seldon `cc_tasks/2026-12-25_SEL-298_..._RESULT.md` line 55: the command, run at 05:12:39 local (10:12:39Z).
- Neo4j was asked to stop at 10:12:40.145Z, one second later.
- `fires_while_neo4j_was_down.txt`, fourth block, and `events_2026-12-25.txt`: icsp_notebook, factory, arnold,
  squiddy and critical-thinking-ai refused. aacps-ai-policy and hazbrief-mcp were held by their stop files and did
  not.
- `swap_2026-12-25.txt` (ADDENDUM 01 item 2): swap used was 31.2 GB at 09:35Z, when nothing stopped, and 21.2 GB at
  10:02Z, ten minutes before the stop. It fell to 7.5 GB by 10:17Z, after the processes had ended. A stop for lack of
  memory leaves no "shutdown initiated by request" line.

## 6. How each refusal ended (`silent_intervals_rows.csv`)

Factory's `scripts/silent_intervals.py count --days 30`, run at 2026-12-25T20:55:33Z, holds seven rows with this
reason. Six are refused dispatchers. Five ended "dispatcher (by itself)" after 1 or 2 refused passes, 0.08 to 0.17 h.
Factory's ended at 0.36 h, with the tick named as the ender. The seventh is seldon's SEL-298, blocked at 10:53:03Z and
redriven by the dispatcher at 10:58:22Z. The count has no row for critical-thinking-ai's refusal of 12-25; I did not
find why.

## 7. Seen beside the class: a finish that failed after Neo4j was back

seldon `logs/seldon_dispatch.log` lines 9239 to 9272. The pass that launched SEL-298 fired at 10:01:52Z and held a
connection to Neo4j from then. Neo4j was back at 10:21:44Z. At 10:53:01Z (05:53 local) that pass wrote to the old
connection: "BrokenPipeError(32, 'Broken pipe')". It recorded `finished b693f691 database_unavailable -> blocked`,
31 minutes after the database was available. The next pass redrove the task at 10:58:22Z and a second launch landed
the work. This is a `dispatch_finished` event, so the class `kind:refused:database_unavailable` does not count it.
squiddy's SQ-265 finished `database_unavailable` at 10:12:45Z, while Neo4j was stopping; that one was true.

## Tools

- `tools/refusal_lines.py`: section 1.
- `tools/events_between.py --start <UTC> --end <UTC> [--counts]`: every store's events in a window.
- `tools/fires_around.py --start <UTC> --end <UTC> [--summary]`: what each dispatcher did at each fire.
- `tools/calls_in_window.py --start <UTC> --end <UTC> [--word W ...]`: session tool calls in a window, from the
  transcripts under `~/.claude/projects`. It does not see calls made inside a script file or by a Desktop thread.
- `tools/swap_readings.py --start <UTC> --end <UTC>`: factory's five-minute machine readings.
