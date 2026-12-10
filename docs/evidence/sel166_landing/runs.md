# SEL-221 runs: the two sel175 tests red on purpose, then green, and the changed file run 25 times

Written by Claude Code, SEL-221, 2026-12-10, in worktree `fluttering-moseying-dahl`. Neo4j not needed by any run here.

## 1. Red, then green (`red.txt`, made by `red.py` with `perturb_plugin.py`)

Command: `python docs/evidence/sel166_landing/red.py --old 84c7fc21 > docs/evidence/sel166_landing/red.txt`
(exit 0: both old tests red, both new tests green). load1 6.06 at the start.

Each perturbation is factory DIAG-021's (`docs/evidence/diag021/mechanism.py`), one variable, put into the test's own
call of `gate_reach.record` by a pytest plugin. "old" is the file at `84c7fc21` (main before SEL-221); "new" is this
branch's.

| perturbation | test | old | new |
|---|---|---|---|
| `delay`: `say` sleeps 0.2 s, between the recorder's clock start and its first unit (DIAG-021 A1) | wall ceiling | **red**: `assert (True and 0 == 1)`, line 263, 0.98 s (the gate logs of SEL-191 and SEL-166 read exactly this) | green, 3.13 s |
| `slow`: every unit's command first sleeps 16 s, so a unit meant to pass misses the old 15 s timeout (DIAG-021 B1, as a slow start) | retry | **red**: `assert (6 == 4)`, "a failed unit does not take the others down", line 212, 90.94 s (SEL-194's gate log reads exactly this) | green, 37.13 s |

Why the new tests do not see the perturbation:

- **Wall ceiling.** The test replaces `gate_reach`'s `time` with a clock whose `monotonic` moves only when the test
  moves it, and moves it 1 s past the 0.1 s ceiling as the first unit's run returns. No wall time spent before the
  first unit can cross the ceiling, and the second unit's start always sees it crossed. The 0.1 s is unchanged.
- **Retry.** `test_c` errors by a crash the test raises in its run (`RuntimeError: test_c crashed`, the `error` row
  `record`'s `run_batch` writes for a unit whose run raised), not by a timeout. No timeout is lowered for the run, so
  `test_a` and `test_b` run under the file's own `unit_timeout_s` (60 s), the bound every other recording test in the
  file uses, and no unit is meant to meet a bound set to fail another. The 15 s `SLOW_S` is unchanged and still
  drives the scheduled-run test's timeout row; that test's assertions name only `test_c` and the outcome, which hold
  whether or not the passing units also miss it.

## 2. The changed file, 20 times in a row (`repeat20.log`)

Command: `python docs/evidence/sel166_landing/repeat.py --runs 20 --log /tmp/sel221_repeat20.log`
(`python -m pytest tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py -q -p no:cacheprovider`, 20 times).

**20 of 20 passed, 18 of 18 tests each.** 128.0 to 222.4 s a run; load1 at each run's end 6.46 to 44.52. Runs 1 to
9 overlapped section 3's burners.

## 3. The changed file, 5 times under load (`repeat5_loaded.log`)

Command: `python docs/evidence/sel166_landing/repeat.py --runs 5 --burners 4 --log /tmp/sel221_repeat5_loaded.log`
(four `python -c "while True: pass"` processes for the whole loop, killed at its end; 10 cores).

**5 of 5 passed, 18 of 18 tests each.** 163.2 to 178.0 s a run; load1 11.68 to 20.50.

## 4. SEL-166's files, once

Command: `python -m dotenv -f .env run -- python -m pytest tests/test_sel166_private_basetemp.py
tests/test_pytest_tmp_retention.py -q -p no:cacheprovider` → **7 passed in 5.55 s**. `tests/conftest.py` and
`tests/pytest_basetemp.py` (the other two code files SEL-166 changed) are loaded by every run above, all 25 of
sections 2 and 3 included.
