# RESULT: DIAG-004, why the failure class `kind:refused:dirty_tree` recurs with no cause stated

**What keeps producing this kind.** Two different things, and the register showed only the second.

1. **The refusals themselves have no single cause.** The dispatcher refuses every task while one path in the primary
   checkout is uncommitted and its reconciler does not admit it. Since 2026-12-01 that happened in nine episodes in
   four repositories, and six different writers left the path: the tracked event store written beside a pass (28
   notices), the tick's grants file (10), a task file left staged when two git writers met on the index (8),
   `seldon.yaml` in seldon's primary (8), Finder's `.DS_Store` (2), and a dead supervisor's own launch lines in a
   serial project (squiddy, 2026-12-09: 55 refused passes over 4.6 hours and no notice at all). Six of the nine
   cleared with no hand, five of them within one pass. Three needed a person.
2. **The class "recurs with no cause stated" because of how it is named and read, not because nobody knew the
   causes.** The class holds fix lines and no failure event, and it can never hold one: the watch calls a refused
   task `refused:dirty_tree`, while the register files the same events under `stuck:dirty_tree:<path class>`. The
   lookup of the dispatcher's own reason code hands that empty class to each new filer. The causes of the first
   three writers were on record in seldon since 2026-12-05 (`docs/evidence/sel149/cause.md`); two fix lines stated
   them without the form `(record: ...)`, so the register read "not stated".

**Sure of:** the nine episodes, their dirty paths and how each ended; that four of the six writers have a recorded
cause and a fix (three landed, two open); that the class key matches no event; that all 44 classes a fix's line
started held zero failure events on 2026-12-09; that the ninth episode wrote no `dispatch_stuck` event, so a count
of those events (the first launch's, and factory's lessons) cannot see an episode of its kind.

**Not sure of:** what leaves `seldon.yaml` dirty in seldon's primary (two episodes on 2026-12-07; the record shows
when, not how); whether the landed fixes worked, because 62 evaluated factory passes with no refusal is too few to
say; and whether a serial project stalled behind a dead claim before 2026-12-04, because squiddy's pass log starts
there and such a stall leaves no event.

**The one observation that would settle the rest:** factory's dirty-tree notices over its first 48 hours of passes
that evaluated, counted from the stop's lift at 2026-12-08T23:00Z, by the same code as `fac321-reading`. By
22:50Z on 2026-12-09, 62 such passes had run, with none refused. factory FAC-341 (filed by a check-in after the
first launch) takes that reading.

**This RESULT has had two launches.** The second launch of this task wrote it on 2026-12-09 at 07:13Z; its merge
was blocked by one red timing test in a whole-suite gate. The third launch (22:55Z) carried its three commits over,
re-ran every read, added the ninth episode and corrected three statements. `## What the third launch changed`
below lists them.

**SFV class:** kind:refused:dirty_tree | sfv: none (several writers each leave a path uncommitted at the moment a pass reads the tree: races between two processes and one untracked Finder file, deterministic timing and code causes, the paper's INC-006 boundary; no carried state was lost, drifted or superseded)

**Failure class:** kind:refused:dirty_tree | seen before: 3 (seldon:SEL-153, factory:FAC-321, factory:FAC-330) | cause: the dispatcher refuses every task while one path of the primary checkout is uncommitted and not admitted by its reconciler, and since 2026-12-01 six different writers left one when a pass read the tree, in nine episodes: the tracked event store written between a pass's reconcile and its read, the tick's grants file read between its write and its commit, a task file left staged when two git writers met on the index, seldon.yaml in the pass after a merge that changed it, Finder's .DS_Store, and the launch lines of a dead supervisor that a serial pass never reconciles because it takes the dead claim as in flight (record: seldon docs/evidence/diag004/episodes.txt; seldon docs/evidence/diag004/relaunch/episode_9_squiddy.txt; seldon docs/evidence/sel149/cause.md, The earlier dirty-tree refusals) | change: removes the cause | sfv: none (races between processes and one untracked file, deterministic causes, the paper's INC-006 boundary)

Recall used: seldon:2026-12-05_SEL-153_the_dispatchers_record_commits_wait_for_a_held_index_as_a_filings_commit_does_since_sel149_RESULT, seldon:2026-12-03_DIAG-002_why_queue_not_moving_keeps_waiting_diagnosed_read_only_RESULT

How each changed the approach: SEL-153's RESULT names a third committer it left unrouted ("Open, not built"), which
is the fix filed here as SEL-206. DIAG-002's finding that factory's count rows are not waits until checked is why
each count row was laid beside the commits; two groups of rows name the wrong ender (below). The other six hits
changed nothing.

The failure-class line above is in the form the register reads. Its `change` field is the form's: this diagnosis
changed nothing. Its count is the lookup's before this task filed anything (3); the lookup says 5 since the first
two filings.

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-08_DIAG-004_…_diagnosed_read_only.md`. There were no addenda at
either launch.
**Evidence:** `docs/evidence/diag004/` (scripts in `tools/`, each output beside them, `README.md` first); the third
launch's reads are in `docs/evidence/diag004/relaunch/`.

## What was read

- FAC-146's page and the held `systematic-debugging` claims (factory-kg); phases 1 to 3 were followed.
- factory `state/failure_classes.json` and `scripts/failure_classes.py lookup`; the task files and RESULTs of
  SEL-149, SEL-153, FAC-321 and FAC-330 (filed 2026-12-09T01:23Z, after this task was written).
- Nine event stores, for every `dispatch_stuck` event with criterion `dirty_tree`; the pass logs of seldon, factory
  and critical-thinking-ai with their rotations; factory `state/quiet_window.jsonl` and `docs/evidence/fac315/`.
- `scripts/silent_intervals.py count --days 14` in factory, re-run with its outputs aimed at `/tmp`: 1,988 rows, 74
  with reason `dirty_tree` (65 `task_refused`, 9 `nothing_eligible_work_refused`).
- At the third launch: every repository's pass log under whatever name it has (squiddy's is
  `logs/squiddy_dispatch.log`, ai-readiness-kg's `airkg_dispatch.log`), 13,715 fires since 2026-12-01 in eight
  repositories (`relaunch/pass_log_runs_every_repository.txt`); factory's filing in seldon about squiddy's stall
  (`3ecfeeb6`); `seldon/commands/dispatch.py` and `commands/dispatch_worktree.py` at `8194e7a9`; seldon DIAG-005's
  ADDENDUM 01.

## The episodes, and the "is / is not" table

Every run of dirty-tree refusals since 2026-12-01. E1 to E8 are every dirty-tree notice in the stores
(`episodes.txt`, `stuck_events.txt`), each noticed on its first refused pass (threshold 1), and the pass logs show
the same eight runs with the same 56 notices. E9 is in squiddy's pass log only
(`relaunch/pass_log_runs_every_repository.txt`, `relaunch/episode_9_squiddy.txt`).

| # | Where, when (UTC) | Dirty path | Tasks | Reconciler's reason | How it ended |
|---|---|---|---|---|---|
| E1 | factory, 12-01 10:00 | `seldon_events.jsonl` | 5 | written after this pass reconciled | by itself: the dispatcher's `record:` commit 5 s later |
| E2 | factory, 12-02 01:50 | `bank/grants/2026-12-05.yaml` | 10 | not machine-written governed state | by itself: the tick's own commit `c6199fc9` at 01:49:35Z, 22 s after the pass fired and before the notice was written |
| E3 | factory, 12-02 06:43 | `seldon_events.jsonl` | 11 | written after this pass reconciled | by itself: `record:` commit 9 s later |
| E4 | factory, 12-02 07:36 | `seldon_events.jsonl` | 12 | written after this pass reconciled | by itself: `record:` commit 21 s later |
| E5 | factory, 12-05 04:13 | a registered task file, staged | 8 | a registered task file edited after registration | **by a hand**: Desktop thread FCT-14 committed it (`3afd40a2`) after 653 s and two refused passes |
| E6 | seldon, 12-07 02:59 | `seldon.yaml` | 4 | configuration edited beyond the cadence's `last_instance` | one pass; the next pass (03:04) was clean and no commit of the file lies between |
| E7 | seldon, 12-07 06:27 | `seldon.yaml` | 4 | the same | one pass; the next pass (06:32) was clean, no commit between |
| E8 | critical-thinking-ai, 12-08 17:59 | `.DS_Store`, `docs/.DS_Store` (untracked) | 2 | not machine-written governed state (untracked) | **by a hand**: six passes over 26 min (last 18:25:32Z), then `.git/info/exclude` gained a `.DS_Store` line at 18:26:03Z, as did seldon's, factory's and squiddy's within five seconds (`relaunch/exclude_files.txt`; first read by factory OODA-345, seldon DIAG-005 ADDENDUM 01). No commit records the writer |
| E9 | squiddy, 12-09 14:15 | `seldon_events.jsonl` (two lines the supervisor of SQ-206 wrote after its launch commit) | 3 | none printed: with a claim in flight the pass does not reconcile | **by a hand**: 55 passes over 16,666 s, no notice; factory's check-in blocked the task at 18:54:06Z and redrove it, and the redrive's commit `b1881254` carried the lines |

| | Is | Is not |
|---|---|---|
| Where | the primary checkout of a repository whose dispatcher is passing: factory (5 episodes), seldon (2), critical-thinking-ai (1), squiddy (1) | a worktree; a repository under a stop (factory, 548 of 551 fires in the 48 h after its cut-over evaluated nothing); hazbrief-mcp, ai-readiness-kg, arnold, aacps-ai-policy (9,330 fires since 12-01, no refusal) |
| What is dirty | a file some other process is partway through writing and committing (E1 to E4), a file whose commit failed halfway (E5), a tracked configuration file (E6, E7), an untracked file no rule names (E8), store lines whose committer died (E9) | a file the reconciler admits and commits itself (event lines after the cut-over, task files that are merely untracked, `last_instance`) |
| Clears by itself | when the writer's own commit is already on its way (E1 to E4: 5 to 22 s) or the dirt goes away without a commit (E6, E7) | when the file is staged (E5): the reconciler counts the index as tracked and reads it as edited; when no rule names the file (E8); when a dead claim stops the reconcile (E9). Each of these three lasted until a person acted: 653 s, about 27 min, 4.6 h |
| When | at the instant a pass reads the tree between another process's write and its commit; E6 and E7 only in a pass that promoted a release whose range changed `seldon.yaml` (2 of 8 such passes; 0 of 45 other promotions; 0 of about 5,260 passes with no promotion); E9 from the first pass after the machine restarted under a serial launch | at any fixed time or load; factory's five episodes share no hour. The same restart killed two supervisors in seldon, whose parallel pass blocked both in its first pass (14:16:04Z, 14:16:05Z) and refused nothing |
| Is noticed | E1 to E8: a `dispatch_stuck` event per refused task on the first refused pass | E9: no event of any kind in 55 passes, because `_stuck` writes nothing while a claim is in flight (`dispatch.py` line 2717) and the stuck file stayed `{}`. factory's age watch reads that file |
| Who ended it, by factory's count | the count says "dispatcher (by itself)" for E5 and "a Desktop thread" for E6 and E7 | the commits say the reverse for E5, and show no thread's commit for E6 and E7: the count's ender is wrong for these rows (`README.md`) |

## The conditions

**Condition 1: the tracked event store, written by many processes between a pass's reconcile and its tree read**
(E1, E3, E4; 28 of 56 notices). Record: `docs/evidence/sel149/cause.md` row 1; `stuck_events.txt`. It could have been
caught at AD-040 (2026-12-03), when seldon moved its own store out of its tree and factory's stayed. Fix: FAC-321,
whose cut-over ran 2026-12-06T18:13Z (factory `state/quiet_window.jsonl`). The file is no longer in factory's tree
(`event_store_tracked.txt`), so this writer cannot dirty it again there; that is the confirmation, and it is
structural. The 48-hour reading FAC-321 built is **not** a confirmation: of 551 fires in its "after" window, 548
printed `dispatch is stop_file; nothing evaluated` (`factory_passes_that_evaluated.txt`), so its zero notices was
read from three passes. Six repositories still track their store (squiddy, hazbrief-mcp, ai-readiness-kg,
icsp_notebook, aacps-ai-policy, critical-thinking-ai; `relaunch/stores_still_tracked_and_open_cut_over_tasks.txt`);
squiddy has four such notices on record, the last on 2026-11-05, and E9's dirty path was that file. No open task in
any repository names their cut-over: factory's filing `000205ed` ("the event store cut-over in every repository")
was completed on 2026-12-06 at 17:52:56Z, the second FAC-321 completed, with factory's store the only one moved.
Decisive observation: any dirty-tree notice naming `seldon_events.jsonl` in a repository whose store is sealed
refutes it.

**Condition 2: the tick's grants file read between its write and its commit** (E2; 10 notices). Record:
`cause.md` row 2; factory commit `c6199fc9`. It could have been caught when the operator-move step was put under
seldon's locks (FAC-67 N4) and the bank step was not. Fix: FAC-330, merged 2026-12-09 at 15:28Z. Decisive
observation: FAC-330's own test, which holds the lock probe across write and commit.

**Condition 3: two git writers on one index leave a file staged** (E5; 8 notices). Record: `cause.md`, reproduced
in SEL-149 and SEL-153. Fixes: SEL-149 (merged 2026-12-05 20:21Z) and SEL-153 (merged 2026-12-06 08:06Z). Between
those merges and the operator's stop factory ran 41 and 16 evaluated passes with no refusal, and 62 more from the
lift to 22:50Z on 2026-12-09: too few to call it closed. One committer on the primary is still unrouted,
`commands/dispatch_worktree.py` `commit_paths_on_main` (SEL-153's RESULT, "Open, not built"); it has no unstage, so
a commit that meets the lock after its add leaves the staged state again. Decisive observation: SEL-206's planted
test on the base code.

**Condition 4: `seldon.yaml` differs from HEAD in seldon's primary in the pass after a merge that changed it** (E6,
E7; 8 notices). Record: `seldon_promotions_and_seldon_yaml.txt`; seldon's pass log lines 7547 to 7553 and 7777 to
7786 of `logs/dispatch/seldon_dispatch.20261208T102953Z.log`. The mechanism is not on record: the reconciler says
the file differs beyond `last_instance` and does not keep the difference. Decisive observation: the diff of
`seldon.yaml` against HEAD at the moment the reconciler prints `NOT committed`. This and condition 5 are the class
`kind:stuck:dirty_tree:other`, which seldon DIAG-005 holds; nothing is filed for them here. DIAG-005 is not done: at
23:04Z on 2026-12-09 it was `accepted` again after a launch that ended `session_failed`
(`relaunch/states_of_the_fixes_and_lookup.txt`).

**Condition 5: an untracked file no rule names** (E8; `.DS_Store`). Record: critical-thinking-ai's pass log lines
14669 to 14714; `relaunch/exclude_files.txt`. What ended it is a line in four repositories' `.git/info/exclude`,
which no commit carries and a fresh clone does not have. Left to DIAG-005, whose ADDENDUM 01 asks for the durable
form.

**Condition 7: a serial project's pass takes a dead supervisor's claim as in flight, so it never reconciles and
never says so** (E9; 55 refused passes, 3 tasks, 16,666 s, no notice). Record: `relaunch/episode_9_squiddy.txt`;
`seldon/commands/dispatch.py` at `8194e7a9`.

- Lines 2165 to 2174: only a project with a coordination lane reaches `_reap_stale`. squiddy has none and
  `max_parallel: 1`, so `claim` is whatever task the graph holds `in_progress` under a `dispatcher:` claim. Nothing
  asks whether the claim's process is alive.
- Line 2181: the reconcile runs only when `claim is None`. The supervisor's last two store lines (14998 and 14999,
  written 6 s and 18 s after the launch's record commit `66354f12`) were therefore never committed, and the tree
  read dirty in every pass.
- `core/dispatch.py` `first_refusal_reason` names c7 for a row that also failed c6, so each pass printed
  `dirty_tree: c2,c6,c7`. The dirt was the effect; the dead claim was the cause.
- Line 2717: `_stuck` returns before counting while a claim is in flight, so the streak was recorded nowhere.

It is general. Seven repositories have a serial pass with no lane (`relaunch/dead_holders.txt`); six supervisors
have died under a task on record, five in seldon and factory, where the pass ended each itself, and one in a serial
project, which took a person. It could have been caught at SEL-054 (2026-11-27), which gave a lane task's dead
supervisor the worktree task's block and left the in-place claim as it was. Fix: SEL-211, filed here. Decisive
observation: SEL-211's planted test on the base code (a dead claim, a serial project, one pass), with its
prediction written in the task. It has not been run; the cause above rests on the record and the code as read.

**Condition 6: the class's name matches no failure, and the lookup gives that name to every filer.** This is what
the tick's trigger saw. Record: `fix_lines_and_lookups.txt`, `line_started_classes.txt`.

- factory `scripts/age_watch.py` line 160 names a refused task `refused:<criterion>`; `scripts/lessons.py`
  `classify_log` names the same events `stuck:dirty_tree:<path class>`. The register's 140 events are in eight
  classes of the second form or in none: 37 are `event_log`, a kind the lessons accept as a wait by design, which
  forms no class.
- `failure_classes.py lookup dirty_tree` answers `kind:refused:dirty_tree`, 0 instances, because line 1258 matches a
  key ending `:dirty_tree`. SEL-153, FAC-321 and FAC-330 each copied it. SEL-149's own line does not parse and is
  not counted at all.
- SEL-153's and FAC-321's lines state a cause and "removes the cause". Neither has `(record: ...)`, so both read
  `cause_stated: false`, and the second such fix fired trigger 2.
- It is general: 44 classes were started by a fix's line, and all 44 hold 0 failure events.

It could have been caught at FAC-246, which linked bare keys to the `stuck:` form and left `refused:` out on
purpose. Decisive observation: FAC-339's replay, with its prediction written in the task.

## Hypotheses, one at a time

| Hypothesis | Decisive observation | Reading |
|---|---|---|
| H1: the class key is carried by no failure event | look up every name a dirty-tree refusal has | confirmed: only the line-started class answers to `dirty_tree`; `kind:stuck:dirty_tree` and `:event_log` hold nothing |
| H2: the causes were on record before the trigger fired | read the record the first fix cites | confirmed: `cause.md`, 2026-12-05, three causes with their lines |
| H3: the refusals are one cause | group the events by dirty path and writer | refuted: five writers, eight episodes |
| H4: FAC-321's reading shows the store's refusals ended | count the passes that evaluated in its window | refuted as evidence (3 of 551); the tracked file's absence shows it instead |
| H5: a release promotion dirties `seldon.yaml` | every promotion beside the range's change to the file | not settled: 2 of 8 promotions whose range changed it, 0 of 45 others |
| H6: every dirty-tree refusal is noticed, so the stuck events are the whole record | every pass log, under its own name, beside the events | refuted: squiddy's 55 passes of 2026-12-09 have no event; the eight earlier runs match their 56 events exactly |
| H7: E9 lasted because the serial pass has no liveness check on a claim | the same restart in a repository whose pass has the check | confirmed by the record and the code: seldon blocked SEL-204 and SEL-205 `holder_gone` in one pass; squiddy's pass never reached `_reap_stale`. Not yet reproduced (SEL-211 step 1) |

## The fix recommended for each condition

- Condition 1: for factory, none new; FAC-321 landed. For the six repositories that still track their store, the
  cut-over seldon built (SEL-096, SEL-103), run in each. **Not filed here**: this task may file three and has. Its
  cost while it waits is one refused pass per episode once SEL-211 lands (E1, E3 and E4 cleared in 5 to 21 s); and
  a sealed store alone would not have ended E9, only renamed it, since the dead claim would still have held the
  queue as `claim_in_flight` with no dirt to print. Nothing owns it: the filing that asked for it is closed.
- Condition 2: FAC-330, filed by a check-in and merged.
- Condition 3: SEL-206, filed in seldon: `commit_paths_on_main` waits for a held index and unstages on failure.
- Conditions 4 and 5: left to seldon DIAG-005, which holds their class.
- Condition 6: FAC-339, filed in factory: a fix line keyed as the watch names a refusal is counted in the class that
  holds its events, the lookup of a reason code answers with those classes, and a cause stated without a record is
  listed for correction.
- Condition 7: SEL-211, filed in seldon: a serial pass ends a claim whose supervisor is gone through the finish
  `_reap_stale` already gives a worktree task and a lane task, with liveness decided by the flock where one is held.
  It answers factory's filing `3ecfeeb6`.
- The reading the first launch asked a check-in for (FAC-321's "dirty-tree notices 0" was taken while the dispatcher
  was stopped) is now factory FAC-341.

## Fixes already filed by others

- factory: cc_tasks/2026-12-09_FAC-330_the_tick_writes_and_commits_the_grants_and_its_own_for_operator_items.md
- factory: cc_tasks/2026-12-09_FAC-341_the_event_store_cut_over_is_judged_on_48_hours_of_passes_that_evaluated_and_claude_md_says_it_ran.md

## Filed

- seldon: cc_tasks/2026-12-09_SEL-206_the_gate_evidence_commit_on_the_primary_waits_for_a_held_index_as_the.md
- factory: cc_tasks/2026-12-09_FAC-339_a_refusal_s_fix_line_is_counted_in_the_class_its_failure_events_are_in.md
- seldon: cc_tasks/2026-12-09_SEL-211_a_serial_project_s_pass_blocks_a_claim_whose_supervisor_is_gone_as_the.md

## About the three filed

Each was linted in memory with factory's `touches_lint.findings` and `failure_classes.parse_line` before filing (no
findings; each line parses with a record). SEL-206 was drafted as SEL-205 and renumbered at registration (task
`4c10239a`, estimate 0.3M). FAC-339 is task `7540b7cb` (estimate 0.4M); its library look timed out at 60 s and
registration went on. SEL-211 is task `6289801f` (estimate 0.6M, filed by the third launch at 23:07:58Z; its registration recorded the filing it answers). All are
under the per-task ceiling of 1.8M. Each carries a prediction, what would refute it, and the number to read
afterwards. All three take this class's key, because the lookup of `dirty_tree` still answers with it: that is the
loop condition 6 describes, and FAC-339 is what ends it. SEL-206, FAC-339 and SEL-211 were all `proposed` when this
was written.

## What the third launch changed

The second launch's RESULT was complete and its checks passed; its merge gate (the whole suite, 55 minutes) had one
red test of 5,698, `tests/test_sel098_kept_hold.py::test_a_merge_meeting_a_held_path_waits_then_proceeds_and_records_the_lapse`,
a timing test this branch does not touch. The third launch carried that launch's three commits onto its own branch
and read the record again 16 hours later. What differs from the second launch's text:

- **Added:** episode E9, condition 7, hypotheses H6 and H7, the "Is noticed" row, and SEL-211.
- **Corrected:** the second launch said the six repositories that still track their store were "the open part of
  factory's filing `000205ed`". That filing was completed on 2026-12-06; no open task holds them.
- **Corrected:** the second launch said seven of eight episodes cleared with no hand. E8 was ended by a hand (the
  exclude lines), so it was six of eight, and is six of nine.
- **Corrected, in the evidence:** `tools/passlog.py` read only `logs/seldon_dispatch.log`, so its "squiddy: 0" would
  have been a file not read. `relaunch/tools/passlog2.py` reads every pass log by its own name.
- **Changed by time:** FAC-330 merged; FAC-341 filed; factory's evaluated passes since the lift went from 16 to 62,
  still with no refusal; the register now shows a cause for this class, read from FAC-330's line, which is one of
  the six writers.
- **Unchanged on re-reading:** the 140 `dispatch_stuck` events with criterion `dirty_tree`, the eight episodes
  built from them, and the lookup's zero instances for this class.

## Checks

Run again by the third launch on 2026-12-09 at 23:14Z from its worktree, with the evidence committed and this file
written:

- `sh -c "ls cc_tasks/*DIAG-004_*_RESULT.md"`: exit 0.
- `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
  exit 0. The branch changes only `docs/evidence/diag004/` and this file.
- `coordinator_tick.py verify-diag … --home seldon --root /Users/brock/GitHub/factory`: exit 0, "3 new task(s): OK"
  (SEL-206 at 300k, FAC-339 at 400k, SEL-211 at 600k; FAC-330 and FAC-341 "filed by another session: not counted"),
  and "1 cc_tasks/ file(s) changed: OK" (this file).

No test suite was run: the branch holds no code. SEL-211's planted test is the reproduction of condition 7 and is
that task's first step, not this one's.

## Spend

Second launch: 282,228 tokens at Part A's `part_complete` record (wall 1,209 s) against an estimate of 450k: 63
percent. Third launch: 240,219 tokens at its `part_complete` record (wall 1,072 s): 53 percent. The first launch
ended `session_failed` after 200,305 tokens with no RESULT. The three together are 722,752 tokens, 1.6 times the
estimate; the third was spent because a red test this branch does not touch blocked the second's merge.
