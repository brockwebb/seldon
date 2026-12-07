# AD-034 ADDENDUM 33: the scheduled run on main re-records the reach table after its whole gate passes

**Date:** 2026-12-06. **Status:** Accepted. Decided in the task that builds it, SEL-175 (`b2f043dc`,
`cc_tasks/2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current.md`),
whose step 2 says "the choice is an AD-034 addendum". The operator may override it afterwards.
**Amends:** AD-034-R38 (ADDENDUM 13: the whole suite on main on a schedule), as to what the scheduled run does after
its gate passes.
**Reads, does not amend:** AD-034-R30 to R32 as amended by ADDENDUM 32 (Amendment 32.1 already says the table is
"re-recorded whole on main at R38's schedule"; this addendum is how); AD-034-R39 (a red scheduled run closes merges).
**Code:** `seldon/core/gate_reach.py` (the recorder: `record`, `table_from_checkpoint`, `load_record_config`, the
`python -m seldon.core.gate_reach record` entry); `seldon/core/gate_reach_hook/sitecustomize.py` (its process hook);
`seldon/commands/dispatch_gate.py` (`record_reach`, called by `run_scheduled`).
**Tests:** `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py`. **Evidence:** `docs/evidence/sel175/`.

## 1. Why

SEL-171 switched seldon's merge gate onto a reach table recorded once by hand on 5c86077. Its `max_age_s` is two days:
past that, every plan whose fork is newer goes full again (`coverage_map_stale`). ADDENDUM 32 said the table is kept
current by a whole re-record in R38's scheduled run and left building it to this task (its section 5). SEL-169's
recorder lived under `docs/evidence/sel163/tools/` with seldon's roots written into it, so neither the dispatcher nor a
consumer project could run it.

## 2. Prior art

This addendum adds no method; it places SEL-169's (its note,
`docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`,
prior-art verdict pass). The note's section 2 holds the sources, each read at the page in a held copy:

- **Gligoric 2015 (Ekstazi, `gligoric2015phd`)** keeps the dependency record current by recording it while the tests
  run: "Ekstazi computes for each test entity ... what files it depends on" (p.20), collected in the same run that
  tests the revision. The note's section 7 (e) names the two ways that could be done here: record each selected test
  file in the merge gate, or re-record the whole table in R38's scheduled run. ADDENDUM 32 chose the second. This
  addendum answers the question that remains: whether the scheduled run's whole suite IS the recording, as Ekstazi's
  run is, or the recording is a second pass after it (section 3). It **departs** from Ekstazi's single run, for the
  reason in section 3: Ekstazi's unit of isolation (one JVM per test entity) is its unit of record, and seldon's gate's
  is not (xdist workers share a process across many test files, so a child process cannot be attributed to its test
  file; SEL-169's note section 4.1 measured that loss in testmon).
- **Zhang 2014, Bell 2015, Gyori 2015 and Luo 2014** (the note's section 2): test-order dependence, shared state and
  flaky tests are misses no dependency record removes. ADDENDUM 32's table of known misses assigns them to "R38's
  whole suite on main". That assignment is why the gate's own run must stay what it is (section 3).
- CLAUDE.md section 15 (checkpoint and restart: HPC checkpointing, idempotent task keys) governs the recorder's loop;
  SEL-169 built it to that standard and this task moves it unchanged.

## 3. The choice: a second pass after the gate passes, in the same checkout

Measured on seldon's suite (`docs/evidence/sel175/measurement.md`):

| | wall time | what it is |
|---|---|---|
| the scheduled whole gate on main (`gate_command`, `-n 6`) | 2,445 s and 2,634 s | the two scheduled runs on record; the median passing full gate at any call site is 2,449 s (n 45), 2,161 s over the newest 10 |
| one whole recording (322 test files, one pytest process each under coverage, 5 workers) | 3,960 s, then 451 s re-running the 7 files that had failed | this task's recording of `38a53fb0` with the packaged recorder; 18,682 unit-seconds; SEL-169's took about 5,400 s |
| (a) the recording IS the scheduled run | about 4,000 to 4,400 s | the recording alone |
| (b) a second pass after a passing gate | about 6,400 to 6,900 s | the gate, then the recording |

**Chosen: (b).** (a) is shorter by the gate's own time, and is the field's form (Ekstazi records in the run that
tests). It is not taken, for three reasons, each from the record:

1. **R38's run is the instrument R39 and R41 read.** A red scheduled run closes merges (R39) and a full pass completes
   tasks (R41). Its result must be the project's `gate_command`, the same run a merge gate's full tier is, at `-n 6`
   with pytest-randomly. A recording runs each test file alone, in a fixed order, under coverage's tracer. Run as the
   scheduled gate, it would stop seeing the misses ADDENDUM 32 assigns to "R38's whole suite on main": test order and
   shared state across files (Zhang 2014, Bell 2015, Gyori 2015) never meet in one process, and a fixed order never
   varies. So (a) would remove the coverage that makes selection safe to use (ADDENDUM 32 section 3, known misses).
2. **The gate's evidence is the gate's.** The scheduled run's `gate_run` record (per-test outcomes from the recorder
   plugin, the failed files R39 closes on, the files R31 reruns) comes from `gate_command`'s run. The recording's units
   produce reach rows, not that record.
3. **A red main writes no table** (the task's step 3). In (b) that is the order of the two passes: the recording
   starts only after the gate passed.

The cost of (b) is the recording's wall time once per scheduled run, held under the pass lease. R38 runs on an idle
pass (nothing eligible to launch) unless it is overdue, so on most days the extra time is idle time.

## 4. Ruling, as amended

AD-034-R38 is amended (record `seldon:AD-034-R38`, one amend event). The amendment states the ruling whole, as it
reads now.

<a id="AD-034-R38-SEL-175"></a>Amendment 33.1, of AD-034-R38: Where a project declares slices, its full suite runs on main on a schedule, not on a task's change: the dispatcher's pass runs `dispatch.gate_command` in a detached checkout of main's head (call site `scheduled`, one `gate_run` record) when `dispatch.gate.full_every_s` has passed since the newest full gate on record, on a pass with no session in flight and nothing eligible to launch, and before a launch once `dispatch.gate.full_overdue_s` has passed; `seldon gate main` runs it by hand; `seldon dispatch status` shows the newest full gate's time and age against both thresholds; the pass's call never raises; an error other than a busy checkout or a configuration error is recorded as `gate_scheduled_error` and printed, and a configuration error (a checkout the scheduled run did not create) is recorded once per episode as `gate_scheduled_error` with `refused: true` and counted in the stuck streak until a scheduled run starts. Where the project's `dispatch.gate.coverage_map` declares `record`, a scheduled run whose gate passed then re-records the reach table in the same checkout (one pytest process per test file, as `record` says) and commits it on main as its own record commit; a red or timed-out gate writes no table; a test file in error or whose tests fail is recorded again up to `record.retries` times; a recording that crosses `record.wall_ceiling_s`, or leaves a test file in error after its retries, writes none, while a test file whose tests still fail keeps its newest row and is named in the record; a main whose tree is the recorded tree but for the table records nothing; and each outcome is one `gate_reach_recorded` record (`recorded`, `current` or `not_recorded` with its reason). The cadence never promotes a task's gate.

  The recorder is SEL-169's, moved into the package unchanged in what a row measures (section 5). The record commit
  changes only the table, which is in R32's forced set, so no plan trusts a table no seed check has seen: the next
  task to change it is full. A recording that fails leaves its checkpoint under `record.scratch`, keyed by commit, and
  a later scheduled run of the same commit resumes it; a later commit starts fresh.

## 5. The recorder, moved

- **Where.** `seldon/core/gate_reach.py` (the driver, the line-to-function map, the reads by kind, the table writer;
  from `reach_run.py`, `reads_rebuild.py` and SEL-171's `make_table.py`) and `seldon/core/gate_reach_hook/` (the
  process hook, from `hook/sitecustomize.py`, its environment names renamed `SEL169_` to `SELDON_REACH_`; an empty
  `__init__.py` makes setuptools ship the directory).
- **Its settings are configuration** (`dispatch.gate.coverage_map.record`, each key required, SEL-169's `reach.toml`
  values as the start): the code roots coverage measures, the package directories whose copies are measured, the test
  roots and unit glob, the unit command, workers, pilot, progress interval, unit timeout, wall ceiling, retries, the
  excluded path segments and the scratch directory. `record` is the map's one optional key: a map without it is never
  re-recorded by the machine, and its plans name `coverage_map_stale` once the table is older than `max_age_s`.
- **Unchanged in what a row measures.** One unit is one test file in its own pytest process; coverage.py with
  `patch = subprocess, _exit, execv` in every Python descendant; a line maps to the innermost function BODY that holds
  it; reads are opens and arguments, lists are non-package directories; stats are not reads. The row format stays 2
  and the recorder's version is the hash of that and the hook's bytes. Checked two ways
  (`docs/evidence/sel175/measurement.md`, `seed_check.md`): on the files that did not change between 5c86077 and
  `38a53fb0`, 314 of 321 test files record exactly SEL-169's (file, function) pairs and the other 7 differ only by
  `tests/testdb.py:_pid_alive`, a timing-dependent cleanup; and the new table catches all 22 of SEL-169's real seeds
  with 0 missed files, each selecting the same number of test files as SEL-171's table did.
- **Three things differ from `reach_run.py`, none in what a row measures.**
  - The retry runs in the same call, and covers a unit whose pytest exited non-zero as well as one in error: a failing
    test ends early, so its row is short. This task's first pass lost 18 functions of `test_dispatch_disk` to a
    load-sensitive failure; its retry passed and recorded them. A unit whose tests still fail after `retries` keeps its
    newest row and is named in the record (`failing_tests`); a unit still in error blocks the table. (`reach_run`
    retried only errors, and only on the next call.)
  - The wall ceiling is checked as each unit starts, in its worker, so a queued unit a worker picks up after the
    ceiling is not started (`reach_run` checked only at submission, and submitted every unit at once).
  - In the scheduled run each unit gets the primary as `SELDON_PRIMARY_CHECKOUT`, as the gate gives its tests
    (`GP.run(..., primary=project_dir)`); SEL-169 gave its clone. The tests read the primary's `.env` either way.
- **Checkpointed** (CLAUDE.md section 15): unit = one test file; checkpoint `<scratch>/<commit>/checkpoint.jsonl`, one
  fsynced line per unit; key = test file, commit, recorder version; resume = the same call skips done keys; pilot = the
  first `pilot` units, timed, with the projection printed; ceilings `unit_timeout_s` and `wall_ceiling_s`; a failed
  unit is a row, retried `retries` times; progress every `progress_s` to stdout and `progress.log`; no model calls.
  `tests/test_sel175_...py` SIGKILLs the driver mid-run, re-runs the same command, and checks that each unit has one
  row, no unit that landed ran again, and every row equals an uninterrupted run's.
- **The table** moves from `docs/evidence/sel171/reach_table.json.gz` (SEL-171's evidence, recorded on 5c86077) to
  `state/reach_table.json.gz`, the file the scheduled run rewrites. SEL-171's table stays where it is, as its evidence.
- **The forced set** (`coverage_map.forced`, AD-034-R32 as amended) names the new paths (`seldon/core/gate_reach_hook/**`, `seldon/core/gate_reach.py`) in place of
  SEL-169's and SEL-171's tools, which are now evidence no gate runs.

## 6. What each project does

- **seldon** declares `record` with SEL-169's settings and names the table this task recorded on `38a53fb0` with the
  packaged recorder.
- **factory, squiddy, hazbrief-mcp**: nothing changes until each names a table. A consumer can now record one with
  `python -m seldon.core.gate_reach record <checkout> <scratch> --table <path>` and its own `record` block, then run its
  own seed check (ADDENDUM 32 section 4); after that its scheduled run keeps the table current.

## 7. What this does not do

- It does not record in the merge gate (the note's section 7 (e) first way); between scheduled runs the gap ADDENDUM
  32 states stands, bounded by `max_age_s`.
- It changes no row, no selection rule and no test.
