# RESULT: DIAG-008, why every seldon merge gate since SEL-199 runs the whole suite

**What makes the gate full.** The reach table is too old, and the thing that renews it has never run. Each of the
nine whole-suite gates says so in its own record: `coverage_map_stale: state/reach_table.json.gz was recorded on
38a53fb045, <N> s before the fork ...; max_age_s is 172800`, N from 173,145 to 199,562. The coordinator's hypothesis is
confirmed with one correction: the age is counted from the commit time of the commit the table was RECORDED ON
(`38a53fb0`, 2026-12-07T02:36:47Z), not from the commit that added the file (05:33:47Z). So every branch forked after
**2026-12-09T02:36:47Z** gets the whole suite, whatever it changed. SEL-197 and SEL-198 forked 22 minutes before that
and were scoped; SEL-199 forked 6 minutes after it.

The table is renewed only by the scheduled whole-suite run on main. **There has been no scheduled run since
2026-12-05**, and the dispatcher has never started one in seldon: the two on record were run by hand, before the table
existed. The re-record SEL-175 built has never run (0 `gate_reach_recorded` records). Nothing stopped it. It was never
due, because the schedule's clock restarts whenever ANY task's whole-suite gate passes, and such a gate renews
nothing. In the table's two days three tasks' whole-suite gates restarted the clock (SEL-175, SEL-172, SEL-186); the
longest it ran was 21.99 h of the 24 it needs. Now it feeds itself: a stale table makes every gate whole, and every
whole gate that passes restarts the clock. Left alone it does not heal while merges continue.

**The three red tests are red only under load.** Each failed once in 40 to 42 gates since 12-05, each in a different
whole-suite gate today, each on a bound in seconds. Alone on main's head all pass (12 of 12 runs, with a fourth test
that blocked SEL-166). The machine was short of memory the whole time: swap is full, and one system process,
`fseventsd`, holds 24 GB of the 32.

**Sure of:** the reason on each gate (the records' own words, the boundary matching to the second); that no scheduled
run or re-record has happened (the store, the logs); why it was never due (the rule read in the code and replayed
over the store, `docs/evidence/diag008/schedule_replay.txt`); that the red tests pass alone; the memory readings.

**Not sure of:**
- Whether the re-record works when the scheduled run does it. It has never run there. SEL-175's by-hand recording
  worked (3,960 s) and its tests pass.
- Whether main's whole suite is green on a quiet machine. No quiet run was possible: squiddy's kit pass, a factory
  suite and seldon's own sessions ran throughout, and a whole suite from this session would have added to the load.
  The newest green whole suite is SEL-159's gate, 10:02Z, under load.
- Whether memory, and not the count of suites, is what slows the tests. The first run alone of each red test took 4
  to 7 times its later runs (423 s then 60 s), which fits paging. What makes `fseventsd` grow was not read.
- Whether SEL-155's, SEL-162's and SEL-166's own changes play a part in their reds. Each one's red test passes
  alone in its own kept worktree, 3 of 3, which makes it unlikely and does not rule it out ("The blocked tasks").

**The one observation that would settle the rest:** one scheduled run on main with no other suite running. Its
`gate_run` record says whether main is green without the load, its `gate_reach_recorded` record says whether the
re-record works, and the next merge's plan says whether the budgeted gate is back. SEL-208 makes the dispatcher do it;
"By hand" below is the same run today.

**SFV class:** kind:gate_full:coverage_map_stale | sfv: none (two clocks with different anchors in the scheduling code, a deterministic defect with a code cause; no state was lost, drifted, injected or superseded)

**Failure class:** kind:gate_full:coverage_map_stale | seen before: first | cause: the reach table is re-recorded only by the scheduled run on main, whose clock is reset by any task's passing whole-suite gate while the table's own age is not, so the run never came due before the table passed max_age_s (record: seldon docs/evidence/diag008/README.md, sections 1 and 4) | change: removes the cause | sfv: none (a deterministic scheduling defect with a code cause)

Recall used: seldon:2026-12-08_DIAG-003_why_the_failure_class_kind_huddle_cpi_recurs_diagnosed_read_only_RESULT

Evidence: `docs/evidence/diag008/` (`README.md` lists each file, the tool that made it, and the code read, by line).

**Spend:** 365,322 tokens at the Part A record (`seldon dispatch part-complete --part A`, wall 2,998 s) against the
task's estimate of 450k.

## Each condition, with its record

### 1. A table past `max_age_s` makes every plan full (the direct cause)

- The rule: `seldon/core/gate_reach.py` `load`, lines 294 to 299; applied to every plan in `gate_plan.py` 567 to 571.
- The nine records: event store lines 22293 (SEL-199), 22371 (SEL-200), 22431 (SEL-201), 22469 (DIAG-003), 22538
  (DIAG-004), 22563 (SEL-155), 22588 (SEL-159), 22610 (SEL-162), 22650 (SEL-166); `gate_records.txt`.
- Each also says `requested: --full`. That is not a second cause: the Stop gate made the plan, found it full for the
  stale table, and deferred it to the merge round, which then runs it with `--full` (SEL-132; `stop_gate_plans.txt`,
  line 22289 and every Stop gate after it).

### 2. The scheduled run never came due, so the table was never renewed (the root cause)

- The rule: `gate_plan.scheduled_due`, lines 424 to 451; its anchor includes `last_full_pass`, lines 333 to 339.
- The record: `schedule_replay.txt`. Scheduled runs on record: 2, both `requested: seldon gate main` (lines 19737,
  19935). `gate_reach_recorded`: 0. `gate_scheduled_error`: 0. No pass printed `scheduled gate:` (`passes.txt`).
- The anchors in the table's life: 12-07 06:08 (SEL-175), 12-07 15:46 (SEL-172), 12-08 05:42 (SEL-186), then
  12-09 03:41 (SEL-199) and four more today. The run would have come due on an idle pass at 12-09 05:42Z; the table
  went stale at 02:36Z; SEL-199's gate moved the anchor at 03:41Z.
- A side effect worth knowing: from 12-08 05:42Z (SEL-186) to 12-09 03:06Z the budgeted gates left tests out on the
  ruling that the scheduled run on main runs them. No scheduled run ran them. Today's whole-suite gates did.

### 3. A due run would have found no pass to start on (in the code; not yet seen as an event)

- The pass asks whether the run is due only with no session in flight (`dispatch_worktree.py` 333; `dispatch.py`
  2153), and nothing in the launch path reads the schedule. So R38's "before a launch once `full_overdue_s` has
  passed" does not hold while a lane is busy: the pass launches the next task.
- On 2026-12-09, 0 of 75 passes had no session in flight (`passes.txt`). The last one was 12-08 22:49Z.

### 4. The stale table made whole five changes it would never have been asked about (an amplifier)

- `changed_paths.txt`: SEL-199, SEL-200, DIAG-003, DIAG-004 and SEL-159 changed only documents, task records and one
  test file. The slices plan those with no table. Each ran 5,667 to 5,690 tests; DIAG-004 went red and is blocked.
- The ruling's sentence (AD-034 ADDENDUM 32, Amendment 32.3) makes every plan full; the same addendum's section 5 and
  the comment above `max_age_s` in `seldon.yaml` state the intent as "every code change full again, as before".

### 5. Whole suites on a machine short of memory go red on tests of timing

- `red_test_history.txt`: 1 failure in 41, 40 and 42 runs; all three on 2026-12-09 between 07:15Z and 10:59Z; none in
  a smaller gate. Usual seconds 120, 93 and 29; when they failed 669, 210 and 920.
- `machine_load.txt`: each red gate overlapped 5 sessions and one or two other whole suites; load 14 to 16 on 10
  cores; 55 to 62 minutes against 35.6 for SEL-199's, which ran with no other suite beside it and passed.
- `alone_runs.jsonl`: the three tests, and SEL-166's, pass alone on main's head `10fbb5af`, 3 of 3 each, at load 4 to 9.
- `machine_memory.txt`: at 12:20Z swap 36.35 of 36.86 GB; `fseventsd` 24 GB (23 GB compressed); the machine up 68
  days. Seen before: squiddy SQ-140 (2026-11-14, "the cause is memory", `fseventsd` 9.7 GB then) and factory DIAG-014.
- A fourth task is blocked the same way since the task file was written: **SEL-166** (`21c38a01`, 11:58Z), red on
  `test_sel175...::test_the_wall_ceiling_starts_no_new_unit_and_keeps_the_rows`, a 0.1 s bound; that gate's record
  has `asleep_s 1472`. This test has failed twice in 40 runs: also once in SEL-191's Stop gate on 12-08, a gate of 423
  tests, where it passed on the re-run. Two failures of one bound is a repeat; it is the one test here that is not
  only a whole-suite matter. SEL-166 changes `tests/conftest.py`, so its gate is whole whatever the table's age.

## Is / is not

`docs/evidence/diag008/README.md`, section 2. In short: the five gates before 03:06Z were scoped plans the Stop gate
ran in the session, on forks up to 171,480 s after the table's commit; the nine after are whole suites the merge
round ran, on forks 173,145 s and more after it. Same table, same configuration, same kinds of change.

## Hypotheses, one at a time

1. **The table's age makes the plan full.** Confirmed (condition 1), with the clock corrected.
2. **A scheduled run ran and failed to renew the table.** Refuted: none ran (condition 2).
3. **The red tests are red on main.** Refuted for a run alone: 12 of 12 pass. Not tested in a whole suite on a quiet
   machine, which could not be had.
4. **The reds come from the tasks' own changes.** Refuted for DIAG-004 (documents only). For SEL-155, SEL-162 and
   SEL-166 not supported: each red test passes alone in the task's own tree, 3 of 3 (next section).

## The blocked tasks (SEL-155, SEL-162, DIAG-004, and SEL-166)

Each one's red test was run alone in that task's own kept worktree, three times (`kept_worktree_runs.txt`):

| task | kept worktree, HEAD | its red test | alone there, 3 runs | load at the start |
|---|---|---|---|---|
| SEL-155 | `robust-sprouting-sphinx`, `f219f3ce` | `test_sel098_optimistic_launch` ... `both_merge` | 3 pass (109, 116, 133 s) | 14.3, 12.6, 16.2 |
| SEL-162 | `partitioned-greeting-pie`, `779a2a41` | `test_dispatch_parallel` ... `orphaned_session_terminated` | 3 pass (20, 20, 20 s) | 13.1, 14.0, 15.0 |
| SEL-166 | `wondrous-imagining-spindle`, `406e3585` | `test_sel175` ... `wall_ceiling_starts_no_new_unit` | 3 pass (9, 8, 6 s) | 14.5, 14.5, 15.5 |
| DIAG-004 | not run: it changed documents only | | | |

So none of the three is red in its own tree when its test runs alone, even at a load of 13 to 16. Each failed once,
inside a whole suite. That does not prove the changes play no part: three runs of one test are a small sample. The
worktrees were left clean (`git status` in each: 0 changed paths).

**Recommendation: leave all four blocked, worktrees kept, until the table is renewed; then redrive each as it is.**
A redrive launches a new session in a new worktree, and that session's Stop gate plans afresh against the table as it
then is. The two earlier redrives of a `regate_red` block on record did so (`a5e1a91c` and `fcf6659d`, 2026-12-06,
store lines 20541 to 20602 and 20634 to 20690; 48 and 42 minutes of session each). Since SEL-142 a finished, kept
branch's redrive launches ahead of other work. Not read: whether that new session lands the kept branch or does the
work again; if it does it again, each redrive costs a session, and that cost is the class DIAG-006 is open on.

- **Do not redrive now.** A redrive today buys another whole suite under the same load. Of the six whole-suite gates
  since 07:15Z, four went red.
- **DIAG-004**: documents only. With a current table its plan is scoped by its slices, a few hundred tests.
- **SEL-155 and SEL-162**: code the table plans; with a current table they get the budgeted gate.
- **SEL-166**: changes `conftest.py`, so its gate is the whole suite at any time. Redrive it last, when no other suite
  is running.
- The line, in a shell in `/Users/brock/GitHub/seldon`, once the store shows a `gate_reach_recorded` record with
  outcome `recorded`: `python -m dotenv -f .env run -- seldon dispatch redrive 398f9a95` (DIAG-004), then `6da00a59`
  (SEL-155), `9b2e3ae0` (SEL-162), and `21c38a01` (SEL-166) last.

## The fix recommended for each condition

| condition | fix | repository | filed |
|---|---|---|---|
| 2 and 3 | The scheduled run also comes due by the table's own age (24 h on a pass with no session in flight, `max_age_s` on any pass), and a run that is due holds new launches until it has run. Replayed on the record, the rule fires at the pass of 12-08T02:37:46Z, a day before the table went stale. | seldon | SEL-208. No `After`, `Exclusive: yes`: the first code task to run. Exclusive because its own gate is a whole suite and should not run beside seldon's other lane's. |
| 4 | A table that cannot be trusted makes whole only a change with a path the table plans. | seldon | SEL-209, after SEL-208 |
| 1 | None of its own: R32 is right that a stale table cannot plan code. Raising `max_age_s` was considered and not recommended: the value has no measured basis and the fault returns at the new age. | | |
| 5 | Not filed as a fix. The cause of the memory shortage is not established, and each test failed once. Two things for factory, which owns the machine: (a) a sensor, the tick reading swap used and the largest memory holder and printing them in the brief, since nothing reads them today and sessions found this by hand three times; (b) this evidence handed to DIAG-006, which is open on the class these blocks belong to (`red re-gates redriven`). | factory | no; the coordinator can file (a) in factory's own form |

## By hand, if budgeted gates are wanted before SEL-208 merges

This is the same run SEL-208 makes the dispatcher do. Not tested by this session, which was read-only; the re-record
half has never run. About 35 minutes of gate and about 70 of recording on a quiet machine (2,137 s for SEL-199's gate;
3,960 s plus 451 s for SEL-175's recording). A red run opens R39's closure on main, so run it only when no other
suite is running. In a shell, in `/Users/brock/GitHub/seldon`, in this order:

1. `touch .seldon/DISPATCH_STOP` and wait until `seldon dispatch status` shows no session in flight.
2. `python -m dotenv -f .env run -- seldon gate main`
3. `mv .seldon/DISPATCH_STOP .seldon/DISPATCH_STOP.lifted_$(date -u +%Y%m%dT%H%MZ)_by_operator`

It worked if step 2 prints `scheduled gate: pass` and `scheduled gate: reach table recorded on <sha>`. SEL-208 is
still needed after it: without the rule the table is stale again two days later.

To read the machine's memory first: `top -l 1 -o mem -n 6 -stats pid,command,mem,cmprs` and `sysctl vm.swapusage`.

## Filed

- seldon: cc_tasks/2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight.md
- seldon: cc_tasks/2026-12-09_SEL-209_a_reach_table_that_cannot_be_trusted_makes_whole_only_a_change_that_has_a_path_the_table_plans.md

## About the two filed

- SEL-208 is task `cbbc822a` (commit `18e8a4c9`); SEL-209 is task `e8ccb634` (commit `49df15f4`), `After` SEL-208.
- SEL-208 has one addendum, filed by this session (commit `11db6041`): an erratum of one name. The base file says
  SEL-176's gate moved the anchor on 12-07 15:46Z; it was SEL-172's.
- Neither carries a premise on this task's evidence being on main, because registration runs premises and this
  branch had not merged. Each states the facts it needs and names this branch as the fallback.
- Each carries its replay first, with the predicted result and what would refute it, before any code.

## What this session ran

- Read only: the event stores of six repositories, seldon's pass and gate logs, the code, git history.
- One loop of more than two minutes: `tools/alone_run.py`, 12 runs of four tests on main's head and 9 in three kept
  worktrees. No model call. Its checkpoint plan is in its docstring (unit one run of one test; checkpoint
  `alone_runs.jsonl`, fsynced per unit; resume by key; pilot the first unit; ceilings per unit and for the run). No
  kill test was written for it, since this task may add no test file.
- Nothing in the primary checkout was written except by `seldon cc file` (two tasks, one addendum).

## Checks

Run from this worktree at 12:50Z, after the evidence commit `e62b425c`:

- `sh -c "ls cc_tasks/*DIAG-008_*_RESULT.md"`: exit 0 (this file).
- `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
  exit 0. The branch changes this RESULT and files under `docs/evidence/diag008/` only.
- The premise, `sh -c "ls logs/dispatch/*SEL-199_*.gate.log"`: the file is in the primary checkout's `logs/dispatch/`
  (logs are not in a worktree); it was read there.

No test was added or changed, so no suite was run for this branch. The dispatcher's own gate for it will be a whole
suite, for the reason this RESULT gives. If that gate goes red on a test of timing, this RESULT and its evidence are
on the kept branch `worktree-twinkly-herding-teacup`; SEL-208 and SEL-209 name it as their fallback.
