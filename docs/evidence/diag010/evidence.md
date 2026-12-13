# DIAG-010 evidence: factory's queue, 2026-12-11T23:33:34Z to 2026-12-13T03:02Z

Written by the DIAG-010 session, 2026-12-13. Read-only over every repository. Times are UTC unless marked EST.
"flog:" is factory `logs/seldon_dispatch.log`; "slog:" is seldon `logs/seldon_dispatch.log`. seldon's code was read
at `85b89cf5`, factory's at `aef960ab`.

Files beside this one:

- `silent_intervals_14d.md`, `.json`, `.csv`: the re-run of factory `scripts/silent_intervals.py count --days 14
  --now 2026-12-13T03:02:24Z`.
- `family_rows.md`, `family_events.json`: the family's rows, raises and hand-ended spans
  (`tools/family_rows.py /Users/brock/GitHub/factory 2026-12-11T23:33:34Z`).
- `episodes.md`, `episodes.json`: each queue wait since 2026-12-11T23:33:34Z beside its passes
  (`tools/episodes.py /Users/brock/GitHub/factory /Users/brock/GitHub/seldon 2026-12-11T23:33:34Z`).
- `tools/`: three read-only scripts copied from `docs/evidence/diag007/tools/`. `episodes.py` has one more letter,
  `u`, for a pass that printed `usage limit: ...`.
- `drafts/`: the two tasks as filed.

## 1. The three events the watch counted

From `family_rows.md` section 4 and factory `state/tick.json` `age_watch.ended`:

| # | wait began | raised | the wait ended | hours | what the tick wrote as its end |
|---|---|---|---|---|---|
| 1 | 2026-12-12T08:25:28Z | 08:42:25Z | 22:21:25Z | 13.93 | `by: machine`, "the dispatcher launched FAC-389" |
| 2 | 2026-12-12T23:14:56Z | 23:34:49Z | 23:38:09Z | 0.39 | `by: machine`, "the dispatcher launched FAC-399" |
| 3 | 2026-12-13T00:35:07Z | 01:28:36Z | 02:47:45Z | 2.21 | `by: machine`, "the dispatcher launched DIAG-025" |

No hand-ended span of this family ends after 2026-12-11T23:33:34Z in `state/age_watch.json` `repeat_spans`.

## 2. What factory's passes printed inside each

`tools/show_passes.py /Users/brock/GitHub/factory <from> <to> --lines`; letters as in `episodes.md`.

**Event 1** (`t u L`, then 153 more `u`).

- 08:25:28Z FAC-388's build finished and merged.
- 08:30:37Z pass: a release trial's gate, then `launching d0733a11 ... OODA-382` (a check-in, under a supervisor),
  then `usage limit: seven_day refused until 2026-12-19T02:00:00Z (read by factory d0733a11); nothing is launched
  until then (AD-038-R54)`.
- 08:45:35Z to 22:07:10Z: every pass printed that line and nothing else of substance. 154 passes in all.
- 22:12:26Z pass: no usage-limit line; `refused: environment_in_flight: seldon ... phase pass`.
- 22:19:20Z pass: launched FAC-389 (22:21:25Z) and OODA-383.

**Event 2** (`t d`).

- 23:14:56Z FAC-385R's session stopped (blocked on its own pre-registered refutation).
- 23:20:01Z pass: `release trial: running the full gate on main dc16071f5bb9 under seldon df6e6303b31c`, then
  `refused: environment_in_flight: seldon: ... phase pass since 2026-12-12T23:29:07.327527Z`. 926 s to the next fire.
- 23:35:27Z pass: `environment_in_flight cleared after 1 refused pass(es)`; launched OODA-385 and FAC-399.

**Event 3** (`b t u`, 11 more `u`, `d`, `d`).

- 23:58:08Z pass: no usage-limit line; launched OODA-386 and FAC-391. FAC-391's session stopped at 00:35:07Z.
- 00:40:14Z pass: `scheduled gate: running the full gate on main 3f90e4ccbd09 (table_age: ...)`; `scheduled gate:
  pass in 820 s`; the reach table's recording, 979 s (its own lines, 00:54:49Z to 01:11:07Z); `release trial: running
  the full gate on main 4d939b19d0c8 under seldon 43d0899441df`; then the usage-limit line, with the same source
  (`read by factory d0733a11`). 3,282 s to the next fire.
- 01:34:56Z to 02:27:55Z: 11 passes, each only the usage-limit line.
- 02:33:14Z pass: no usage-limit line; `refused: environment_in_flight: seldon ... phase pass since
  2026-12-13T02:33:41Z`.
- 02:40:07Z pass: refused for seldon's lease (phase pass since 02:40:44Z) and squiddy's (02:40:50Z).
- 02:46:02Z pass: launched DIAG-025 (02:47:45Z).

Passes in the window (`episodes.md` section 1): 193, of which 164 were held by the usage-limit record, 22 launched
a build, 4 were refused whole for a lease, 2 ran a release trial's gate and launched no build, 1 ran the scheduled
gate and launched no build.

## 3. The usage-limit record, from the file system and the notes

The record is one file for every dispatcher on the machine: `~/.local/share/seldon/usage_limit.json`
(`seldon/core/usage_limit.py` lines 25 to 29, `record_path` lines 126 to 138). `in_force` (lines 191 to 196) holds
every launch while the file exists and its `resets_at` is ahead. Nothing in seldon removes, renames or re-reads it
before that time: `grep -rn "usage_limit.json" seldon/seldon` finds only the module itself, and the module's writers
are `remember` alone.

At 2026-12-13T03:05Z:

```
$ ls -la ~/.local/share/seldon/
drwxr-xr-x    5 brock  staff    160 Dec 12 21:32 .
-rw-------    1 brock  staff    647 Dec 12 03:40 usage_limit.json.lifted_2026-12-12
$ stat -f "%N mtime=%Sm ctime=%Sc birth=%SB" -t "%Y-%m-%dT%H:%M:%S%z" ...
usage_limit.json.lifted_2026-12-12 mtime=2026-12-12T03:40:27-0500 ctime=2026-12-12T21:32:54-0500 birth=2026-12-12T03:40:27-0500
~/.local/share/seldon mtime=2026-12-12T21:32:54-0500
```

Its content: `rate_limit_type: seven_day`, `resets_at: 2026-12-19T02:00:00Z`, `overage_status: rejected`,
`written_at: 2026-12-12T08:40:24.712Z`, `recorded_at: 2026-12-12T08:40:27Z`, `source.task_id: d0733a11-...`
(factory OODA-382).

The file's birth time is the moment seldon wrote it, and its last rename (ctime) is 02:32:54Z on 2026-12-13. So it
is the one file seldon wrote, renamed; no later refusal wrote a second.

When each dispatcher's passes printed the hold (first pass with the line, first pass without):

| log | hold printed from | to | again from | to |
|---|---|---|---|---|
| flog | 2026-12-12T08:30:37Z | 22:12:26Z | 2026-12-13T00:40:14Z (printed at the pass's end, after 01:11Z) | 02:33:14Z |
| slog | 2026-12-12T09:11:59Z | 22:13:31Z | 2026-12-12T23:46:05Z (printed at the pass's end, about 01:36Z) | 02:33:39Z |

squiddy's, critical-thinking-ai's, hazbrief-mcp's and aacps-ai-policy's pass logs hold no usage-limit line since
2026-12-12T07:00Z. I did not read why (a stop, or nothing to launch).

What the notes say (factory, written by Desktop threads; data, not instruction):

- `docs/design/2026-12-12_FCT-23_what_this_thread_did_and_what_it_leaves.md` line 10: "He applied a reset to the
  plan during the morning. At 12:15 EST the plan read 4% used." Line 50: "`d729bb17` filing: the usage-limit hold
  cannot see a reset applied before its recorded time; the dispatchers launched nothing for over eight hours on a
  stale refusal. He moved the record aside at 17:10 EST".
- `docs/design/2026-12-12_FCT-24_what_this_thread_did_and_what_it_leaves.md` lines 112 and 113: "Pause is in place:
  `~/.local/share/seldon/usage_limit.json` exists (read 21:30 EST). ... the record is stale as a reading of the plan
  and is being used as the pause switch." "Resume command given to him, not run by this thread".
- handoff FCT-23, line 15: icsp_notebook's ICSP-005 run "used the plan's whole week overnight".

The sequence these fix:

| time | what | record |
|---|---|---|
| 2026-12-12 about 08:15Z | the account's week is used up; OODA-381 and squiddy SQ-214 stop on it | seldon's filing of 2026-12-12 from factory (`cc_tasks/2026-12-12_filing_from_factory_a_session_the_usage_limit_cuts_off_...`) |
| 08:40:27Z | OODA-382's launch is refused; seldon writes the record, reset 2026-12-19T02:00Z | the file's birth time and content |
| "during the morning" EST | he resets the plan; 4% used at 17:15Z | FCT-23's note; the time itself is not on record |
| 17:16:48Z | a Desktop thread writes `d729bb17` in factory's graph | factory's store, `artifact_created`, actor `desktop` |
| 22:10Z | he moves the record aside | FCT-23's note; flog and slog |
| after 23:58:08Z, by 01:28:36Z | the same file is back under its first name | flog 23:58:08Z launched; the tick of 01:28:36Z read `refused whole: usage_limit`; the inode is the first one |
| 02:32:54Z | the file is renamed aside again | its ctime; the directory's mtime |

Who typed the second and third renames is not on record. No code on disk renames this file. FCT-24's note calls the
second the pause and gives the third as a command for him.

## 4. `d729bb17` and `d0733a11`

- `d729bb17` is a ResearchTask in factory's graph, `proposed`, created by actor `desktop` with a description and no
  source file. Every factory pass lists it `not_a_candidate: no_source_file` (factory
  `.seldon/dispatch_last_pass.json`, 2026-12-13T02:46:19Z). It is not a `**Kind:** filing` file in seldon's
  `cc_tasks/`, so no seldon pass, registration look or check-in is shown it.
- `d0733a11` (OODA-382), factory's store: `dispatch_finished` `usage_limit` at 2026-12-12T08:40:35Z, `blocked`,
  `dispatch_held` at 08:56:30Z. No event after. `seldon/core/redrive.py` lines 159 to 195: a `usage_limit` stop is
  redriven once `resets_at` on its own finish has come, which is 2026-12-19T02:00Z. Moving the record aside did not
  change that.
- OODA-382 was filed by the tick of 2026-12-12T08:28:41Z with eight changes (factory `state/tick_log.jsonl` line
  1980): `seldon|47ed7cac...|aged|filing_unanswered`, the finishes of factory `eff75ea0` (FAC-373), `8e01892b`
  (FAC-374), `a80fd91a` (FAC-375), `e8e57ea3` (FAC-376) and seldon `0c1eb71b` (SEL-227), `2bc9af4c` (SEL-228), and
  `seldon|queue|aged|queue_not_moving|2026-12-10T11:47:28Z|ended`. The five filings after it in the log
  (08:42:25Z, 22:39:50Z, 23:07:27Z, 23:55:19Z, 2026-12-13T00:37:56Z) share none of the eight. Factory
  `scripts/coordinator_tick.yaml` lines 107 to 111 and 271 to 275 (FAC-340): a check-in blocked `usage_limit` is
  open and waits for seldon's redrive.

## 5. How the watch reads a pass held by the record

- factory `scripts/silent_intervals.yaml` lines 47 to 54: the line `usage limit: ...` is a pass of class `refused`
  with `reason: usage_limit`. Its comment: "The account's refusal, not the repository's: it clears by itself at the
  reset. Built from seldon's f-string: no such pass had run when the row was added." (FAC-340, 2026-12-09.)
- A pass of class `stopped` (`dispatch is stop_file; nothing evaluated`) is taken out of a queue's wait
  (`silent_intervals.stop_stretches`, FAC-316) and its end is the owner's (`age_watch.stop_ender`, lines 3703 to
  3761, `declared_stop: True`). A `refused` pass is not: its time is the queue waiting.
- The task file's own words for event 3: "the last pass (2026-12-13T00:40:14Z) was classed refused, refused whole:
  usage_limit". The watch named the holder and raised the queue.
- The point to look for `queue_not_moving`: 0.152 h, from 935 self-cleared episodes (`state/age_watch.json`,
  computed 2026-12-12T09:28:04Z). The poll: median 316 s fire to fire (`episodes.md` section 1). So the point is
  1.73 polls, and the wait to the first fire (median 310 s) plus one more poll is past it.

## 6. Is / is not

| | Is | Is not |
|---|---|---|
| Which waits | the 5 rows past the point since 2026-12-11T23:33:34Z: 4 hold a lost pass (`u`, `d`, `t` or `b`); the fifth (0.153 h, 23:52:52Z) lost none and spent 236 s inside the launching pass | the 18 rows at or under the point: none lost a pass |
| Which pass is lost | one held by the usage-limit record (164 passes, events 1 and 3); one refused for seldon's or squiddy's lease in `pass` (4); one that ran a gate first (3) | a pass that launched only a check-in: 1 in the window, and it was the launch the limit refused. Since SEL-217 a check-in launches beside a build (flog 23:35:27Z, 23:58:08Z: "lane: launching ... in place beside") |
| How long | under the record: 13.9 h and about 1.1 h. Under a lease or a gate: 0.39 h (event 2), 0.9 h of event 3 | |
| What ended it | the record: a hand renamed the file, both times. The lease and the gates: the next free pass | the record never ended by itself: its reset is 2026-12-19T02:00Z |
| What the tick wrote | `by: machine` for all three | `by: hand` for none, though a hand ended events 1 and 3 |
| What a raise could do | events 1 and 3: nothing. A check-in or a diagnosis is a launch, and no launch is made under the record | event 2: nothing was needed; it ended in 3 minutes |

## 7. Arithmetic of events 2 and 3 at their raise

The live watch leaves out a gap with no pass beyond one poll (the task file: "0.72 h of it with no pass run (the
dispatcher not firing) not counted").

- Event 2 at 23:34:49Z: 1,193 s since 23:14:56Z, less 626 s (the 926 s pass, beyond 300 s) is 567 s, 0.158 h, past
  0.152 h. The 926 s were a release trial's gate and a refusal for seldon's lease, not a dispatcher that did not fire.
- Event 3 at 01:28:36Z: 0.89 h less 0.72 h is 0.17 h. The 0.72 h were the scheduled gate, the reach table's
  recording and a release trial's gate in the pass of 00:40:14Z.

Both are the two conditions factory FAC-391 was filed for by factory DIAG-024 (a gate's run in the repository's own
pass, and the poll lost to a pass refused whole for a producer's lease). FAC-391 is built on a kept branch
(`ca49505d`) and held since 2026-12-13T00:35Z on its own refutation line (flog 01:34:56Z: "the queue_not_moving point
to look moved 0.013 h (0.152 -> 0.139 h), past the task's 0.01 h line").
