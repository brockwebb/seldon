# AD-034 ADDENDUM 35: the scheduled run on main comes due by the reach table's age, and holds new launches once the table is stale

**Date:** 2026-12-09. **Status:** Accepted. Decided in the task that builds it, SEL-208 (`cbbc822a`,
`cc_tasks/2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight.md`),
whose step 4 says "one AD-034 addendum amending R38". The operator may override it afterwards.
**Amends:** AD-034-R38 (ADDENDUM 13, as amended by ADDENDA 15 and 33), as to when the scheduled run is due and what
the pass does while a due run waits for sessions in flight.
**Reads, does not amend:** AD-034-R32 as amended by ADDENDUM 32 (a table older than `max_age_s` makes the plan full;
unchanged); AD-034-R39 (the closure on a red scheduled run); ADDENDUM 34 (the budgeted gate, We = `full_overdue_s`).
**Code:** `seldon/core/gate_plan.py` (`reach_age`, `table_age_due`, `scheduled_hold`);
`seldon/commands/dispatch_gate.py` (`maybe_run` asks both rules; `launch_hold`); `seldon/commands/dispatch.py`
(`_scheduled_hold_gate` in `_launch_gates`, which both passes read; `status` shows the table's age).
**Tests:** `tests/test_sel208_the_scheduled_run_comes_due_by_the_tables_age.py`. **Evidence:** `docs/evidence/sel208/`.

## 1. Why (DIAG-008)

From 2026-12-09T03:06Z every seldon merge gate ran the whole suite: nine gates in nine hours, 5,667 to 5,712 tests,
35.6 to 68.2 minutes each, four red on timing tests. Each plan says `coverage_map_stale: state/reach_table.json.gz was
recorded on 38a53fb045, <173,145 to 199,562> s before the fork ...; max_age_s is 172800`. DIAG-008
(`docs/evidence/diag008/README.md` on the DIAG-008 branch) read the cause as two clocks with different anchors:

- the table's age (`gate_reach.load`) runs from the commit time of the commit it was recorded on, and only a
  scheduled run on main that passes re-records it (ADDENDUM 33);
- R38's schedule (`gate_plan.scheduled_due`) runs from the newest scheduled run OR the newest passing full gate at any
  call site, so a task's own whole-suite merge gate resets it, and that gate re-records nothing. In the table's life
  the anchor was moved by SEL-175's, SEL-172's and SEL-186's whole-suite gates and never stood 24 hours (the longest
  21.99 h). The table went stale three hours before the run would have come due, and then every whole gate that
  passed moved the anchor again;
- and the pass asked whether the run is due only with no session in flight, while nothing in the launch path read the
  schedule: on 2026-12-09, 0 of 75 passes had none in flight. R38's "before a launch once `full_overdue_s` has passed"
  was not kept while a session was in flight.

The dispatcher had never started a scheduled run in seldon; `gate_reach_recorded` had 0 records.

## 2. Prior art: what is done and what is departed from

- **This repository's record.** ADDENDUM 13 (R38: the whole suite on main on a schedule, Memon et al. 2017's split of
  selection at submission from the whole suite on a batched schedule, as squiddy DN-043 read it). ADDENDUM 33 section
  2: Gligoric 2015 (Ekstazi, p. 20) records dependencies in the same run that tests, so the field's record has no clock
  of its own to fall behind. Seldon departed from that on the record (a second pass in the scheduled run, ADDENDUM 33
  section 3), and so took on a schedule for the recording. **Done here:** the due rule that departure needs. The
  recording's schedule is read from the recording's own age, the clock the planner judges it by, and not from a proxy
  (the newest full gate) that other work moves. ADDENDUM 34 (Elbaum 2014's windows, We = `full_overdue_s`) is read,
  not changed: no threshold is added (section 3).
- **The field's name for the hold: the readers-writers problem, writer preference.** Courtois, Heymans and Parnas,
  "Concurrent control with 'readers' and 'writers'", *Communications of the ACM* 14(10):667-668, 1971,
  doi:10.1145/362759.362813. Verified at OpenAlex (title, authors, venue, pages, abstract; the full text was not held
  or read): "The 'readers' may share the section with each other, but the 'writers' must have exclusive access. Two
  solutions are presented: one for the case where we wish minimum delay for the readers; the other for the case where
  we wish writing to take place as early as possible." Here the sessions in flight are the readers (each needs a lane,
  many share the machine) and the scheduled run is the writer (R38 runs it only with no session in flight, so a
  worktree session's merge cannot race the closure it opens). The base code was the first solution: a new session was
  admitted whenever one could be, and the writer starved (0 of 75 passes on 2026-12-09 had the lanes empty). **Done:**
  the second solution, writer preference: once the writer waits (the table past `max_age_s`), no new reader is
  admitted, and the run starts when the readers already in have left. **Departed from:** Courtois's waiting writer is
  admitted the moment the section empties; here the run starts on the next pass after that (passes are 5 minutes
  apart), which the hold makes certain to come, since nothing new launches in between.
- **The batch-scheduling form of the same choice: a reservation for the job that needs the whole machine.** Mu'alem and
  Feitelson, "Utilization, predictability, workloads, and user runtime estimates in scheduling the IBM SP2 with
  backfilling", *IEEE TPDS* 12(6):529-543, 2001, doi:10.1109/71.932708 (verified at OpenAlex, abstract read): EASY's
  aggressive backfilling moves small jobs ahead "provided they do not delay the first job in the queue". **Departed
  from:** backfilling. It needs a runtime estimate for each small job to know that it ends before the reservation;
  a dispatched session's length is not known when it launches (minutes to hours), so no launch can be shown not to
  delay the run. The hold therefore admits none, the conservative end of the same family.
- **Searches run** (receipts committed on this branch in `state/prior_art_queries.jsonl`): `seldon prior-art search
  "concurrent control with readers and writers" --graphs` (seldon-biblio and the shared library graph: no hit on the
  topic; the nearest rows are unrelated uses of "readers" and "control"); `--internal` "starvation writer preference
  scheduler holds new readers" over the operator's eleven repositories: 0 hits; `--graphs` "starvation of a job
  waiting for all lanes empty": no hit on the topic. The held corpus does not hold the paper; it was found and
  verified at OpenAlex as above.

## 3. The replay before the rule (the experiment)

`docs/evidence/sel208/tools/due_replay.py` (DIAG-008's `schedule_replay.py` and `passes.py`, copied beside it unchanged,
extended) evaluated both rules at each of the 204 dispatcher passes from 2026-12-07T05:33:47Z (the table landed on
main) to 2026-12-09T12:00Z, with main's head at each pass from main's reflog and the sessions in flight from the
pass's own `nothing launched (... R running)` line, or from the store's launch and finish records when the pass printed
none. Output: `docs/evidence/sel208/due_replay.txt`.

| | predicted (DIAG-008, the task's step 1) | found |
|---|---|---|
| first pass the rule fires | 2026-12-08T02:37:46Z (the table 24 h old by the wall clock) | **2026-12-08T02:42:57Z**, the next pass: on the planner's clock (main's head commit time less the table's recorded commit's) the table was 24 h old only once main's head was a commit made after 02:36:47Z, at 02:42:57Z 86,698 s; no session in flight, nothing eligible |
| refuted if no firing before 2026-12-09T02:36:47Z | | fires 23.9 h before it: **not refuted** |
| refuted if today's rule was due on a pass with none in flight and no run started | | today's rule was due on **0** of the 97 passes with none in flight: **not refuted** |
| forks that met a table past `max_age_s` (of 40 gates in the window) | 0 under the rule | as it was **9** (every merge gate from 03:41Z on 12-09); under the rule **0** (the largest age a fork met is 91,276 s, against `max_age_s` 172,800) |
| passes the hold would have held | | 0: the run comes due a day before the table is stale, so in this window the hold is never reached |

After its first firing the record is counterfactual: the run would have held the lease for about 5,640 s (the gate's
1,680 s median and SEL-175's 3,960 s recording), which the replay models by landing the simulated table that much
later, and it does not move the passes or sessions that came after. The second firing, 2026-12-09T02:44:16Z, is on
main `cebf56a3`, 24.01 h after the first simulated table.

Neither threshold needs to change: `full_every_s` (86,400) brings the run a day before `max_age_s` (172,800) stops the
planner trusting the table, and on this record a pass with no session in flight came within six minutes of the first.
So no new parameter is added.

## 4. Ruling, as amended

AD-034-R38 is amended (record `seldon:AD-034-R38`, one amend event). The amendment states the ruling whole, as it
reads now; the sentence added is the last but one.

<a id="AD-034-R38-SEL-208"></a>Amendment 35.1, of AD-034-R38: Where a project declares slices, its full suite runs on main on a schedule, not on a task's change: the dispatcher's pass runs `dispatch.gate_command` in a detached checkout of main's head (call site `scheduled`, one `gate_run` record) when `dispatch.gate.full_every_s` has passed since the newest full gate on record, on a pass with no session in flight and nothing eligible to launch, and before a launch once `dispatch.gate.full_overdue_s` has passed; `seldon gate main` runs it by hand; `seldon dispatch status` shows the newest full gate's time and age against both thresholds; the pass's call never raises; an error other than a busy checkout or a configuration error is recorded as `gate_scheduled_error` and printed, and a configuration error (a checkout the scheduled run did not create) is recorded once per episode as `gate_scheduled_error` with `refused: true` and counted in the stuck streak until a scheduled run starts. Where the project's `dispatch.gate.coverage_map` declares `record`, a scheduled run whose gate passed then re-records the reach table in the same checkout (one pytest process per test file, as `record` says) and commits it on main as its own record commit; a red or timed-out gate writes no table; a test file in error or whose tests fail is recorded again up to `record.retries` times; a recording that crosses `record.wall_ceiling_s`, or leaves a test file in error after its retries, writes none, while a test file whose tests still fail keeps its newest row and is named in the record; a main whose tree is the recorded tree but for the table records nothing; and each outcome is one `gate_reach_recorded` record (`recorded`, `current` or `not_recorded` with its reason). Where `record` is declared, the scheduled run is also due by the reach table's age, read on the planner's clock (the commit time of main's head less the commit time of the commit the table was recorded on; a table that is missing, unreadable or whose commit dates cannot be read counts as past `max_age_s`), and only while no scheduled run of any outcome is newer than `full_every_s`: past `full_every_s`, on a pass with no session in flight whether or not a task is eligible; past `coverage_map.max_age_s`, likewise, and until that run has been made both passes launch nothing new (one hold, in the launch gate both passes read, printed on every held pass and recorded as one `dispatch_refused` with reason `scheduled_run_held` per episode), so the lanes empty and the run starts; `seldon dispatch status` shows the table's recorded commit and age beside the full gate's. The cadence never promotes a task's gate.

  What the hold is not: an alarm or an Issue (it ends by itself when the run is made, red or green, and the run's own
  records say how it went); a second hold (R38's "before a launch once overdue" is this one, now kept while sessions
  are in flight); a change to `max_age_s`, the budget or any value in the gate block; a reason for a stale table to
  plan scoped (SEL-209's question).

## 5. Monitoring

Standing series, read from the store by `docs/evidence/diag008/tools/gate_records.py`:

- `gate_run` records naming `coverage_map_stale`, counted per week. Baseline: 9 in the 9 hours from
  2026-12-09T03:06Z to 12:00Z (every merge gate); predicted after this lands: 0, at most the number of lanes in any one
  episode.
- The table's age at each scheduled run (`gate_reach_recorded` beside its `gate_run`). Baseline: 0
  `gate_reach_recorded` records ever. Predicted: each between `full_every_s` and `max_age_s`.
- The first expected reading: the table is already past `max_age_s` (2d12h before main's head at this writing), so the
  first pass with no session in flight after the dispatcher runs this code starts the scheduled run; the store gains
  one `gate_run` with call site `scheduled` and one `gate_reach_recorded` with outcome `recorded`, and the next task's
  merge gate is `scoped` with `budget` applied.
