# RESULT: DIAG-001, why `idle_slot:exclusive` keeps waiting

**The diagnosis is done; one of this task's three acceptance checks fails, and I could not make it pass honestly.**
The third check (`verify-diag`) looks for the fix tasks I filed in factory under seldon's checkout, because a session
seldon dispatches carries seldon's primary path in `SELDON_PRIMARY_CHECKOUT` and factory's script takes that as
factory's own. It prints `0 new task(s): FAIL`; the same command with that one variable removed prints
`3 new task(s): OK`. The three tasks are registered in factory and within the limits. The fix for the check is the
third of them, FAC-203. What would let this task pass as written: FAC-203 merged, or the check run without that
variable. Outputs are in `## Checks`; the outlet used is stop and report, with one Hive note (note 4).
The stop gate refused this session's end once on that check (round 1) and said a second end with the same output is
let go as `no_progress` with the branch not merged. So this file and `docs/evidence/diag001/` stay on branch
`worktree-scalable-scribbling-hejlsberg` (commit `f3dc2004` and the one after) until FAC-203 lands and the check is
run again; FAC-202 and FAC-203 each say what to do while this RESULT is not on seldon's main.

**What keeps producing it.** A slot stands idle in factory whenever a task marked `Exclusive: yes` is in its queue.
seldon's planner makes that task wait for every task ahead of it and makes every task behind it wait for it, so one
mark turns two slots into one for as long as the queue ahead takes. Factory's templates, and the sessions that copy
them, wrote the mark on 21 of the 76 task files of three days that are not check-ins. This is designed behaviour in
seldon meeting a habit in factory. A Desktop thread found the same cause and filed its fix, FAC-200, about four and a
half hours after this diagnosis was filed and seconds before it launched.

**The alarm that started this diagnosis was false.** The watch said six candidates had waited 0.63 h on FAC-190 with
nothing launched, and that factory's dispatcher was not running. FAC-190 had launched 24 minutes earlier and merged 50
seconds earlier. The dispatcher was running: it had just finished a 24.6-minute pass that ran FAC-190 inside itself.
Of the three events behind "the 3rd of its kind in 14 days", one was a real wait that a Desktop thread ended, one was
the laptop asleep, and one was this.

**Sure:** the planner rule and the marks (read in code and in the task files); that the wait of 22:16Z was over when
the diagnosis was filed; why the watch and the session start misread it; that the 21:03Z raise was sleep; that one
queue state on the night of 3 December was filed as three diagnoses.

**Not sure:** whether removing the mark frees the second slot or only renames the wait to `overlap`; whether the two
real long waits would have cleared without a person, and when. FAC-200's own hour counts are its author's; I checked
its marks and the planner rule, not its hours.

**The one observation that would settle the rest:** FAC-200's replay script over the first 48 hours after FAC-200
merges. If the task-hours waited as `exclusive` and `exclusive_waits` fall from the 92.5 in 24 hours it reports to
near zero and the hours with both slots running rise from 2.2, the mark was the producer. If the idle hours move to
`overlap`, the producer is how broadly tasks declare what they touch, which factory DIAG-007 is reading.

**Task:** DIAG-001 (seldon), filed by factory's tick at 2026-12-02T22:54:21Z, launched 2026-12-03T03:27:47Z.
**Branch:** `worktree-scalable-scribbling-hejlsberg`. **Addenda:** none (`ls cc_tasks/ | grep -F DIAG-001` lists the base task only).
**Evidence:** `docs/evidence/diag001/` (its README names each file and how it was made).

Recall used: none

- squiddy R-12, DI-267, R-239 and R-287, seldon AD-029 and the SEL-071 RESULT did not bear on a dispatcher's idle slot.

## 1. What was read

Phases 1 to 3 of the held copy of `systematic-debugging` (factory `corpus/inbox/vincent_superpowers_systematic_debugging.md`),
after FAC-146's page and DN-015. Nothing was fixed and no code or configuration was edited.

- factory's pass log (`logs/seldon_dispatch.log` and `logs/dispatch/seldon_dispatch.20261202T011227Z.log`), its event
  store, `.seldon/dispatch_last_pass.json`, `.seldon/lock_journal.jsonl`, `state/tick_log.jsonl`, `state/tick.json`,
  `state/age_watch.json`, the task files of every episode, and the machine's power log (`pmset -g log`).
- `scripts/silent_intervals.py count` re-run for the 14 days to 2026-12-03T03:30:39Z (`silent_intervals_totals.md`):
  28 `idle_slot_with_candidates` rows, 17.9 h; 25 are factory's, all since 2026-12-01T10:19Z, when factory first ran
  two slots.
- The code on both sides: seldon `seldon/core/dispatch.py` `plan_launches` and `parse_concurrency`,
  `seldon/commands/dispatch.py` `_record_last_pass`; factory `scripts/age_watch.py`, `scripts/silent_intervals.py`,
  `scripts/session_start.py`.

## 2. Is, and is not

| | is | is not |
|---|---|---|
| where | factory only (`max_parallel: 2`); 25 intervals in 2.7 days | the seven repositories that run one slot (seldon's 3 rows have 0 candidates and are another thing) |
| when | every time a task marked `Exclusive: yes` is queued while a build runs: 22 of the 25 intervals print `exclusive` or `exclusive_waits` | when only tasks with separate Touches wait: both slots run |
| how long, cleared by itself | the rest of the running task's session: 18 intervals, 0.09 to 1.36 h, each ended by the dispatcher's own next launch, 15 of them straight after the running task's finish (`episodes.md` section 1) | longer than the running session, unless something below also holds |
| how long, ended by a person | when the queue ahead of the exclusive task is long: FAC-158 behind FAC-157 on 1 December (1.94 h, a Desktop thread superseded FAC-158); REVIEW-011 behind four tasks that ran one at a time on 3 December (3.2 h, a Desktop thread ordered it after FAC-200) | a short session ahead |
| raised by the watch | four raises: 21:03Z (1.38 of 1.57 h asleep), 22:54Z (the holder had merged), 02:11Z and 03:22Z on 3 December (real, REVIEW-011) | the 1 December wait, which a person found first |
| what the count calls the ender | "the tick", "the decision register", "a Desktop thread": whoever wrote first after the last idle pass | who or what freed the queue: in 18 of 25 the dispatcher's own next launch; in 3 a Desktop thread acted first (rows 5, 6, 13); in 1 the holder's supervisor dying (row 21); 3 ended only because a check-in made the pass print two running (rows 10, 20, 22) |

Build sessions in the same days ran a median of 0.44 h and an 80th percentile of 0.73 h (59 sessions); 19 of 59 ran
longer than the 0.551 h point to look. A wait behind a fresh session outlives the point about one time in three by
design.

## 3. The conditions, one hypothesis at a time

Each was written as a hypothesis, then one record was read that could refute it.

### Condition 1: the mark is written by templates and copied (factory)

- Hypothesis: the exclusive tasks are marked by habit, not by need. Observation: the headers of three days' task files.
  All 5 REVIEWs and 16 of 64 build or page tasks carry `Exclusive: yes` (`episodes.md` section 3):
  `templates/review_task.md` line 12 and `templates/replay_task.md` line 11 write it; the 8 review follow-ups and 7
  tasks filed by check-ins copied it. In the episode of 22:16Z the three exclusive tasks were FAC-190 and FAC-191
  (REVIEW-010's follow-ups, line 13 of each) and FAC-192 (filed by a check-in, line 23). Confirmed.
- Where it could have been caught: at filing. Nothing at registration says what an exclusive mark costs a two-slot queue.
- Fix: FAC-200, already filed in factory by a Desktop thread (section 5). I file nothing for this condition.

### Condition 2: a waiting exclusive task holds the whole queue (seldon, by design)

- `plan_launches` (`seldon/core/dispatch.py` lines 776 to 788): an exclusive candidate is deferred as
  `exclusive_waits` while anything is held, running or only waiting ahead of it, and every later candidate is deferred
  as `exclusive` behind it. The docstring (lines 717 to 722) states the choice: writer preference, so the exclusive
  task is not starved (Courtois, Heymans and Parnas 1971).
- Hypothesis: the cost grows with the queue ahead, not with the exclusive task's own length. Observation: REVIEW-011
  (`458d2f5c`) waited from 2026-12-03T00:12:55Z on FAC-193 to FAC-196, which ran one at a time because their Touches
  meet; by 03:24:07Z six tasks waited behind it with a slot free (pass log lines 5416 and 6457). It ended at 03:27:30Z
  when a Desktop thread set FAC-200 to precede it (factory `seldon_events.jsonl` line 14142). Confirmed.
- Where it could have been caught: F-061's move to two slots did not count how much of the queue was exclusive.
- Fix: none filed. With the mark rare (FAC-200) the rule does what it was chosen for. If FAC-200's 48-hour reading
  still shows hours lost behind a waiting exclusive task, the question for seldon is whether a waiting exclusive task
  should hold candidates that could finish before it can start; that is a design question with prior art of its own
  (bounded overtaking in fair reader-writer locks) and I did not open it.

### Condition 3: the watch judged the wait from a pass that had not finished (factory)

- Hypothesis: at 22:54:21Z the wait on FAC-190 was already over. Observation: FAC-190 `dispatch_launched`
  22:30:17Z and `completed` 22:53:31Z (factory `seldon_events.jsonl` lines 13710 and 13727); the tick that raised
  the wait lists FAC-190's finish among its own changes (`tick_log_line_476.json`). Confirmed. By the count's rule
  the interval was 22:16:34Z to 22:29:00Z, 0.21 h.
- Why: `age_watch.last_pass_episodes` reads the newest finished pass. An exclusive task runs inside the pass that
  launches it: the pass of 22:29:00Z (pass log line 5207) held the pass lease from 22:29:03Z to 22:53:38Z, 1,475 s
  (`lock_journal_lines_612_632.jsonl`, journal lines 622 and 624). Until it ended, the newest finished pass was
  22:22:31Z, a check-in's launch, which carries an episode on. After it ended the watch read it as "from
  2026-12-02T22:29:00Z, 25 min old, more than 3 polls of 300 s, and no session is in flight; its episodes are kept as
  they were" (`scripts/age_watch.py` lines 660 to 663). A pass is aged from its start; this one had ended 43 s before.
- Where it could have been caught: in the same tick. The board held the holder's launch and finish; the idle reading
  never looks at the holder.
- Fix: FAC-201 (factory), Part A steps 1 and 2.

### Condition 4: the session start calls a dispatcher dead in the gap after a long pass (factory, on a seldon record)

- Hypothesis: "it is not running" was the same misreading. Observation: `session_start.dispatcher_items` (lines 145
  to 155) compares now with the last-pass record's `at` when the lease is free. seldon writes `at` once, before the
  plan (`seldon/commands/dispatch.py` line 2234, called at line 314), and nothing records when a pass ended. At
  22:54:21Z the lease had been free 43 s and `at` was 24 minutes old. Confirmed. The next pass fired at 22:58:39Z.
- How often: seven passes held factory's lease over 15 minutes between 2026-12-02T06:54Z (where the journal starts)
  and 2026-12-03T03:30Z, and a tick fell in the gap after every one (`long_passes.md`).
- What it cost: DN-015-D4 sent this diagnosis to seldon, where it waited 4.5 hours in the queue.
- Fix: FAC-201 (factory), Part A step 3. On seldon's side the missing fact is when a pass ended; factory's filings
  `8d5a7a97` and `de4c18d2` already ask seldon for a pass outcome record and neither has an answering task. I did not
  file a third. Whoever answers them should put the pass's end time in that record.

### Condition 5: hours the machine slept are counted as waiting (factory)

- Hypothesis: the 21:03:42Z raise was not a wait. Observation: the power log. Clamshell sleep from 20:00:14Z to
  21:41:27Z, with short dark wakes; no pass between 19:56:53Z and 21:25:41Z (pass log lines 4899 and 4931). 1.38 of the
  interval's 1.57 h was sleep (`episodes.md` row 20). Confirmed. The 1 December wait held 0.46 h of sleep in its 1.94 h.
- That row is the largest of the four samples of `idle_slot:exclusive_waits`, so it is that category's point to look.
- Where it could have been caught: the count already classes a gap with no pass (`dispatcher_no_pass`, 100 rows,
  70.5 h across the repositories) and does not take it out of an interval that spans it.
- Fix: FAC-201 (factory), Part A step 4.

### Condition 6: one queue state is several categories, and each files its own diagnosis (factory)

- Hypothesis: the diagnoses of that night are one question. Observation: `state/tick.json` `age_watch.diagnoses` and
  `tick_log.jsonl` lines 489, 490, 497 and 498. REVIEW-011's hold was filed or held as `queue_not_moving` (seldon
  DIAG-002, 01:04:21Z), `idle_slot:exclusive` (this task) and `idle_slot:overlap` (factory DIAG-007, 03:14:26Z).
  Confirmed: three estimates of 450k tokens on one state.
- An idle episode's key (`age_watch.episode_key`, lines 951 to 953) does not name its holder. One pass with two
  holders was recorded twice under one key at 02:05:15Z, and DIAG-007's "3rd of its kind" is those two entries and
  the live episode.
- The count names a run of passes by its most frequent reason; the live watch names each holder's episode by that
  holder's reason. The wait of 22:16:34Z is `idle_slot:exclusive_waits` in the count and `idle_slot:exclusive` live.
- Fix: FAC-202 (factory), Part A steps 1 and 2.

### Condition 7: a closed diagnosis is followed by another while its fix is open (factory)

- Read in code, not yet observed: `age_watch.diagnose_step` (lines 1081 to 1090) files a new diagnosis for the first
  aged episode a closed one did not cover. Two raises (02:11:50Z, 03:22:07Z) are already recorded behind this task.
  When this task closes, the next aged `idle_slot:exclusive` episode files another 450k diagnosis, with FAC-200 open.
- The observation that would refute it: no new `idle_slot:exclusive` diagnosis in `state/tick.json` in the 24 hours
  after this task completes, with an aged episode of the category in `tick_log.jsonl` in that time.
- Fix: FAC-202 (factory), Part A step 3. That step reads the two lists at the end of this file.

## 4. What I did not chase

- FAC-189's supervisor died at its own merge (22:29:08Z, `released_unfinished`), which is what let FAC-190 start.
  seldon SEL-114 answers that filing; it shortened this wait and did not cause it.
- A pass's `N running` counts a check-in, which takes no build slot. The count and the watch call a pass idle only
  when `running` is under the slots, so an idle interval starts when a check-in ends and stops when one starts: the
  wait of 22:16:34Z began when OODA-200 was reaped (pass log line 5137; the pass before, line 5102, printed two
  running with the same six candidates waiting). FAC-189's `queue_not_moving` reads the event store to get past
  this, and FAC-202 makes the two readings one fact.
- An exclusive task's pass holds the pass lease for the whole session, so no other pass runs and a finished check-in
  waits for the merge lock (OODA-201 waited 793 s, journal line 625). Known in seldon (SEL-054); it fades with the mark.
- Registration rewrote FAC-201's first premise. The RESULT it names was not on seldon's main when I filed, so the
  retry under AD-038-R18 replaced the check with `test -d ../seldon/cc_tasks`, which is always true. FAC-201 can
  therefore launch before this RESULT merges; its findings are written in its own text, so it does not depend on
  this file. FAC-202 carries a stop rule in its first step instead.
- FAC-203's registration printed "this registration's event lines were NOT committed
  (store_dirty_before_registration)": factory's event store already held another writer's uncommitted lines. The
  task file is committed (`fc34a421`); factory's standing dispatcher commits store lines on each pass (its pass log,
  `record: ... reconciled by the standing dispatcher`). I may not run git in factory, so I did not. Its next pass
  planned FAC-203 with the rest (`3ce8d1b5 waits (overlap)`, the pass log's last lines at 03:55Z), so the queue was
  not refused over it.
- The stop gate's second round also ran seldon's scoped gate (documents, task_records) and it was red once:
  `1 failed, 665 passed, 1 skipped`, the one being
  `tests/test_friction001_registration_premises.py::test_an_outage_is_one_refusal_and_one_notification_not_a_traceback`
  with `DatabaseNotFound ... 'seldon-test-p<pid>'` raised from `seldon/commands/dispatch.py:213` (`_claim_in_flight`).
  This branch changes no code (check 2). Run alone in this worktree the test fails the same way twice; run with its
  whole file it passes (`6 passed`). So it depends on an earlier test on the same worker having made the per-process
  test database: an order-dependent test in seldon, of SEL-091's kind, not a result of this task. I filed nothing for
  it (three tasks are filed, the limit) and may not edit code here; it is for a seldon session to file and fix.

## 5. The acceptance check that fails (a fourth finding, outside the question asked)

- Is: `verify-diag ... --home seldon --root /Users/brock/GitHub/factory`, run in this session, resolves `factory` to
  `/Users/brock/GitHub/seldon`. Is not: wrong for a diagnosis homed in factory (the variable names factory there), or
  for a seldon diagnosis that files `- none` or files only in seldon (seldon's path comes out right from either base).
- Records: factory `scripts/coordinator_tick.py` line 3626 passes `spec_check.primary_base(root)` as `base`;
  `scripts/spec_check.py` lines 193 to 195 return `SELDON_PRIMARY_CHECKOUT` when it is set, whatever `root` is;
  `coordinator_tick.py` line 3525 returns `base` for factory's own name. `tests/test_fac190.py` lines 136 to 155 call
  `verify_diag` with `base` given by hand, so no test runs the command the way a seldon session does.
- Decisive observation: the one variable removed, nothing else changed, and the check passes (`## Checks`, 3b).
- Reach: seldon DIAG-002 carries the same check and fails it the same way if it files in factory.
- Fix: FAC-203 (factory). I did not edit factory's script, list `- none`, or copy task files to where the check looks.

## Checks

Run in this worktree, 2026-12-03, after the commit that holds this file.

1. `sh -c "ls cc_tasks/*DIAG-001_*_RESULT.md"`: passes; prints this file's path.
2. `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`: passes, exit 0.
   The 18 files changed against main are this file and `docs/evidence/diag001/`.
3. `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/coordinator_tick.py verify-diag cc_tasks/2026-12-02_DIAG-001_why_idle_slot_exclusive_keeps_waiting_diagnosed_read_only_RESULT.md --home seldon --root /Users/brock/GitHub/factory`:
   **fails**, exit 1. `0 new task(s): FAIL`, then for each of FAC-201, FAC-202 and FAC-203:
   `FAIL factory: cc_tasks/2026-12-03_FAC-20x_... is listed as filed and is not there (/Users/brock/GitHub/seldon/cc_tasks/2026-12-03_FAC-20x_...)`.
   - 3b, diagnostic only, not the acceptance: the same line behind `env -u SELDON_PRIMARY_CHECKOUT`, exit 0:
     `3 new task(s): OK`, `FAC-201 (900k tokens)`, `FAC-202 (800k tokens)`, `FAC-203 (300k tokens)`.

Spend: 476,299 tokens by `seldon dispatch part-complete --part A` (wall 1,642 s as it counts it), against the 450k estimate: 6 percent over, before this section's last edit and commit.

## Fixes already filed by others

- factory: cc_tasks/2026-12-03_FAC-200_the_ticks_templates_and_filing_sessions_stop_marking_tasks_exclusive_and_touches_names_a_tasks_own_files.md

## Filed

- factory: cc_tasks/2026-12-03_FAC-201_an_idle_slots_wait_ends_when_its_holder_has_launched_a_dispatcher_is_judged_by_its_last_write_and_sleep_is_not_waiting.md
- factory: cc_tasks/2026-12-03_FAC-202_one_waiting_queue_is_one_aged_fact_and_one_diagnosis_and_a_kind_whose_fix_is_open_is_not_diagnosed_again.md
- factory: cc_tasks/2026-12-03_FAC-203_verify_diag_finds_factorys_own_checkout_when_the_diagnosis_runs_in_another_repositorys_worktree.md
