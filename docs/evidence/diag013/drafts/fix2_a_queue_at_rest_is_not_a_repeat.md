# FAC-531: a queue at rest on dated waits is not an idle slot in the count, so new work filed by a thread is not counted as a repeat that had to be raised

**Status:** proposed
**Author:** seldon DIAG-013 (the read-only diagnosis of `waiting_queue@factory`), 2026-12-22, its condition 2.
**Repo:** factory. L4: commit on the task branch; the dispatcher merges on green.
**Failure class:** premise_waiting | seen before: 3 (factory:FAC-422, factory:FAC-422R, factory:FAC-446) | cause: FAC-446 took a queue at rest (every task the dispatcher could choose waits for a date, and no build is ready) out of the live watch's idle episodes, but the count still writes it as an `idle_slot_with_candidates` row (`silent_intervals.pass_kinds`), and the watch's history takes each such row that ended at a thread's next filing as a repeat a person had to raise (`age_watch` `repeat_spans`), so ten such rows made the first real raise of factory's queue since 2026-12-18 the 11th of its kind and filed a diagnosis (record: seldon docs/evidence/diag013/family_events.txt; docs/evidence/diag013/idle_rows.txt; docs/evidence/diag013/replay.txt reading 2; scripts/silent_intervals.py lines 2091 to 2115; scripts/age_watch.py lines 345 to 354) | change: removes the cause | sfv: none (a counting rule in deterministic code that the live watch's rule had already left behind)
**Prior art:** internal: FAC-446 (DIAG-028 condition 1; F-069 item 1 as amended) and the SRE book's Alertmanager rule it cites, F-069 item 2 (the count and the live watch read one thing by one reader), FAC-470 (the count reads a dated wait as the watch does), FAC-474 (a repeat count that added up unrelated events), F-063 item 3. Nothing is fetched.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the silent-interval count and the age watch).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: one rule carried from the watch to the count, a replay over 14 days of rows and a test; FAC-470 (0.2M) and FAC-474 (0.3M) were each one of these.
**Network:** none
**Exclusive:** no
**Touches:** scripts/silent_intervals.py, scripts/age_watch.py, tests/test_a_queue_at_rest_is_not_an_idle_slot_in_the_count.py, docs/evidence/queue_at_rest_in_the_count/
**Parts:** A 1.0.
**Premises:**
- premise: the live watch takes a queue at rest out of its idle episodes | check: grep -q "def dated_waits_at_rest" scripts/age_watch.py
- premise: seldon DIAG-013's evidence has reached seldon's main | check: test -f /Users/brock/GitHub/seldon/docs/evidence/diag013/idle_rows.txt | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).

## Observed

The raise that filed seldon DIAG-013 said: "it is the 11th of its kind in 14 days that a person, a Desktop thread or
this watch had to raise, counted from 2026-12-18T06:14:43Z". The watch had raised none of the ten earlier events. All
ten are rows of the count, `idle_slot_with_candidates` with reason `premise_waiting`, in which factory's only waiting
tasks were FAC-415, FAC-489 and FAC-497, each waiting for a date. Each row says it held up "0 candidate(s)". Each
ended when a Desktop thread filed new work and the dispatcher launched it, which the count records as "ended by a
Desktop thread". Since the last fix closed there are 25 such rows in factory: 12 ended by a Desktop thread (53.3 h),
7 by the tick, 4 by the dispatcher, 1 by a task session, 1 open (`idle_rows.txt`).

FAC-489 waits until 2026-12-30 and FAC-497 until 2026-12-27. Until then every filing by a thread adds one repeat,
so every raise of factory's queue files a diagnosis, whatever its cause.

## Cause

seldon prints "nothing launched: every eligible task has a false premise" for a pass whose tasks all wait for a
date, and the count classes the pass `premise_waiting` and its run as an idle slot with candidates. FAC-446 taught
the live watch that this is a queue at rest (`age_watch.dated_waits_at_rest`). The count was not taught, and the
history the watch counts repeats from is made of the count's rows.

## Hypothesis

With a run of passes that is a queue at rest by FAC-446's own rule not written as an `idle_slot_with_candidates` row:

- of factory's 25 such rows since 2026-12-18T06:14:43Z, 25 are not written, and the watch's history holds 0 spans of
  `idle_slot:premise_waiting` for factory from that time (today 10, and 12 at its next recompute);
- the replay of the raise of 2026-12-22T04:04:40Z counts 0 earlier events (today 10), so it is the 1st and no
  diagnosis is filed; the raise itself and its check-in stay;
- a run in which a build task was ready beside a dated wait keeps its row: the stall of 2026-12-02 (FAC-173 waiting
  while FAC-182 was ready; DIAG-004) is still a row when the count is run over that day;
- the count's headline loses those rows' hours and no other row changes.

Refuted by: a replay in which a run with ready build work loses its row, in which a row of another reason or
another kind changes, or in which the 04:04:40Z raise still counts an earlier event.

## Part A

1. Read seldon `docs/evidence/diag013/evidence.md`, `idle_rows.txt`, `family_events.txt` and `replay.txt`. Read
   `age_watch.dated_waits_at_rest` and its test, `silent_intervals.pass_kinds` and `idle_runs`, and how the watch's
   history is built from the count's rows (`repeat_spans`).
2. Write the test first, `tests/test_a_queue_at_rest_is_not_an_idle_slot_in_the_count.py`, and keep the red run in
   `docs/evidence/queue_at_rest_in_the_count/red.txt`. It plants: a run of `premise_waiting` passes whose only tasks
   wait for a later date, ended by a new task's launch; the same run with a build task ready beside the dated wait;
   a run whose date passes midway. It asserts the count's rows and the watch's repeat count for each.
3. Make the count decide "at rest" by the function the live watch uses, called and not copied (F-069 item 2). The
   count reads the queue at each pass of the run from the event store, as its `queue_not_moving` rows already do.
   A run that is at rest for part of its time keeps a row for the rest.
4. Replay, read-only: run the count over the 14 days to 2026-12-22T04:04:40Z before and after, and the raise of
   that moment as `tools/replay.py` in seldon `docs/evidence/diag013/` does. Write
   `docs/evidence/queue_at_rest_in_the_count/replay.md` with predicted beside actual for each line of the
   hypothesis, and the rows that changed. If the replay refutes it, stop and say so in the RESULT.
5. Run the new test with `tests/test_fac158_silent_intervals.py`, `tests/test_fac202_one_queue_one_diagnosis.py`,
   `tests/test_one_queue_wait_is_one_row.py` and FAC-446's test,
   `tests/test_a_dated_wait_is_not_an_idle_slot_and_a_task_behind_one_is_raised.py`. Commit.
6. The RESULT carries `Document line: <document>, <where>: <the line>` for the line of `docs/architecture.md` or
   `docs/se/*.md` this adds or changes, or `Document line: none, <reason>`.

## After it lands

The number to watch: spans of `idle_slot:premise_waiting` in `state/age_watch.json` `repeat_spans` for a repository
whose waiting tasks all wait for a date. Predicted 0 at the first recompute after the merge; 10 for factory today.
Say in the RESULT what the first recompute after the merge holds.

Acceptance:
- `check: test -f docs/evidence/queue_at_rest_in_the_count/replay.md` passes.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_a_queue_at_rest_is_not_an_idle_slot_in_the_count.py tests/test_fac158_silent_intervals.py -q` passes.

## What not to do

- Do not change `repeat_count`, `repeat_window_days` or any other number.
- Do not drop a row in which a build task was ready to launch.
- Do not change who the count says ended a row; this task changes which rows exist.
- Do not hold or drop a raise.

## RESULT

`cc_tasks/<this file's full stem>_RESULT.md`, with the `Document line:` line and the `Recall used:` line.
