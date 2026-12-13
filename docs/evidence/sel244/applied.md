# SEL-244: what factory's FAC-403 return asked of seldon, and what was found applied

Read 2026-12-13T09:08Z from the live record. The raw readings are `state.txt` (commit, job, log, ignore rule and the
filing's graph state) and `primary_readings.txt` (every line of factory's kept reading, one row each). The graph
read uses SEL-164's `docs/evidence/sel164/tools/filing_state.py`, unchanged, run from `/tmp`.

## 1. The change is on factory's main and its job is reading

- `git -C factory merge-base --is-ancestor 71ba5461 main` exits 0.
- `com.brock.factory-pages` is loaded (`launchctl list`, last exit 0; `StartInterval` 300).
- `factory/state/machine_reading.jsonl` in factory's primary holds 6 lines, 08:29:19Z to 09:01:49Z, each with no
  errors, eight top processes, `fseventsd` pid 576 at 5.4 to 5.5 MB, and swap 11,822,820,229 of 12,884,901,888 bytes
  used (11.0 of 12.0 GiB, as FAC-403 reports it). The pages' log has one `machine_reading: read at` line per reading.
- The file is gitignored in factory (`.gitignore:91`), so the primary stays clean.

The readings are 387 to 399 s apart, not 300 s. The job's `StartInterval` is 300 s; the spacing is that of the
pages' builds. So the onset a growth is dated to is within about 6.5 minutes, not five. That still dates a growth to
the hour, which is what the filing asked. The reading's own staleness level (`stale_minutes: 15`) is above this
spacing, so it raises nothing by itself. Both are factory's settings, and nothing here changes them.

## 2. The filing is closed

| artifact | state | carried |
|---|---|---|
| `b36776b5` filing from seldon (DIAG-008), the file-events process grew to 22 and 24 GB | `completed` | `closed_by_return: seldon:cc_tasks/2026-12-13_SEL-244_…`, `closed_by_task: factory:a9d3c552-…` (FAC-403) |
| `a9d3c552` FAC-403 | `completed` | `answers_external: factory:b36776b5-…` |

`cc return` closed it when it filed this task (AD-036-R17).

## 3. The return's three answers, and seldon's part in each

1. **Kept reading over time.** Applied in factory and running (section 1). Seldon holds no copy; the series is
   factory's `state/machine_reading.jsonl`.
2. **What made it grow.** Deferred by the return to the first growth the reading dates: a check-in that sees the
   `[machine]` item for `fseventsd` at WARNING (2 GB) files the read-only diagnosis. Nothing is filed now. The
   diagnosis will read seldon's event store over the dated hours, as DIAG-008 did (`docs/evidence/diag008/tools/`).
3. **The 2026-11-18 replacement.** Not put to the operator. A pid change in the reading dates any later one.

No seldon code, test, configuration or decision is asked for, and none changed. The return's document line belongs
to factory's `docs/architecture.md`, which FAC-403 owns.
