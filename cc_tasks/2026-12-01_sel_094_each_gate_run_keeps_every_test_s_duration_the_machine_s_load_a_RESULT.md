# RESULT: SEL-094, each gate run keeps every test's duration, worker order, seed, the machine's load and a run boundary; the dispatcher's locks record their waits and holds

**Task:** `cc_tasks/2026-12-01_sel_094_each_gate_run_keeps_every_test_s_duration_the_machine_s_load_a.md`, with
ADDENDUM 01 (seed and per-worker order). **From:** factory FAC-159 (DN-013 sections 5 and 8 task 1); ADDENDUM 01 from
factory OODA-169 (SEL-091's RESULT).

Recall used: seldon:2026-11-30_SEL-079_a_second_parallel_dispatch_test_fails_the_merge_gate_under_load_and_the_files_other_timed_waits_are_read_RESULT

(SEL-079's RESULT measured lock holds once, by hand, and showed that the "merge lock" is the pass lease that a
supervisor's finish takes and waits for. That decided Part B's design: journal at the `Lease` class, so all three locks
are recorded by one mechanism. The other hits did not change the approach. SEL-076's kept branch was read through
factory's correction note. AD-038-R1, AD-034-R11 and AD-034-R41 were read; nothing here amends them. The arnold hit
shares words only.)

## First step

- Premise (seldon sessions grant): `cost_manager.py status --project seldon --unit seldon_sessions --stop-only` printed
  "inside", 7,407,505 of 23,000,000 remaining.
- Part A step 0: factory DN-013 is on factory's main
  (`docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md` exists).
- Read: DN-013 sections 1, 4 and 5; `factory/docs/evidence/fac159/correction_sel076_round_two.md`; SEL-079's RESULT;
  ADDENDUM 01.
- No new ruling was needed: every change records something, and none changes a verdict, a timeout or a wait. So no
  AD-034 addendum was written. The design choices are below and in the modules' docstrings.

## Prior art used

- **JUnit XML** is pytest's own per-test record (`--junitxml`, pytest's `junitxml` plugin). It records each test's
  duration and outcome; the runner only turns it on. Under xdist the controller writes one combined file.
- **pytest's plugin hooks**, used to record the worker and the order: `pytest_runtest_logreport`, and
  `pytest_configure` with `tryfirst`.
  - Under xdist, the controller receives each worker's reports in that worker's order, with `report.node.gateway.id`
    naming the worker. That is enough to number each worker's tests.
  - Measured: two `-n 2` scratch runs recorded `gw0` and `gw1` with contiguous ordinals.
- **ADDENDUM 01 step 1b asked us to choose among the candidates by reading what each records.** The choice was a small
  hook of our own, not `-v`'s `[gwN]` prefixes and not `pytest-reportlog`:
  - JUnit XML has no worker and no order.
  - `-v` output prints `[gwN]`, but only at verbosity 1 or more. It would change every project's gate log, and it
    does not number the tests.
  - `pytest-reportlog` is a new dependency (CLAUDE.md section 8). Its rows are serialized reports, which carry no
    xdist worker id.
- **Order-dependent tests**, which is why the order is recorded: Gyori et al., ISSTA 2015, and Shi et al.,
  iFixFlakies, ESEC/FSE 2019, both as ADDENDUM 01 cites them. SEL-091 is the local instance.
- **pytest-randomly 3.8.0's own code** was read before choosing how to pass the seed. Its `pytest_configure` reads
  `config.option.randomly_seed`, whose default is `"default"`. Its `XdistHooks.pytest_configure_node` hands the
  controller's seed to each worker.
- **Load average** (`os.getloadavg`) is the kernel's one-minute load. DN-013 section 4.1 (after Shewhart) asks that
  load be recorded as an assignable cause before any limit is split by it.

## Part A: the gate keeps per-test durations, load and a run boundary

All gate call sites run through one function, `seldon/core/gate_plan.py:run`: `cli`, `stop_gate`, `merge_gate`,
`regate` and `scheduled`, both tiers. So one change covers every gate.

1. **The JUnit XML, added by the runner (step 1).**
   - `run` copies `seldon/core/gate_recorder_plugin.py`, alone, into a scratch directory as `seldon_gate_recorder.py`.
     It puts that directory first on `PYTHONPATH` and adds `-p seldon_gate_recorder` to `PYTEST_ADDOPTS`. So every
     pytest a step starts loads the plugin, and no project's `gate_command` changes.
   - The plugin imports only the standard library and pytest. It sets `--junitxml` itself (before `junitxml`
     configures) to `<log dir>/<log name>.<run id>.p<pid>.junit.xml`, beside the gate log in the ignored
     `dispatch.log_dir`. Those files are never committed.
   - A `gate_command` that passes its own `--junitxml` keeps it, and the record says `set_by: gate_command`.
   - `gate_run.per_test` names each pytest process's JUnit XML, order file and meta file, with the sha256 of the first
     two.
   - When no pytest loaded the recorder, `per_test` is `status: unavailable` with the reason (the gate ran no pytest,
     or its environment dropped the runner's variables). It is the same when a scoped plan ran no step.
   - A gate killed at its deadline is `partial`. Its JUnit XML is missing, because pytest writes it at the end. The
     order file is flushed test by test, so it keeps every finished test (tested).
   - **Children do not inherit the recorder.** At configure, the controller restores `PYTEST_ADDOPTS` and `PYTHONPATH`
     to their earlier values and drops the prefix. So a pytest that a test starts neither loads the recorder nor
     writes into the gate's record; the scratch tests assert this from inside. xdist workers start after configure,
     so they inherit the restored environment.
2. **Load (step 2).** New module `seldon/core/host_load.py`.
   - `gate_run` carries `load1_start`, `load1_end` and `cpu_count`.
   - Each Stop-gate check row carries the same three fields, from `stations.run_check`, which writes every `stop_gate`
     check row. They are not part of the round's fingerprint, which is computed from `output_sha256` and the exit
     code.
   - `dispatch_launched` carries `load1` and `cpu_count`.
   - `dispatch_finished` carries `load1_start` (its launch's reading, matched by `child_session_id`), `load1_end` and
     `cpu_count`. All three are added in `commands/dispatch.py:_emit`, so all six finish sites get them.
3. **A run boundary (step 3).**
   - Each run writes a second header line, `=== <time> | gate run | <run id>`. It starts with `=== `, so the existing
     log readers skip it as a header.
   - `gate_run` names `run_id` and `log_offset`, the byte offset of the run's first header.
   - The log stays one file per task, as its readers expect. A reader keyed on the offset or the run id no longer reads
     one run's failure into the next, which was `durations.py`'s double count in DN-013 section 1.
4. **Tests (step 4), in `tests/test_sel094_gate_records.py`, all red first.**
   - The first run had 13 failures. Each was a `KeyError` on the new fields `per_test`, `run_id`, `load1_start`,
     `load1` and `randomly_seed`.
   - One test checks that a scratch full gate writes JUnit XML with one testcase per test (8 of 8), that `gate_run`
     names it, and that the sha256 matches.
   - One test runs two gates of one task into one log. They have distinct run ids, and each failure falls only within
     its own run's offset.
   - Further tests check that load is on `gate_run`, on a check row and on launch and finish; that a gate with no
     pytest, and a scoped gate that ran nothing, are `unavailable`; and that the recorder's environment names equal
     the runner's.

Acceptance: `python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "junit or per_test or load1 or run_boundary"`
passes (receipt below).

### ADDENDUM 01: the seed and each worker's order

- **1a, the seed.** The runner picks a 32-bit seed (`secrets.randbits`) and passes it in `SELDON_GATE_SEED`.
  - When pytest-randomly is loaded and its option is still `default`, the plugin sets `config.option.randomly_seed`
    before randomly configures (`tryfirst`). That is what `--randomly-seed=<n>` does. Passing the option itself would
    be a usage error, and a red gate, in any project whose interpreter lacks randomly, and the runner cannot know that
    before running.
  - The record reads the seed randomly actually resolved, at `pytest_sessionstart`. pytest-randomly's own header line
    names the same seed (tested).
  - A `gate_command` that sets `--randomly-seed` (or `last`) keeps it, recorded as `{seed: 4242, source:
    gate_command}`.
  - `-p no:randomly`, or no randomly at all, is recorded as `{seed: null, source: randomly_not_loaded}`, never a
    guess.
  - `gate_run.randomly_seed` is `{seed, source}`. Each process's own seed is in `per_test.processes`.
- **1b, the order.** The order file `<…>.p<pid>.order.jsonl` has one row per test with `nodeid`, `worker` (`gw0`,
  `gw1`, …, or `main` without xdist), `ordinal` (the test's position in its worker's run), `outcome`, `duration`,
  each phase's seconds and `ended_at`.
  - The meta file has `workers`, `worker_ids` and the exit status.
  - A gate run without xdist records `workers: 1` (tested).
- **4a, a replay.** A two-worker scratch gate with randomly on records a seed, and a worker and ordinal for every test.
  One worker's node ids are then run in recorded order in one pytest (`-p no:randomly -p no:xdist`). The JUnit
  testcase order of that replay equals the recorded order (tested).

Acceptance: `python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "randomly_seed or worker_order"`
passes (receipt below).

**Known limit.** A `gate_command` that starts pytest with `python -I` ignores `PYTHONPATH`. pytest then stops with
"Error importing plugin". No seldon consumer's gate does this today, and Claude Code's hooks use `-P`, which does
honour `PYTHONPATH`. If one ever does, the recorder needs a different way to load. It must not fall back silently.

## Part B: the dispatcher's locks record their waits and holds

- **One mechanism for all three locks: `seldon/core/dispatch.py:Lease`.** Each `Lease` given a `kind` appends rows to
  the lock journal, `.seldon/lock_journal.jsonl` beside the pass lease (ignored runtime state).
  - The rows are `requested`, then `acquired` or `refused` (refused names `held_by`), then `released`.
  - Each row carries the lock, a `request_id`, the wall time to the microsecond, the `holder` id, the pid, the path
    and, for a worktree lease, its task.
  - `acquired` carries `waited_s` and `released` carries `held_s`, both monotonic.
  - The release row is written before the flock drops, so a release never reads after the next holder's acquire.
  - `acquire_waiting` writes one `requested` row for the whole wait, not one per poll.
- **Which lock is which:**
  - `pass_lease`: a pass's own non-waiting take (`commands/dispatch.py`).
  - `merge_lock`: the pass lease taken waiting by `dispatch_worktree._pass_lease`, which the merge round, `regate` and
    `reconcile-kept` use.
  - `worktree_lease`: the supervisor's lease.
- **Nothing else changes.** A lease with no kind journals nothing: tests, and the filing lock, which is outside this
  task. A journal that cannot be written is reported on stderr and never fails the lock.
- **No timeout changed (step 2).** `merge_lock_timeout_s`, the lease timeouts and `check_timeout_s` are untouched, and
  so is every test's wait.
- **Tests (step 3), in `tests/test_sel094_lock_times.py`, red first.** The first run had 6 failures, each an
  `AttributeError` on `LOCK_JOURNAL_FILE` or `lock_journal_path`; the merge round itself had already merged.
  - One merge round in a scratch project: a real pass and a real detached supervisor running the stub `claude`, using
    the `test_dispatch_parallel` scaffold. Every request of all three locks is `requested`, `acquired`, `released` in
    time order under one holder. The merge lock is acquired and released inside the worktree lease's hold.
  - Unit tests:
    - a hold is journaled;
    - a waiting take against a holder in another process records `waited_s` ≥ 1 s, equal to `acquired` minus
      `requested`;
    - a timed-out wait is `refused` and names the holder;
    - a lease with no kind writes nothing.

Acceptance: `python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "lock_wait or lease_hold"`
passes (receipt below).

## Other files changed

`tests/test_dispatch_serial_transcript.py` now masks the new load fields (`<LOAD>`, `<CPUS>`) and run ids (`<RUN>`).
`tests/fixtures/dispatch_serial_transcript.txt` was re-recorded with `SELDON_RECORD_SERIAL_TRANSCRIPT=1`. The diff is
additive only: the new fields on `dispatch_launched`, `gate_run` and `dispatch_finished`, and the `gate run` line in
the gate log.

## Receipts

- Red first:
  - `tests/test_sel094_gate_records.py`: 13 failed before the runner change (`KeyError` on `per_test` ×5,
    `randomly_seed` ×4, `run_id`, `load1_start` ×2, `load1`).
  - `tests/test_sel094_lock_times.py`: 6 failed before the `Lease` change (`AttributeError` on `LOCK_JOURNAL_FILE` /
    `lock_journal_path`).
- Part A acceptance, `-k "junit or per_test or load1 or run_boundary"`: `10 passed, 4559 deselected in 15.90s`.
- ADDENDUM 01 acceptance, `-k "randomly_seed or worker_order"`: `5 passed, 4564 deselected in 12.73s`.
- Part B acceptance, `-k "lock_wait or lease_hold"`: `9 passed, 4560 deselected in 44.10s`.
- Full suite, `python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6` (Neo4j live):
  - Result: `1 failed, 4560 passed, 8 skipped in 1296.34s (0:21:36)`.
  - The one failure was `tests/test_station001_project_interpreter.py::test_the_negative_control_undeclared_the_same_check_fails_and_the_row_is_todays`,
    which pins a check row's exact key set. It now includes the three load keys, with an erratum in its docstring as
    SEL-043's was. That file then passed alone (`20 passed`).
  - No other file changed after the full run.
- Serial transcript: re-recorded, and both parametrizations pass in the full run.
- `pyflakes` on every changed file: clean, apart from two `dispatch.py` lines already present on main (lazy command
  imports that carry `noqa`).

## Open

- DN-013 section 8 task 2 (computing the look and stop points from these records) is the next task, as the task file
  says. Nothing here reads the new records.
- The filing lock (`filing.filing_lock`) uses the same `Lease` and could be journaled by passing a `kind`. It is not
  one of the three locks Part B names, so it was left alone.
