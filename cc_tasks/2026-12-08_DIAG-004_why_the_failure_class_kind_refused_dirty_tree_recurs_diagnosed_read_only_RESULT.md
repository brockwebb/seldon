# RESULT: DIAG-004, why the failure class `kind:refused:dirty_tree` recurs with no cause stated

**What keeps producing this kind.** Two different things, and the register showed only the second.

1. **The refusals themselves have no single cause.** The dispatcher refuses every task while one path in the primary
   checkout is uncommitted and its reconciler does not admit it. Since 2026-12-01 that happened in eight episodes (56
   notices, three repositories), and five different writers left the path: the tracked event store (28 notices), the
   tick's grants file (10), a task file left staged when two git writers met on the index (8), `seldon.yaml` in
   seldon's primary (8), and Finder's `.DS_Store` (2). Seven of the eight cleared with no hand, most within one pass.
   One needed a person.
2. **The class "recurs with no cause stated" because of how it is named and read, not because nobody knew the
   causes.** The class holds three fix lines and no failure event, and it can never hold one: the watch calls a
   refused task `refused:dirty_tree`, while the register files the same events under `stuck:dirty_tree:<path class>`.
   The lookup of the dispatcher's own reason code hands that empty class to each new filer. The causes of the first
   three writers were on record in seldon since 2026-12-05 (`docs/evidence/sel149/cause.md`); two fix lines stated
   them without the form `(record: ...)`, so the register read "not stated".

**Sure of:** the eight episodes, their dirty paths and how each ended; that the first three writers' causes are
recorded and each has a fix (two landed, one open); that the class key matches no event; that all 44 classes a fix's
line started hold zero failure events.

**Not sure of:** what leaves `seldon.yaml` dirty in seldon's primary (two episodes on 2026-12-07; the record shows
when, not how); and whether the landed fixes worked, because the reading that says so was taken while factory's
dispatcher evaluated nothing.

**The one observation that would settle the rest:** factory's dirty-tree notices over its first 48 hours of passes
that evaluated, counted from the stop's lift at 2026-12-08T23:00Z, by the same code as `fac321-reading`. Sixteen such
passes had run by 06:53Z on 2026-12-09, with none refused.

**SFV class:** kind:refused:dirty_tree | sfv: none (several writers each leave a path uncommitted at the moment a pass reads the tree: races between two processes and one untracked Finder file, deterministic timing and code causes, the paper's INC-006 boundary; no carried state was lost, drifted or superseded)

**Failure class:** kind:refused:dirty_tree | seen before: 3 (seldon:SEL-153, factory:FAC-321, factory:FAC-330) | cause: the dispatcher refuses every task while one path of the primary checkout is uncommitted and not admitted by its reconciler, and since 2026-12-01 five different writers left one at the moment a pass read the tree, in eight episodes of 56 notices: the tracked event store written between a pass's reconcile and its read, the tick's grants file read between its write and its commit, a task file left staged when two git writers met on the index, seldon.yaml in the pass after a merge that changed it, and Finder's .DS_Store (record: seldon docs/evidence/diag004/episodes.txt; seldon docs/evidence/sel149/cause.md, The earlier dirty-tree refusals) | change: removes the cause | sfv: none (races between processes and one untracked file, deterministic causes, the paper's INC-006 boundary)

Recall used: seldon:2026-12-05_SEL-153_the_dispatchers_record_commits_wait_for_a_held_index_as_a_filings_commit_does_since_sel149_RESULT, seldon:2026-12-03_DIAG-002_why_queue_not_moving_keeps_waiting_diagnosed_read_only_RESULT

How each changed the approach: SEL-153's RESULT names a third committer it left unrouted ("Open, not built"), which
is the fix filed here as SEL-206. DIAG-002's finding that factory's count rows are not waits until checked is why
each count row was laid beside the commits; two groups of rows name the wrong ender (below).

The failure-class line above is in the form the register reads. Its `change` field is the form's: this diagnosis
changed nothing. Its count is the lookup's before this session filed (3).

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-08_DIAG-004_…_diagnosed_read_only.md`. There were no addenda.
**Evidence:** `docs/evidence/diag004/` (scripts in `tools/`, each output beside them, `README.md` first).

## What was read

- FAC-146's page and the held `systematic-debugging` claims (factory-kg); phases 1 to 3 were followed.
- factory `state/failure_classes.json` and `scripts/failure_classes.py lookup`; the task files and RESULTs of
  SEL-149, SEL-153, FAC-321 and FAC-330 (filed 2026-12-09T01:23Z, after this task was written).
- Nine event stores, for every `dispatch_stuck` event with criterion `dirty_tree`; the pass logs of seldon, factory
  and critical-thinking-ai with their rotations; factory `state/quiet_window.jsonl` and `docs/evidence/fac315/`.
- `scripts/silent_intervals.py count --days 14` in factory, re-run with its outputs aimed at `/tmp`: 1,988 rows, 74
  with reason `dirty_tree` (65 `task_refused`, 9 `nothing_eligible_work_refused`).

## The episodes, and the "is / is not" table

Every dirty-tree notice since 2026-12-01 (`episodes.txt`, `stuck_events.txt`). All were noticed on the first refused
pass (threshold 1).

| # | Where, when (UTC) | Dirty path | Tasks | Reconciler's reason | How it ended |
|---|---|---|---|---|---|
| E1 | factory, 12-01 10:00 | `seldon_events.jsonl` | 5 | written after this pass reconciled | by itself: the dispatcher's `record:` commit 5 s later |
| E2 | factory, 12-02 01:50 | `bank/grants/2026-12-05.yaml` | 10 | not machine-written governed state | by itself: the tick's own commit `c6199fc9` at 01:49:35Z, 22 s after the pass fired and before the notice was written |
| E3 | factory, 12-02 06:43 | `seldon_events.jsonl` | 11 | written after this pass reconciled | by itself: `record:` commit 9 s later |
| E4 | factory, 12-02 07:36 | `seldon_events.jsonl` | 12 | written after this pass reconciled | by itself: `record:` commit 21 s later |
| E5 | factory, 12-05 04:13 | a registered task file, staged | 8 | a registered task file edited after registration | **by a hand**: Desktop thread FCT-14 committed it (`3afd40a2`) after 653 s and two refused passes |
| E6 | seldon, 12-07 02:59 | `seldon.yaml` | 4 | configuration edited beyond the cadence's `last_instance` | one pass; the next pass (03:04) was clean and no commit of the file lies between |
| E7 | seldon, 12-07 06:27 | `seldon.yaml` | 4 | the same | one pass; the next pass (06:32) was clean, no commit between |
| E8 | critical-thinking-ai, 12-08 17:59 | `.DS_Store`, `docs/.DS_Store` (untracked) | 2 | not machine-written governed state (untracked) | six passes over 32 min; the paths are now in `.git/info/exclude`; who added that line was not read here |

| | Is | Is not |
|---|---|---|
| Where | the primary checkout of a repository whose dispatcher is passing: factory (5 episodes), seldon (2), critical-thinking-ai (1) | a worktree; a repository under a stop (factory, 548 of 551 fires in the 48 h after its cut-over evaluated nothing) |
| What is dirty | a file some other process is partway through writing and committing (E1 to E4), a file whose commit failed halfway (E5), a tracked configuration file (E6, E7), an untracked file no rule names (E8) | a file the reconciler admits and commits itself (event lines after the cut-over, task files that are merely untracked, `last_instance`) |
| Clears by itself | when the writer's own commit is already on its way (E1 to E4: 5 to 22 s) or the dirt goes away without a commit (E6, E7) | when the file is staged (E5): the reconciler counts the index as tracked and reads it as edited, so only a commit by a person ends it |
| When | at the instant a pass reads the tree between another process's write and its commit; E6 and E7 only in a pass that promoted a release whose range changed `seldon.yaml` (2 of 8 such passes; 0 of 45 other promotions; 0 of about 5,260 passes with no promotion) | at any fixed time or load; factory's five episodes share no hour |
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
icsp_notebook, aacps-ai-policy, critical-thinking-ai); squiddy has four such notices on record, the last on
2026-11-05. Decisive observation: any dirty-tree notice naming `seldon_events.jsonl` in a repository whose store is
sealed refutes it.

**Condition 2: the tick's grants file read between its write and its commit** (E2; 10 notices). Record:
`cause.md` row 2; factory commit `c6199fc9`. It could have been caught when the operator-move step was put under
seldon's locks (FAC-67 N4) and the bank step was not. Fix: FAC-330, open. Decisive observation: FAC-330's own test,
which holds the lock probe across write and commit.

**Condition 3: two git writers on one index leave a file staged** (E5; 8 notices, the only episode a hand ended).
Record: `cause.md`, reproduced in SEL-149 and SEL-153. Fixes: SEL-149 (merged 2026-12-05 20:21Z) and SEL-153 (merged
2026-12-06 08:06Z). Between those merges and the operator's stop factory ran 41 and 16 evaluated passes with no
refusal, and 16 more since the lift: too few to call it closed. One committer on the primary is still unrouted,
`commands/dispatch_worktree.py` `commit_paths_on_main` (SEL-153's RESULT, "Open, not built"); it has no unstage, so
a commit that meets the lock after its add leaves the staged state again. Decisive observation: SEL-206's planted
test on the base code.

**Condition 4: `seldon.yaml` differs from HEAD in seldon's primary in the pass after a merge that changed it** (E6,
E7; 8 notices). Record: `seldon_promotions_and_seldon_yaml.txt`; seldon's pass log lines 7547 to 7553 and 7777 to
7786 of `logs/dispatch/seldon_dispatch.20261208T102953Z.log`. The mechanism is not on record: the reconciler says
the file differs beyond `last_instance` and does not keep the difference. Decisive observation: the diff of
`seldon.yaml` against HEAD at the moment the reconciler prints `NOT committed`. This and condition 5 are the class
`kind:stuck:dirty_tree:other`, which seldon DIAG-005 is diagnosing now; nothing is filed for them here.

**Condition 5: an untracked file no rule names** (E8; `.DS_Store`). Record: critical-thinking-ai's pass log lines
14669 to 14714. Left to DIAG-005 for the same reason.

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

## The fix recommended for each condition

- Condition 1: none new. FAC-321 landed for factory. The six repositories that still track their store are the open
  part of factory's filing `000205ed` (the cut-over in every repository), which is factory's to schedule.
- Condition 2: FAC-330, already filed by a check-in.
- Condition 3: SEL-206, filed in seldon: `commit_paths_on_main` waits for a held index and unstages on failure.
- Conditions 4 and 5: left to seldon DIAG-005, in flight on their class.
- Condition 6: FAC-339, filed in factory: a fix line keyed as the watch names a refusal is counted in the class that
  holds its events, the lookup of a reason code answers with those classes, and a cause stated without a record is
  listed for correction.
- One reading for a check-in, not filed: FAC-321's `after_48h.txt` says "dirty-tree notices 0" over a window in
  which the dispatcher was stopped. The same code run over 2026-12-08T23:00Z to 2026-12-10T23:00Z is the reading it
  meant to take.

## Fixes already filed by others

- factory: cc_tasks/2026-12-09_FAC-330_the_tick_writes_and_commits_the_grants_and_its_own_for_operator_items.md

## Filed

- seldon: cc_tasks/2026-12-09_SEL-206_the_gate_evidence_commit_on_the_primary_waits_for_a_held_index_as_the.md
- factory: cc_tasks/2026-12-09_FAC-339_a_refusal_s_fix_line_is_counted_in_the_class_its_failure_events_are_in.md

## About the two filed

Both were linted in memory with factory's `touches_lint.findings` and `failure_classes.parse_line` before filing (no
findings; both lines parse with a record). SEL-206 was drafted as SEL-205 and renumbered at registration (task
`4c10239a`, estimate 0.3M). FAC-339 is task `7540b7cb` (estimate 0.4M); its library look timed out at 60 s and
registration went on. Both are under the per-task ceiling of 1.8M. Each carries a prediction, what would refute it,
and the number to read afterwards. Both take this class's key, so the class now shows five fixes: that is the loop
condition 6 describes, and FAC-339 is what ends it.

## Checks

Run 2026-12-09 from the task's worktree, with the evidence committed and this file written:

- `sh -c "ls cc_tasks/*DIAG-004_*_RESULT.md"`: exit 0.
- `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
  exit 0. The branch changes only `docs/evidence/diag004/` and this file.
- `coordinator_tick.py verify-diag … --home seldon --root /Users/brock/GitHub/factory`: "2 new task(s): OK" (SEL-206
  at 300k, FAC-339 at 400k; FAC-330 "filed by another session: not counted"), and "0 cc_tasks/ file(s) changed: OK".

No test suite was run: the branch holds no code.

## Spend

282,228 tokens at Part A's `part_complete` record (wall 1,209 s) against an estimate of 450k: 63 percent.
