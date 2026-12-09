# RESULT: SEL-208, the scheduled run on main comes due by the reach table's age, and a due run is not starved by sessions in flight

**Done.** Where `dispatch.gate.coverage_map` declares `record`, the scheduled run on main is now also due by the reach
table's own age. The age is read on the planner's clock: main's head's commit time less the commit time of the commit
the table was recorded on. The rule applies only while no scheduled run of any outcome is newer than `full_every_s`:

- Past `full_every_s`, the run is due on any pass with no session in flight.
- Past `max_age_s`, both passes launch nothing new until the run is made. This is one hold, in `dispatch._launch_gates`.

`seldon dispatch status` shows the table's recorded commit and age beside the full gate's.

The replay came first. Its prediction held: the rule first fires at 2026-12-08T02:42:57Z, 23.9 h before the table went
stale. Under the rule, stale forks fall from 9 to 0 of 40 gates.

The tests went 14 red on the base code and 14 green after the change. AD-034 ADDENDUM 35 amends R38 (Amendment 35.1).
No value in `seldon.yaml` changed.

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight.md` and its ADDENDUM 01 (an erratum: the second anchor gate was SEL-172's; read and applied in the addendum's section 1).
**Recall used:** none. The hits (SEL-203, SEL-199, AD-034-R38, AD-034-R32, SEL-171, SEL-175, SEL-186, SEL-176) were read by title and reason. The method came from the task file and DIAG-008's evidence, read from its kept branch `worktree-twinkly-herding-teacup`, since it is not on main.
**Spend:** 240,394 tokens at `part_complete` Part A (est. 0.45M), wall 1,329.1 s.

**Failure class:** kind:gate_full:coverage_map_stale | seen before: 9 whole-suite merge gates of 9 seldon tasks in 9 hours on 2026-12-09, 4 of them red and blocked (seldon event store lines 22293 to 22650) | cause: the reach table is re-recorded only by the scheduled run on main, whose clock is reset by any task's passing whole-suite gate while the table's own age is not, so the run never came due before the table passed max_age_s, and nothing holds a launch for a due run while a session is in flight (record: seldon docs/evidence/diag008/README.md, sections 1 and 4) | change: removes the cause | sfv: none (two clocks with different anchors in the scheduling code, a deterministic defect with a code cause)

## Part A

1. **The replay, before any code** (`docs/evidence/sel208/due_replay.txt`, `tools/due_replay.py`). DIAG-008's
   `schedule_replay.py` and `passes.py` were copied unchanged beside it, and `due_replay.py` extends them. It covers
   204 passes, 2026-12-07T05:33:47Z to 2026-12-09T12:00Z. Main's head at each pass comes from main's reflog. Sessions
   in flight come from the pass's own `running` count, else from the store's launch and finish records.

   | | predicted | found |
   |---|---|---|
   | first firing | 2026-12-08T02:37:46Z | **2026-12-08T02:42:57Z**, the next pass: table age 86,698 s on main `288d203c`, none in flight, nothing eligible |
   | refuted if no firing before 2026-12-09T02:36:47Z | | fires 23.9 h before: not refuted |
   | refuted if today's rule was due with none in flight and no run started | | due on 0 of 97 such passes: not refuted |
   | forks meeting a table past `max_age_s`, 40 gates | 0 | 9 as it was, **0** under the rule (largest 91,276 s) |

   The 5-minute difference from the prediction is the clock. The task's rule reads main's head commit time, not the
   wall clock, so the table turned 24 h old when main's head became a commit made after 02:36:47Z. That is the
   planner's own clock, so it is the right one.

   After the first firing the record is counterfactual. The README and the addendum's section 3 say how it is modelled.
   The hold was reached on 0 passes in the window, because the run comes due a day before the table goes stale.

   Neither threshold needed changing, so no new parameter was added.
2. **Tests, red first** (`tests/test_sel208_the_scheduled_run_comes_due_by_the_tables_age.py`, in process, no Neo4j).
   - **On the base code `a0586e88`: 14 failed, 0 passed** (`docs/evidence/sel208/tests_red_on_base.txt`).
   - The task's predictions, checked on the base code by `tools/base_probe.py` (`base_probe.txt`):
     - (a) `maybe_run` returned None, idle or not: not due.
     - (b) `_launch_gates` returned True with the table 49 h old: the pass launches.
     - (b) `maybe_run` on the first pass with none in flight also returned None.
   - **After the change: 14 passed.**
   - The tests cover:
     - (a) the shape of 2026-12-09, through `maybe_run`;
     - (b) the hold: printed, one `dispatch_refused` per episode, none on a dry run, lifted by a scheduled run;
     - (b) the run starts with a task eligible;
     - (c) a scheduled run that passed, failed or timed out inside `full_every_s`: neither due nor held;
     - (d) no `record`, or no map: identical to `scheduled_due` alone;
     - the status line.
3. **The rule.**
   - `gate_plan.reach_age`, `table_age_due` and `scheduled_hold`.
   - `dispatch_gate.maybe_run` asks `scheduled_due(...) or table_age_due(...)`. `scheduled_due`'s signature is
     unchanged, because two existing tests stub it.
   - `dispatch_gate.launch_hold` is the hold. It is read by a new first condition in `dispatch._launch_gates`
     (`_scheduled_hold_gate`), which both passes call before any launch.
   - `seldon dispatch status` prints `reach table : ... recorded on 38a53fb045, 2d12h before main's head ...` and the
     JSON carries it as `reach_table`.
   - One decision the task did not state: a table that is missing, unreadable, or whose commit dates cannot be read
     counts as past `max_age_s`. The planner makes every plan full on each of those, as on a stale table. This is
     recorded in the ruling's text.
4. **The ruling.**
   - `docs/design/AD-034_ADDENDUM_35_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_holds_new_launches_once_the_table_is_stale.md`
     holds Amendment 35.1 of AD-034-R38, stated whole.
   - `seldon decision amend seldon:AD-034-R38 ... --decided-by cc:cbbc822a` wrote
     `docs/decisions/register/pending/00001_c834140ecb1c0ccc_seldon-ad-034-r38_amend.yaml`.
   - Prior art done: writer preference, Courtois, Heymans and Parnas 1971 (CACM 14(10):667-668,
     doi:10.1145/362759.362813). It was verified at OpenAlex; only the abstract was read, and no held copy exists.
   - Prior art departed from: EASY backfilling, Mu'alem and Feitelson 2001 (doi:10.1109/71.932708). A session's length
     is unknown at launch, so no launch can be shown not to delay the run.
   - The searches: three `seldon prior-art search` runs, recorded on the branch. None held the topic.
5. **The monitoring baseline.**
   - `gate_run` records naming `coverage_map_stale`: 9 in the 9 hours from 2026-12-09T03:06Z (every merge gate).
     Predicted: 0 per week, at most the number of lanes in one episode.
   - `gate_reach_recorded` records: 0 ever. Predicted: one per scheduled run, at a table age between `full_every_s`
     and `max_age_s`.
   - Read both with `docs/evidence/diag008/tools/gate_records.py`.

## Checks

- `python -m pytest tests/test_sel208_the_scheduled_run_comes_due_by_the_tables_age.py -q -p no:cacheprovider`:
  14 passed.
- `sh -c "ls docs/evidence/sel208/ | grep -q ."`: exits 0.
- Neighbouring files, run together at `-n 6`: 271 passed, 0 failed. They are the gate plan, SEL-055, SEL-062 parts A to
  C, SEL-070 A, SEL-077 A, SEL-094, SEL-125, SEL-132, SEL-141, SEL-171, SEL-175 and SEL-208.
- `test_go`, `test_sel024_gate_record` and `test_dispatch_serial_transcript`, with SEL-208, SEL-070 A and SEL-062 B:
  121 passed.

## What happens next

The live table is 2d12h behind main's head, which is past `max_age_s`. Once the dispatcher runs this code, it holds
new launches. The first pass with no session in flight then runs the scheduled gate and the re-record, about 1.5 h
under the lease.

Expected in the store: one `gate_run` with call site `scheduled`, one `gate_reach_recorded` with outcome `recorded`,
and then a `scoped` merge gate with `budget`. The dispatcher runs a promoted release (AD-037), so this starts when a
release holding this merge is promoted.

If the re-record comes back `not_recorded`, the hold lifts for `full_every_s` and the plans stay full. Its `reason`
names why.

## Filed

Nothing filed.
