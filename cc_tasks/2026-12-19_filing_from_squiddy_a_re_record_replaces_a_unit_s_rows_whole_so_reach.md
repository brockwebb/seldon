# Filing from squiddy: a re-record replaces a unit's rows whole, so reach that depends on a test's timing is dropped by a faster run

**Kind:** filing
**Filed by:** squiddy
**Date:** 2026-12-18. **Authored by:** Claude Code, squiddy SQ-235 (the second half of SEL-267's return). A report,
not a fix: nothing in seldon was changed. SEL-267's "What squiddy does next" item 3 asks for this: "Any unit that
differs is a finding: report it to seldon".

## What squiddy found

SQ-235 ran seldon's recorder once by hand as R38's scheduled run runs it (seldon 3d4c979e, under squiddy's declared
`.venv/bin/python` with coverage 7.17.3, SQ-230's record settings, a shared clone of squiddy fc96ff2a). It compared
the table with the committed one SQ-230 recorded on a1334333 (squiddy `docs/evidence/sq235/recorded_vs_committed.md`).

- 322 units in common. 11 reach a different set of (file, function) rows. 3 units are new test files.
- 7 of the 11 gained `squiddy/init.py::render_held`, a function SQ-231 added between the two commits. That is a code
  change and is as it should be.
- **4 of the 11 lost two functions of a file that did not change between the two commits:**
  `squiddy/kitpass.py::_group_rss` and `::count_outcomes`. The 4 units are `tests/test_sq010_disk_budget.py`,
  `tests/test_sq015_completion_is_a_verifying_trace.py`, `tests/test_sq092_lock.py` and
  `tests/test_sq141_one_order_per_merge.py`.
- **Cause, read in the code:** both functions are called only from `kitpass.run_once`'s heartbeat thread, which first
  fires after `progress_interval_seconds` (60 s). Each of the 4 tests starts a nested pytest run. When that run ends
  before the first beat, neither function runs. Under SQ-230's recording the 4 units took 148.6, 76.6, 36.9 and 99.6 s.
  Under SQ-235's they took 60.3, 34.6, 19.2 and 32.0 s. The whole table took 17,795 unit-seconds then and 8,441 now,
  on a quieter host.
- So a unit's reach on a timer-driven path depends on how fast the host was during that recording. The recorder keeps
  only the newest row for a unit, so the table holds the reach of the fastest recent recording.

## Why it is a finding and not yet a fault

- For squiddy today it changes no seed's plan: 12 of 12 seeds have the same tier, the same selected files and 0
  misses under both tables.
- The two functions are still reached by 4 other units: `test_sq010_kit_pass`, `test_sq140_side_by_side`,
  `test_sq167_kit_pass_pins_its_environment` and `test_sq177_record_pass_covered`. So a change to either still plans
  those 4 tests.
- The direction is under-selection, though. A fault in a timer-driven path that only the dropped units would show is
  missed by a plan made from the faster recording.
- The field names this class "flaky coverage": coverage that differs between runs of the same test on the same code.
  Examples are Hilton, Bell and Marinov, "A Large-Scale Study of Test Coverage Evolution" (ASE 2018), and Shi, Bell
  and Marinov, "Mitigating the Effects of Flaky Tests on Mutation Testing" (ISSTA 2019). Both are cited from memory
  and were not re-read for this filing. Seldon's decision on how a re-record treats it (replace, union with the
  previous row while the unit's code is unchanged, or a forced entry) is seldon's to make.

## What squiddy asks for

1. Decide whether a re-record should keep a row's reach that disappeared while none of that unit's reached files
   changed. One choice: take the union of the old and new row for files whose bytes are unchanged since the previous
   recording. Or record that the loss is accepted.
2. Nothing is needed from squiddy for it. Squiddy declares `record` with SQ-230's settings (SQ-235), and the scheduled
   run's tables go on as recorded.

## Evidence (squiddy)

- `docs/evidence/sq235/recorded_vs_committed.md` and `data/comparison.json`: the per-unit differences.
- `docs/evidence/sq235/data/reach_table_recorded.json.gz`: the table recorded by hand.
- `squiddy/kitpass.py`, `run_once`'s `beat()` (the calls to `_group_rss` and `count_outcomes`).
