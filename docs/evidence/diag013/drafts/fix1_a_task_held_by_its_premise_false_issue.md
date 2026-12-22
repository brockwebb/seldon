# FAC-530: a task held by its open premise_false Issue is not queue work that could launch, and the tick sends a check-in at its first reading

**Status:** proposed
**Author:** seldon DIAG-013 (the read-only diagnosis of `waiting_queue@factory`), 2026-12-22, its condition 1.
**Repo:** factory. L4: commit on the task branch; the dispatcher merges on green.
**Failure class:** queue_not_moving:queue_not_moving | seen before: 9 (factory:FAC-256, factory:FAC-344, factory:FAC-429, seldon:SEL-247, factory:FAC-452, factory:FAC-465, factory:FAC-469, factory:FAC-470, seldon:SEL-261) | cause: seldon holds a task whose launch premise was false by criterion c13 until a hand resolves the Issue it filed (AD-037-R6 a), and no pass clears that hold; factory's queue reader knows one refusal no pass clears (`queue.cannot_launch_refusals: [above_band]`) and its rule table calls `premise_false` a wait that clears by itself, so FAC-529, held by Issue f0c0d6ed, was read as build work that could launch and its queue was raised and diagnosed (record: factory .git/seldon/events.jsonl events 144a7ec9 and 7aede406 of 2026-12-22T03:58:11Z; scripts/silent_intervals.yaml line 166; scripts/coordinator_tick.yaml lines 299 to 302; seldon docs/evidence/diag013/replay.txt reading 1) | change: removes the cause | sfv: none (a rule table in deterministic code older than the dispatcher's rule it describes; no state of the pipeline was lost, invented or superseded)
**Prior art:** internal: FAC-188 step 4 (which criteria are judgment at the first tick, each on a record), FAC-189 and FAC-205 (a task that cannot launch whatever the queue does is its own fact and not queue work), FAC-446 and the SRE book's Alertmanager rule it cites (inhibit an alert while the fact that explains it is active), seldon QC-002 and SEL-065 (AD-037-R6 a; AD-038-R47), seldon DIAG-013's evidence. Nothing is fetched.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the age watch and the tick's rule table).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: one reason added to the queue's reader in the count and the watch, one criterion moved in the rule table, a replay and a test; FAC-470 (0.2M) and FAC-474 (0.3M) were each one of these.
**Network:** none
**Exclusive:** no
**Touches:** scripts/age_watch.py, scripts/silent_intervals.py, scripts/silent_intervals.yaml, scripts/coordinator_tick.py, scripts/coordinator_tick.yaml, tests/test_a_task_held_by_its_premise_false_issue_is_not_queue_work.py, docs/evidence/premise_false_hold/
**Parts:** A 1.0.
**Premises:**
- premise: the queue's reader still knows one refusal no pass clears | check: grep -qF 'cannot_launch_refusals: [above_band]' scripts/silent_intervals.yaml
- premise: seldon DIAG-013's evidence has reached seldon's main | check: test -f /Users/brock/GitHub/seldon/docs/evidence/diag013/replay.txt | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).

## Observed

At 2026-12-22T04:04:40Z the tick raised factory's queue as `queue_not_moving` (745 s, past its point of 0.19 h) and
filed seldon DIAG-013, est. 450k tokens. One build task was read as waiting: FAC-529. Its dispatcher had refused it
`premise_false` at 03:58:11Z and filed Issue f0c0d6ed, whose text says "the task waits while it is open". FAC-528 had
made FAC-529's one-line change eleven minutes earlier (factory commit ebbeb0d9), so the premise can never hold again.
The same tick read FAC-529 as `stuck|premise_false` and settled it as "a wait or a hold that clears without a change
to the task". It is the tenth fix of this class: nine earlier ones each taught the reader one more reason.

## Cause

seldon reviews a premise once. When it is false it files an Issue, and from the next pass criterion c13 refuses the
task without running the check again, until the Issue leaves `open`, `in_progress` or `blocked`
(seldon `commands/dispatch_stations.py` `premise_holds`). A premise that waits for a date is a different refusal,
`premise_waiting`, since seldon SEL-065. Two places in factory hold the older reading:

- `scripts/silent_intervals.yaml` `queue.cannot_launch_refusals` lists `above_band` only, so `dated_wait` and
  `queue_view` hold nothing off for `premise_false`.
- `scripts/coordinator_tick.yaml` took `premise_false` out of `judgment_criteria` (FAC-188 step 4) on two alarms of
  2026-11-27 to 2026-12-02. One was a dated wait, which seldon no longer refuses as `premise_false`. The other ended
  when a session resolved its Issue.

The record since 2026-10-14 (`premise_false_ends.txt` in seldon `docs/evidence/diag013/`): five tasks were refused
`premise_false` with an Issue. A Desktop thread withdrew or superseded two, a session resolved the Issue of one, one
was the dated wait, and FAC-529 is open. None left the hold with no act.

## Hypothesis

With a task held by an open `premise_false` Issue read as one that cannot launch whatever the queue does, and
`premise_false` a judgment criterion at the first tick that reads its streak:

- the replay at 2026-12-22T04:04:40Z reads no queue episode for factory (today: one, 745 s) and one judgment fact for
  FAC-529, so one check-in is filed and no diagnosis;
- over the 14 days to that moment no other `queue_not_moving` raise changes, in any repository, because no other
  task in the window was held by such an Issue.

Refuted by: a replay in which another raise appears or disappears, in which FAC-529 gets no judgment fact, or in
which a task refused `premise_waiting` is held off or judged differently than today.

## Part A

1. Read seldon `docs/evidence/diag013/evidence.md`, then `replay.txt` and `tools/replay.py` there. Read
   `silent_intervals.dated_wait`, `age_watch.queue_view`, `premise_waits` and `pass_not_candidates`, and the rule
   table's `judgment_criteria` with its comment.
2. Write the test first, `tests/test_a_task_held_by_its_premise_false_issue_is_not_queue_work.py`, and keep the red
   run in `docs/evidence/premise_false_hold/red.txt`. It plants: a task refused `premise_false` with an Issue and
   then refused on c13 by later passes; the same task after a launch; a task refused `premise_waiting` for a date;
   a task whose newest refusal is a whole-pass `environment_in_flight` after a `premise_false` one. It asserts the
   queue reading, the count's row and the tick's fact for each.
3. Read the hold from the dispatcher's own record, not from a rule of factory's: the last pass record's refusal of
   the task with `failed` naming `c13`, and the streak record. The newest refusal event alone is not enough: a
   whole-pass refusal replaces it and says nothing of the premise (FAC-429 found this for a dated wait).
4. Make the count and the live watch read it by one function (F-069 item 2). Name the reason in configuration
   beside `cannot_launch_refusals`; write no reason code into the code.
5. Put `premise_false` in `judgment_criteria` and replace the comment's two-alarm note with the record of step 1.
   The check-in's words name the Issue and what seldon's text asks: correct the premise or the task, or close the
   task when its work is already on main, and resolve the Issue.
6. Replay, read-only, at 2026-12-22T04:04:40Z and over every raise of the 14 days before it. Write
   `docs/evidence/premise_false_hold/replay.md` with predicted beside actual for each line of the hypothesis. If the
   replay refutes it, stop and say so in the RESULT.
7. Run the new test with `tests/test_fac189_queue_not_moving.py`, `tests/test_fac205_queue_replay.py`,
   `tests/test_fac218_live_queue_reads.py`, `tests/test_one_queue_wait_is_one_row.py` and
   `tests/test_premise_wait_at_launch_settled.py`. Commit.
8. The RESULT carries `Document line: <document>, <where>: <the line>` for the line of `docs/architecture.md` or
   `docs/se/*.md` this adds or changes, or `Document line: none, <reason>`.

## After it lands

The number to watch: diagnoses filed for a queue whose only ready work is held by a `premise_false` Issue. Predicted
0; today 1 of 1. It is read from the tick's log (`state/tick_log.jsonl`): a `stuck|premise_false` fact and an
`aged|queue_not_moving` fact of the same repository at one tick. Say in the RESULT where the next such tick is read.

Acceptance:
- `check: test -f docs/evidence/premise_false_hold/replay.md` passes.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_a_task_held_by_its_premise_false_issue_is_not_queue_work.py tests/test_fac189_queue_not_moving.py -q` passes.

## What not to do

- Do not change a point to look, `repeat_count` or any other number.
- Do not close FAC-529 or resolve Issue f0c0d6ed from this task: a check-in does that.
- Do not change seldon. Its hold is its stated rule; this task makes factory read it.
- Do not hold off a task refused `premise_waiting` any differently than today.

## RESULT

`cc_tasks/<this file's full stem>_RESULT.md`, with the `Document line:` line and the `Recall used:` line.
