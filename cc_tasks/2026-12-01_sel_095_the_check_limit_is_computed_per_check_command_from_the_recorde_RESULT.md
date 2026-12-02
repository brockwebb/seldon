# RESULT: SEL-095, the check limit is computed per check command from the recorded check durations, with a look before a stop, and a check that wraps a longer ceiling is never cut below it

**Task:** `cc_tasks/2026-12-01_sel_095_the_check_limit_is_computed_per_check_command_from_the_recorde.md` (task
`3599df8e`; no addenda were filed). **From:** factory FAC-159, DN-013 sections 4 and 8 task 2.
**Ruling:** AD-034 ADDENDUM 23, rules AD-034-R50 to R53
(`docs/design/AD-034_ADDENDUM_23_a_check_limit_is_computed_from_its_recorded_passes_with_a_look_before_a_stop.md`).
The four accept records are pending in `docs/decisions/register/pending/` and get their numbers at the merge
(AD-033-R12).

Recall used: seldon:2026-10-20_LOOP-001_stop_hook_no_progress_rule_RESULT, seldon:AD-034-R11

(LOOP-001's RESULT said that a record written in a worktree is pending and is numbered at the merge, so the rulings
were registered from here. AD-034-R11, the round fingerprint, is why a limit stop gets a fingerprint that is stable
from round to round. Without it, two rounds stopped at the same limit would never read as no progress. The squiddy
R-122, R-236, R-260 and R-268 hits and AD-034-R21 share words only. MODEL-002 did not bear on this task.)

## First step

- Premise (seldon sessions grant): `cost_manager.py status --project seldon --unit seldon_sessions --stop-only`
  printed "inside", 6,817,903 of 23,000,000 remaining.
- Part A step 0: factory DN-013 is on factory's main. The file exists, factory is on `main`, and it was added by
  `3f8ebd8`.
- Read in full: DN-013 (all sections), `docs/evidence/fac159/worked_stops.md`, `core/stations.py`'s limits and
  LOOP-001's rule, and squiddy's `kit/ledger/passes.jsonl` (read only; 109 rows, 70 `kit_suite_pass` with
  `passed: true`).

## What was built

**Part A: the computed limit** (`seldon/core/check_limits.py`, new):
- **Category** (DN-013 4.1): the repository (the primary checkout's directory name), the kind `check`, and the
  command with masks applied. Paths, ids (`SEL-095`, `REVIEW-006-F1`, UUIDs), hashes and dates are masked. No catch-all
  class exists: a command with no history has n = 0.
- **Samples**: the passing rows of `stop_gate` and `dispatch_regated` records in the event store, in time order.
  - A row that timed out, was stopped by the limit (`limit_reason`) or failed is never a sample (Karn).
  - For a kit pass, the ledger's passing passes are also samples, timed `started_utc` to `finished_utc`. A ledger pass
    that one of the check's own samples spans (by SEL-094's `started_at`/`ended_at`) is not counted twice.
- **Look**: RFC 6298 with K 4, alpha 1/8, beta 1/4 and a 1 s floor. With n = 0 the look is `check_timeout_s`.
- **Stop**: `2 x longest` at n >= 20. Below 20 it is `max(check_timeout_s, 2 x longest)`.
- **Nesting** (step 5): a command matching `nested_ceilings` is never stopped below its ceiling. The default matches
  `squiddy.kitpass record-pass` and `squiddy kit record-pass`. The ceiling is read from `squiddy/kit.yaml`
  `wall_clock_ceiling_seconds`, in the check's tree first and then the primary checkout. A ceiling that cannot be read
  is recorded on the limit as `nested_error`.
- **The Stop hook** (`dispatch._stop_hook_limit`): its timeout is `max(stop_gate_timeout_s, sum of every check's stop
  + the scoped gate's timeout)`. A raise is recorded at launch as `stop_hook_limit_raised`, with the reason.
- **Constants** (step 6) are config: `dispatch.stations.check_limit`, `check_limits.CHECK_LIMIT_DEFAULTS`, each with
  its basis. They are validated at load, and an unknown key refuses.
- **Wiring**: the Stop gate (`stations.stop_gate`) and the re-gate (`dispatch_worktree.run_task_checks`) run each
  check under its computed limit.

**On the record as found**, the kit pass check computes n = 70, look 10,247 s and stop 21,668 s. That is DN-013
section 6's worked stop, and the 10,800 s ceiling is under it.

Computed read only against squiddy's own config and store for REVIEW-006-F1 itself (`/tmp` probe, nothing written):
- squiddy now sets `check_timeout_s` 9,000 and `stop_gate_timeout_s` 9,600 in its `seldon.yaml`;
- the task's `review_findings.py` check has no recorded pass, so its stop is that hand limit, 9,000 s;
- the kit pass's stop is 21,668 s;
- the hook would launch at 30,669 s, raised from 9,600 s.

**Part B: the look before the stop** (`stations._run_watched`, used when a limit is given):
- **Signs of life.** Each output line timestamps the check's progress.
- **Alive and moving.** The check is kept, and the next look comes after twice the previous wait, capped at the stop.
  If it is still moving at the stop, it is stopped as `limit_stop`.
- **Not moving.** No output line for the gap stop or longer: stopped as `limit_hang`. The gap stop equals the point to
  stop until gaps are recorded.
- **Dead** (it ended between the wait and the look): its exit is its reading.
- **What is stopped.** The whole process group is killed.
- **Rows.** Each look is a `limit_look` event with DN-013 4.3's fields:
  - when, repository, kind, category, the limit's name and its `file:line` (`site`);
  - elapsed, look, stop and gap stop, with the n, SRTT, RTTVAR and basis they came from;
  - pid, alive, the age and text of the last output line, and load1;
  - the verdict and the action;
  - in the Stop gate and the re-gate, also `task_id`, `part` and `call_site`.
- **Outcome row.** A check that had a look ends with a `limit_outcome` row: passed, failed or stopped, with seconds,
  looks and `max_gap_s`.
- **A stop.** It is a failed check row with `timed_out` and `limit_reason`, and its tail names the reason, the limits
  and the category. The re-gate records it as `check_failed`.

## Departures from the task, each grounded

1. **The stop backs off after limit stops** (R50). Each `limit_outcome` stop of a category since its last pass doubles
   the stop. This is RFC 6298 sections 5.5 and 5.7 (Karn's algorithm), the half of Karn's rule the task did not state.
   Without it, a lasting slowdown would stop every run at the same bound, and the category could never pass again.
   DN-013 does not decide what follows a stopped run.
2. **The stop is never below the look.** The stop is where the look's back-off ends, so it takes the look's 1 s floor
   (RFC 6298 section 2.4). Without this, a category of 3 ms checks would get a 6 ms stop.
3. **Premise and first-article checks keep `check_timeout_s`.** The task names the Stop-gate and re-gate records as the
   samples. AD-038-R27 counts premise timeouts by its own rule. Changing premises was not asked for, and "change no
   other limit" applies.
4. **The outcome row is written only for a check that had a look** ("an outcome row closes the look", DN-013 4.3).
   Every check's duration is already in its `stop_gate` or `dispatch_regated` row. One outcome row per check would add
   about 1,500 rows that carry nothing new.
5. **The gap stop is the point to stop**, as the task says, until gaps are recorded. Each outcome row now records
   `max_gap_s`, so DN-013's `S_gap = 2 x longest gap` can be computed by a later task.
6. **Tests were not written first.** The task asked for red first; I wrote the implementation before the tests. Red
   was shown afterwards: the test file was run against an archive of the base commit (`94e575b9`), and it fails at
   collection with `ImportError: cannot import name 'check_limits' from 'seldon.core'`.

## Tests

- **Test file:** `tests/test_sel095_check_limit.py`, 30 tests.
- **Part A**, the `check_limit`, `computed_stop` and `nesting` tests:
  - 25 passes give the RFC 6298 look and a stop of 2 x max;
  - one pass gives a look of 3R;
  - 3 passes give `max(hand, 2 x max)`, both ways;
  - n = 0 gives the hand limit;
  - killed, stopped and failed runs are not samples;
  - re-gate rows are samples, in time order;
  - masking;
  - the back-off and its reset;
  - the stop is never below the look;
  - config validation;
  - a kit pass is never stopped below its ceiling, with or without samples;
  - ledger samples, and no double count;
  - an unreadable ceiling is recorded;
  - the default regex matches the kit pass and nothing else;
  - the hook limit's sum, the launch settings and `stop_hook_limit_raised`;
  - the Stop gate passes each check its computed limit.
- **Part B**, the `limit_look` tests (all run real subprocesses):
  - a slow check that prints is kept and passes, and writes its rows;
  - a silent check is stopped as a hang;
  - a check still moving at its stop is stopped as slow;
  - a stop's fingerprint repeats across rounds;
  - a check that ends before its look writes no rows;
  - a streamed check logs its lines and `EXIT=limit_hang`;
  - the Stop gate writes `limit_look` and `limit_outcome` to the event store, and the pass becomes the next sample.

## Receipts

- `check: python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "check_limit or computed_stop or nesting"`:
  31 passed, 4,568 deselected (on commit `c9eb1926`).
- `check: python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "limit_look"`: 7 passed, 4,592
  deselected (on `c9eb1926`).
- **Full suite** (`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -n 6`,
  the gate command, before the commit): 4,585 passed, 8 skipped, 1 failed, in 18 min 53 s.
  - The one failure was `test_dispatch_stuck_and_journal.py::test_a_project_with_no_dispatch_block_is_left_alone`. It
    asserts that "committed" is absent, and it read "uncommitted changes under seldon/" because the tree was not yet
    committed. After the commit it passes (1 passed).
  - After that run, the default kit-pass regex was widened to `squiddy kit record-pass`, and its parametrized test
    was added. That change was re-run in `test_sel095_check_limit.py` (30 passed) and in both acceptance checks above.
- **Before the full suite**, 15 related files were run: stations, milestones, first articles, premises, the re-gate,
  the stop-hook gate, SEL-017, SEL-040, SEL-041, SEL-065, SEL-072 and SEL-077. Result: 183 passed, 1 skipped.
- **Prior art**: `seldon prior-art verify` on the addendum printed PASS, exit 0 (sha256 `14d88354c4ea`). The library
  receipts are from factory-kg, which holds `rfc6298`, `jacobson1988congavoid`, `hayashibara2004phi` and
  `berndt2024timeoutflakiness`. The shared library's hits were off topic, as DN-013 found.

## What is open

- **squiddy's kit pass tasks** (REVIEW-006-F1 and others) can now pass the Stop gate, once squiddy's dispatcher runs
  this build. Nothing in squiddy was written.
- **The first look rows** are the measurement DN-013 section 7 asks for, to check the multiples (4, 2) against.
- **The gap stop** (`2 x longest gap`) can be computed once enough `limit_outcome` rows carry `max_gap_s`.
- **Risk: a Stop hook raised to about 8.5 hours.** For REVIEW-006-F1 the hook would be 30,669 s. Of that, 9,000 s is
  squiddy's own hand `check_timeout_s` on a check with no recorded pass: data may loosen the hand limit but never
  tighten it. A hang is stopped at its gap stop, which today is each check's stop. DN-013 section 10 leaves a cap to
  the operator and recommends none.

## Spend

About 0.25M tokens at the Parts' declaration, against an estimate of 1.2M.
