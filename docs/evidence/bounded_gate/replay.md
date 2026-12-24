# SEL-293: the new planner over the gates that ran whole

**Date:** 2026-12-24. **Code:** this branch. **Gates:** every `merge_gate` and `regate` record of tier `full` since
2026-12-12 in four repositories, 172 in all: the same rows `prediction.md` counts. No test was run.

`tools/replay.py` plans each gate at its own commit, on that commit's own `dispatch` block, with the events recorded
before it. `tools/table.py <scratch> replay` prints the figures. `predict.py` had imitated the ruling before the code
existed; `replay.py` calls the code.

## 1. Predicted beside actual

"Measured" is what the gate took. "Predicted" is `prediction.md`. "Planner" is what the new code plans, in seconds a gate
would take at that gate's own ratio of wall time to test time.

| Repository | Gates | Measured median, longest, total | Budget | Predicted median, longest, total | Planner median, longest, total | Whole now | Red gates, with a failing file planned: predicted, planner |
|---|---:|---|---:|---|---|---:|---|
| seldon | 40 | 2,298 s, 4,975 s, 27.5 h | 1,000 | 114 s, 204 s, 1.4 h | 114 s, 204 s, 1.4 h | 0 | 9: 3, 3 |
| factory | 66 | 1,085 s, 1,567 s, 19.6 h | 250 | 75 s, 125 s, 1.3 h | 75 s, 125 s, 1.3 h | 0 | 9: 5, 5 |
| critical-thinking-ai | 58 | 1,209 s, 3,014 s, 23.9 h | 250 | 260 s, 1,080 s, 6.0 h | 260 s, 1,080 s, 6.0 h | 0 | 6: 2, 2 |
| squiddy | 8 | not given, 3,799 s, 1.7 h | 250 | 81 s, 239 s, 0.2 h | 81 s, 239 s, 0.2 h | 0 | 0: 0, 0 |

- All 172 plans are bounded, all 172 name at least one cause in `owed`, and none is empty (the smallest runs 5 files).
- **The agreement shows the code does what the prediction assumed. It does not show the prediction is right.** Both use
  the same table costs and the same wall-to-test ratio. The first 40 merges test it (`prediction.md` section 3).
- The number of planned files is the same in 128 of the 172. In the other 44 the seeded shuffle filled the budget with
  other files; the seconds agree.

## 2. The causes

Counted once per cause per gate; a gate can have several.

| Cause in `owed` | seldon | factory | critical-thinking-ai | squiddy |
|---|---:|---:|---:|---:|
| `coverage_map_stale` | 69 | 120 | 0 | 9 |
| `no_slices` | 0 | 0 | 58 | 0 |
| `coverage_forced` | 17 | 1 | 0 | 1 |
| `gate_config_changed` | 6 | 7 | 0 | 1 |
| `conftest` | 3 | 3 | 0 | 1 |
| `full_path` | 1 | 0 | 0 | 2 |
| `budget` (files with a claim to run that did not fit) | 21 | 1 | 1 | 3 |

A table made by another recorder and also too old counts twice under `coverage_map_stale`.

## 3. The red gates

24 of the 172 were red. A failing file is planned in 10. The other 14 would have merged and been found by main's whole
run, which the merge itself now brings forward. `prediction.md` section 3 says which of them were the change's fault,
as far as anyone has read them.

## 4. Limits

- The replay plans with today's recorder. Tables recorded by an earlier one are therefore stale here as they were then
  or more so. They still choose the tests.
- critical-thinking-ai had no `gate` block at those commits. It has one since CTAI-154 landed today, with a table and
  `failure_window_s: 0`, so its real gates should be shorter than this row.
- Costs are sums of recorded seconds. Load on the machine is not in them.
