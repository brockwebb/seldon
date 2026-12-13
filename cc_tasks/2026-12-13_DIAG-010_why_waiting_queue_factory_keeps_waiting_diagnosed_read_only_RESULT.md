# RESULT: DIAG-010. Two of the three waits were the machine's usage-limit record holding every launch: once true and then stale, once placed by hand as a pause. The watch ages that hold as the queue waiting, and nothing but a hand can end it. The third wait is DIAG-007's cause, whose fix is built and held

**What keeps producing this kind.** Since 2026-12-11T23:33:34Z factory's queue was raised three times. In two of
them (2026-12-12T08:25Z, 13.9 h; 2026-12-13T00:35Z, 2.2 h) the holder was one file,
`~/.local/share/seldon/usage_limit.json`, which stops every dispatcher on the machine: 164 of factory's 193 passes
in the window printed its line and launched nothing. Three things made those waits.

1. **The record ends only at the time the refusal stated.** It was written at 08:40Z on 2026-12-12, when the week
   really was used up, with a reset of 2026-12-19. He reset the plan that morning. Nothing launches under the
   hold, so nothing took a newer reading, and every dispatcher held until he renamed the file at 22:10Z.
2. **The same file was then the only switch that stops every dispatcher.** Between 23:58Z and 01:28Z it was put
   back under its first name as a pause, and renamed aside again at 02:32:54Z.
3. **Factory's watch reads a pass held by the record as the queue waiting.** It named the holder ("refused whole:
   usage_limit") and still raised the queue, counted a repeat, and filed a check-in and this diagnosis, none of
   which could launch under the hold. It wrote both ends as the machine's; a hand made both.

The third event (2026-12-12T23:14Z, 0.39 h) and the first and last minutes of the other two are DIAG-007's cause
still standing: a pass lost to a gate run in factory's own pass, or refused whole for seldon's or squiddy's pass
lease, against a point to look (0.152 h) that is 1.73 polls. Factory FAC-391 was filed for exactly that by factory
DIAG-024. It is built on a kept branch and held on its own refutation line.

**What I am sure of** (each from a record, in `docs/evidence/diag010/evidence.md`).

- The file is the one seldon wrote at 08:40:27Z (its birth time), renamed: aside, back, aside. Its last rename is
  02:32:54Z. No code on disk renames it. seldon wrote no event for any of the three.
- Factory's and seldon's pass logs show the hold from 08:30Z to 22:12Z and again to 02:33Z, with launches between
  (factory's pass of 23:58:08Z launched two tasks).
- The first refusal was real: two sessions had stopped on the weekly limit at about 08:15Z.
- The check-in the limit refused (factory OODA-382, `d0733a11`) is still blocked "until 2026-12-19T02:00:00Z".
  Renaming the record did not release it: the redrive reads the reset on the task's own finish. Its eight changes
  were given to no later check-in: factory's tick holds a check-in blocked this way as open, waiting for its
  redrive (FAC-340).
- A Desktop thread wrote the stale hold down the same day, as `d729bb17`. It is a note in factory's graph with no
  file, listed `not_a_candidate: no_source_file` on every factory pass. No session in seldon was ever shown it.
- Event 2 held no usage-limit pass. It was a release trial's gate, then a refusal naming seldon in phase `pass`,
  and it ended by itself three minutes after it was raised.
- Of the 23 queue rows in the window, the 18 at or under the point lost no pass. Of the 5 past it, 4 lost one or
  more.

**What I am not sure of.**

- When he reset the plan. The notes say "during the morning" EST and 4% used at 17:15Z; "over eight hours" stale
  is a thread's word. So I cannot say how much of the 13.5 hours was a true refusal. SEL-237's step 2 dates it from
  the provider's readings in the session logs.
- Who typed the second and third renames, and when the second was. A thread's note calls the second "the pause
  switch" and gives the third as a command for him. The record bounds the second to 23:58:08Z to 01:28:36Z.
- That a launch into a refused limit costs nothing, which the trial in SEL-237 rests on. The code's rule and the
  19 seconds of OODA-382's launch say so. I did not read its log for tokens; SEL-237 measures it first.
- Why squiddy's, critical-thinking-ai's, hazbrief-mcp's and aacps-ai-policy's pass logs hold no usage-limit line.
- What FAC-391's built code does to event 2's raise. I read its task file, not its branch.
- The rows before 2026-12-11T23:33:34Z, the 34.8-hour row of 2026-12-10 among them (DIAG-009 condition 5 has the
  tick's stop), were not re-read.
- The SFV code below is my reading of the taxonomy, not a measured one.

**The one observation that would settle the rest.** The next time the record is written after SEL-237 and FAC-407
are in use: the retire's event says how long the record outlived the limit (`stale_s`, predicted at most one trial
interval and one poll), and factory's tick log shows whether any queue was raised while its last pass was held by
the record (predicted none). A queue raised under the record, or a record that outlives a served launch, means a
condition is missing here. Sooner and smaller: SEL-237's step 2, which dates his reset of 2026-12-12.

**SFV class:** factory:queue | sfv: T4

**Failure class:** factory:queue | seen before: 4 (seldon:SEL-217, seldon:SEL-218, factory:FAC-373, factory:FAC-397) | cause: two of the kind's three events since 2026-12-11T23:33:34Z are the machine's usage-limit record holding every launch, which factory's watch ages as the queue waiting, and which ends only at the reset its refusal stated, so a refusal the plan's reset had superseded held every dispatcher until a hand renamed the file, and the file then served as the only stop for every dispatcher; the third event and the ends of the other two are DIAG-007's cause still standing, a pass lost to a gate run in the pass or refused whole for a producer's pass lease, against a point to look under two polls (record: seldon docs/evidence/diag010/evidence.md sections 1 to 7; seldon/core/usage_limit.py lines 191 to 196 and seldon/core/redrive.py lines 159 to 195 at 85b89cf5; factory scripts/silent_intervals.yaml lines 47 to 54 at aef960ab) | change: removes the cause | sfv: T4

Why T4, as I read `docs/evidence/fac247/sfv_taxonomy_as_read.md` in factory: "A decision is explicitly revised, but
the old value persists in the pipeline's operative state." The plan's limit was revised by its owner and the
refusal recorded before it stayed the dispatchers' operative state for hours. That stretch is the only part of
these three events in which work stood still with nothing able to act. The rest is not a state failure: a refusal
that was true, a pause he placed, and deterministic rules in the watch and the dispatcher, which the class's
earlier lines code `none`.

Recall used: seldon:2026-12-09_DIAG-007_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT, seldon:2026-12-12_DIAG-009_why_not_landed_ungated_keeps_waiting_diagnosed_read_only_RESULT

- DIAG-007's RESULT is the class's earlier diagnosis. Its method (lay each wait beside what the passes printed),
  its tools and its conditions are where this one started. Its condition 1 predicted that a point under two
  polls raises every wait that loses a pass, which is event 2.
- DIAG-009's RESULT gave the form of the first lines and the two lists, and named the filing helper
  (`docs/evidence/diag005/tools/file_fix.py`), which filed both tasks.
- The other six hits were not opened.
- Not hits, and read: factory's FCT-23 and FCT-24 notes (the reset, the rename, the pause), FAC-340's RESULT,
  FAC-391's and FAC-397's task files, FAC-146's page (section 7).
- The held copy of superpowers' `systematic-debugging` in factory-kg was not read: `Network: none` gates the call.
  The installed skill's text was read, and phases 1 to 3 followed.

Evidence, all under `docs/evidence/diag010/`: `evidence.md` (the events, the passes, the record's file and its
sequence, the two ids, the watch's rule, the is / is not table, the arithmetic of the raises); `episodes.md` and
`.json`; `family_rows.md` and `family_events.json`; `silent_intervals_14d.md`, `.json` and `.csv` (the re-run of
`scripts/silent_intervals.py count --days 14` at 2026-12-13T03:02:24Z); `tools/` (three read-only scripts copied
from DIAG-007's, one given a letter for a usage-limit pass); `drafts/` (the two tasks as filed).

## The conditions

### 1. The usage-limit hold ends only at the reset its refusal stated

- `seldon/core/usage_limit.py` lines 191 to 196 (`in_force`): the record holds while `resets_at` is ahead. Its one
  writer is `remember` (lines 164 to 188). The docstring: "no probe is needed", "since the stream states the reset
  time".
- The record: `seven_day`, `resets_at: 2026-12-19T02:00:00Z`, `recorded_at: 2026-12-12T08:40:27Z`, read by factory
  OODA-382 (`evidence.md` section 3).
- Factory's pass log: the hold on 154 passes, 08:30:37Z to 22:07:10Z. seldon's: 09:11:59Z to 22:13:31Z.
- Factory `docs/design/2026-12-12_FCT-23_what_this_thread_did_and_what_it_leaves.md` line 10 (the reset; 4% at
  12:15 EST) and line 50 (the rename at 17:10 EST).
- A reading of the limit comes only from a launched session's stream, and the hold launches none. So the hold
  cannot learn that it is over.
- Where it could have been caught: SEL-155, which built the hold on the one limit then on record (2026-12-05,
  which ended at its stated reset). FAC-295 had already written that he resets the counter mid-week (its RESULT,
  "A second thing is wrong and it is the bank's").
- **Fix, in seldon:** SEL-237 Part A. The hold lets one launch through at an interval; a served launch retires
  the record, with an event.

### 2. A task the limit refused waits for the stated reset even after the hold is gone

- `seldon/core/redrive.py` lines 159 to 195: a `usage_limit` stop is redriven once `resets_at` on its own finish
  has come.
- Factory's store: `d0733a11` `dispatch_finished` `usage_limit` at 2026-12-12T08:40:35Z, `dispatch_held` at
  08:56:30Z, nothing after (`evidence.md` section 4).
- Its eight changes (an aged filing, six finishes with no task following them, FAC-373's among them, and one ended
  wait; factory `state/tick_log.jsonl` line 1980) are in none of the five check-ins filed after it. Factory
  `scripts/coordinator_tick.yaml` lines 271 to 275 settle such a block as "seldon's own pass redrives it". That
  redrive is due 2026-12-19T02:00Z. So these eight wait six more days with nothing acting on them.
- **Fix, in seldon:** SEL-237 Part A, the redrive rule.

### 3. The watch ages the hold as the queue waiting, and writes a hand's end as the machine's

- Factory `scripts/silent_intervals.yaml` lines 47 to 54: the line is class `refused`, `reason: usage_limit`.
  "Built from seldon's f-string: no such pass had run when the row was added" (FAC-340).
- `silent_intervals.stop_stretches` and `age_watch.stop_ender` (lines 3703 to 3761) take a stop out of a wait and
  give its lift to its owner. Nothing does the same for this hold.
- The raises: 08:42:25Z (after 0.28 h; the wait ran 13.9 h) and 01:28:36Z (the task file's own words name
  `usage_limit`). `state/tick.json` `age_watch.ended`: both `by: machine`.
- The tick of 08:42:25Z filed check-in OODA-383 (`state/tick_log.jsonl` line 1982). It launched at 22:19:20Z.
  This diagnosis was filed at 01:28:36Z and launched after the rename of 02:32:54Z.
- Where it could have been caught: FAC-340, which took the hold into the pass reader as one more refusal.
- **Fix, in factory:** FAC-407.

### 4. The record is the only stop that reaches every dispatcher

- Each repository has its own `dispatch.stop_file`. The record's directory holds the one file all of them read.
- Factory `docs/design/2026-12-12_FCT-24_what_this_thread_did_and_what_it_leaves.md` lines 112 and 113: "is being
  used as the pause switch".
- Once condition 1 is fixed the record cannot serve as a pause: a served trial would end it. So the fix for 1
  owes him a declared stop.
- **Fix, in seldon:** SEL-237 Part B. One stop file for the machine, printed as the stop line every pass-log
  reader already knows, and a verb that retires the record and says so.

### 5. A pass lost to a gate or to a producer's pass lease is past the point to look (DIAG-007, still true)

- Event 2: the pass of 23:20:01Z ran a release trial's gate and was then refused for seldon's lease (926 s). At
  the raise, 1,193 s less 626 s left out is 567 s, against a point of 547 s (`evidence.md` section 7).
- Event 3: the pass of 00:40:14Z ran the scheduled gate (820 s), the reach table's recording (979 s) and a release
  trial's gate. After the rename, two more passes were refused for seldon's and squiddy's leases: every dispatcher
  resumed in the same minute.
- The point is 0.152 h and the poll 316 s: 1.73 polls. DIAG-007's condition 1 said this would raise every wait
  that loses one pass.
- **Fix:** already filed by others: FAC-391 and FAC-397, below. I filed nothing for it.

## Is / is not

The full table is `docs/evidence/diag010/evidence.md` section 6. Its lines that matter:

| | Is | Is not |
|---|---|---|
| Which pass is lost | one held by the usage-limit record (164); one refused for a producer's lease (4); one that ran a gate first (3) | one that launched only a check-in: since SEL-217 it launches beside a build |
| What ended it | under the record: a hand's rename, both times | by itself: the record's reset is 2026-12-19 |
| What ended the others | the next free pass (event 2, three minutes after the raise) | a person |
| What a raise could do | under the record: nothing; a check-in and a diagnosis are launches | |
| Where | factory and seldon printed the hold | four other pass logs hold no such line; not read why |

## Hypotheses, one at a time

1. The long waits are one holder, the usage-limit record. Confirmed: 164 of 193 passes; events 1 and 3.
2. The record came back by itself (a second refusal). Refuted: one inode, born 08:40:27Z; no later `recorded_at`.
3. Some code restores or renames it. Refuted for the code on disk: only `remember` writes the path, and it writes
   a new file.
4. The first refusal was false. Refuted: two sessions stopped on the limit at about 08:15Z. It became untrue
   later, at a time not on record.
5. Lifting the record releases what it refused. Refuted: `d0733a11` is still blocked.
6. Event 2 is the record too. Refuted: no such pass inside it; it is a gate and a lease refusal.
7. A check-in's launch still costs the queue a pass (DIAG-007 condition 2). Refuted since SEL-217: the passes of
   23:35:27Z and 23:58:08Z launched a check-in and a build together.

## Not filed, and why

- **The point to look.** It is under two polls, and FAC-391's own change moved it further (0.152 to 0.139 h), which
  is why FAC-391 is held. That hold is a check-in's to judge, with DN-015 section 7's recount due 2026-12-16. A
  diagnosis sets no threshold (F-052).
- **The week statement that showed an old reading as the present** (the second thing `d729bb17` asks). It is
  factory's bank, a different reading from the queue's, and I read no record of it.
- **Every dispatcher resuming in the same minute.** FAC-397 already decides whether the timers get a random phase.
- **`d729bb17` itself.** I cannot list it below: it has no file. SEL-237 answers its first ask in substance and
  says so in its header. Closing the note is factory's.

## Fixes already filed by others

- factory: cc_tasks/2026-12-12_FAC-391_a_queue_s_wait_leaves_out_the_time_its_dispatcher_s_own_order_held_it.md
- factory: cc_tasks/2026-12-12_FAC-397_sel_218_s_prediction_is_read_on_factory_s_first_whole_day_under_the_re.md

## Filed

- seldon: cc_tasks/2026-12-13_SEL-237_a_usage_limit_hold_is_tried_at_an_interval_and_retired_when_a_launch_i.md
- factory: cc_tasks/2026-12-13_FAC-407_a_queue_held_by_the_machine_s_usage_limit_record_is_not_aged_as_waitin.md

## About the two filed, and the two already filed

- **SEL-237** (seldon task `a07abd37`, est. 0.9M, `Exclusive: yes` because it writes an AD-038 addendum). Part A:
  while a record is in force, one launch on the machine is let through each interval. Refused, it rewrites the
  record; served, it retires the record under a dated name and writes an event; tasks the record refused are then
  redriven. The trial is the launch the pass would make anyway, so it adds no session kind and, if a refused
  launch is free as the code says, no tokens. Part B: a verb that retires the record, and one stop file for every
  dispatcher. The pattern is a circuit breaker's half-open state. I read no held copy of it, the header says so,
  and its step 1 reads one or asks the Library. Its interval starts at 3600 s as a configured parameter, with the
  two limits on record as its only basis.
- **FAC-407** (factory task `d77a63a6`, est. 0.5M, `Exclusive: no`). In FAC-316's form: a stretch of passes held
  by the record is taken out of a queue's wait in the count and the live watch, named, and ended by a hand when
  the file was renamed aside. Predicted: the raises of 08:42:25Z and 01:28:36Z are not made. It says plainly that
  a raise may still be made after the rename for the lease refusals there, unless FAC-391 is on main too.
- Each draft was read by factory's `touches_lint.findings` (no finding) and `failure_classes.parse_line` before it
  was filed. The lookup for `factory:queue` gives 4 fixes before these, and each line copies them.
- Registration printed that the estimates are 4.9 and 2.7 times the build class's median actual (183k). They stand
  as filed: each names the task of its own shape as its basis, and a registered header is not edited.
- Neither is built, so no hypothesis here has been tested. Each task's replay is its first test.
- **FAC-391** (factory, blocked, branch kept at `ca49505d`) and **FAC-397** (factory, open) are listed for
  condition 5 on their task files. I did not read FAC-391's RESULT on its branch.
- FAC-407, FAC-391 and factory FAC-404 all change `scripts/silent_intervals.py` and `scripts/age_watch.py`.
  FAC-407's step 1 says to read the other two first and build on main as it is.

## Not done, and not mine to do

- No code, configuration or other task's file was changed. Nothing was launched, redriven, lifted or renamed.
- `~/.local/share/seldon/usage_limit.json.lifted_2026-12-12` was read and left as it is.
- Nothing is asked of him. OODA-382 and its eight changes stay as they are until 2026-12-19T02:00Z or until
  SEL-237's rule releases them. Should he want them sooner, the line is below; I did not run it, and I did not
  test that a redrive by hand goes ahead of the recorded reset. In any shell:

  `cd /Users/brock/GitHub/factory && seldon dispatch redrive d0733a11`

## Checks

Run from this worktree on commit `b339c76d`, which holds the evidence and this file, 2026-12-13T03:20Z:

- `sh -c "ls cc_tasks/*DIAG-010_*_RESULT.md"`: exit 0, this file.
- `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
  exit 0. The branch changes only `docs/evidence/diag010/` and this file.
- `coordinator_tick.py verify-diag ... --home seldon --root /Users/brock/GitHub/factory`: "2 new task(s): OK"
  (SEL-237 900k, FAC-407 500k; FAC-391 and FAC-397 each "filed by another session: not counted"), and
  "1 cc_tasks/ file(s) changed: OK" (this file).

No test suite was run: the branch holds no code.

## Spend

261,609 tokens at Part A's `part_complete` record (wall 1,227 s) against an estimate of 450k: 58 percent.
