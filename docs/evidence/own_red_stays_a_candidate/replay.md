# SEL-391: gates that passed without a file their own branch was still red on

**What was run.** `tools/replay.py` over the event stores of seldon, factory, squiddy, arnold and critical-thinking-ai, from each store's first
gate (2026-11-21 at the earliest) to 2026-12-31T05:20Z. It reads and writes nothing, and runs no test. It asks this branch's own `gate_plan.own_reds` and
`gate_budget.apply`, so it tests the code that will run.

## What it shows

1. **Ten scoped gates passed without running a file that their own branch had failed on and not passed since.** All ten would now run it. In
   each, the file was no candidate at all; none had been left out by the budget.
2. **It costs little.** Ten plans in 1,516 gain a file. Their 12 files cost 679 test-seconds. The plans grow by 216, because the budget takes these
   files in place of others. No plan goes over its budget for them.
3. **In two of the ten the branch had not been repaired**, and both were Stop gates:
   - seldon `966b15f0`, SEL-387R, the case of the task. Another lane's pass had emptied "the last gate".
   - factory `d1546bd8`, OODA-423 on 2026-12-14. **Here no other lane was needed.** The branch's own gate before it was cut short and named no
     file, so "the last gate" held no red. The commit was the one that had been red six times. The merge gate met the same file red 81 seconds later.
4. **The other eight were the re-gates of AD-034-R42**: the one new gate a blocked branch gets once main is repaired. Each passed without the
   file the branch had been blocked on, because main's closure had ended and nothing else named the file. Main had been repaired in all eight, so
   each merge was right, and nothing in the gate's record showed it.
5. **No red reached main this way.** The next whole run of main passed the file in every case that has had one. The last two gates (03:09Z and 03:17Z on
   2026-12-31) have had none yet; two later Stop gates passed the file.
6. **None of the ten reds is shown to be the change's own.** Nine were main's. squiddy's block was classed `unshared`, and main passed its files after
   the branch landed. The case the task fears, a branch's own fault that passes both gates, is still not
   in the record.

**What would have refuted the rule:** a plan pushed over its budget by these files, or a store where they are a large share of what gates run.

## Against the task's own count

The task found 59 gates after a red one in seldon and three that passed without the file. This count differs for three reasons:

- it reads all five stores, and any earlier red of the branch, not only the gate just before;
- two more seldon gates have passed that way since (`a53bc762` and `338694f7`);
- the gate of 2026-12-07 is not in it. Its file, `docs/evidence/sel183/tools/per_test.py`, was renamed before the gate that passed.

## Which key: the branch's name, not the task's id

- Every recorded gate of a change names its branch. No branch name served two tasks, and none was gated again after it had landed.
- 66 tasks used more than one branch. A relaunch starts a new branch from main, so the earlier branch's red says nothing certain about the new tree.
- A task-id key would have added a file to seven more plans, where another branch of the task was red. In six the file passed the next time any
  gate ran it. In the seventh (`e32c45ea`, 2026-11-27) it was red in runs by hand two days later.
- A kept branch keeps its name, through a rebase and through its re-gate, so its reds stay with it.
- A finished branch that a new task replays (SEL-387R did that for SEL-387) is a new branch under either key.

## Limits

- **A red of main's holds the session's gate red too.** SEL-387R's fourth Stop round would have been red again on a fault it could not repair. Since
  SEL-392 such a session is let go after two rounds that changed nothing, and AD-034-R42 re-gates the branch once main is repaired.
- **The plans are made again, not read.** Each uses the gate's own candidates, table, settings and history, with today's budget order.
- **Test-seconds are the reach table's**, which run slower than a gate's clock (SEL-329).
- **The rule was built first and replayed after.**

## The tables

| Repository | Gates of changes | Scoped | Planned with an own red open | Plans that gain a candidate | Test-seconds of those files | Plans that change | Test-seconds planned, before to after | Passed without running an own red | of those, would now run it |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| seldon | 454 | 327 | 26 | 4 | 435 | 4 | 3,984 to 3,993 | 4 | 4 |
| factory | 1200 | 850 | 55 | 5 | 207 | 5 | 1,326 to 1,533 | 5 | 5 |
| squiddy | 181 | 173 | 5 | 1 | 37 | 1 | 250 to 250 | 1 | 1 |
| arnold | 125 | 103 | 12 | 0 | 0 | 0 | 0 to 0 | 0 | 0 |
| critical-thinking-ai | 187 | 63 | 0 | 0 | 0 | 0 | 0 to 0 | 0 | 0 |

| Gate | Task | Outcome | Own red that was no candidate, or that a passing gate did not run | Seconds | Was | Would now run |
|---|---|---|---|---:|---|---|
| seldon 2026-12-14T04:35:52 merge_gate 79733be8 | bf91b948 | pass | `tests/test_dispatch_serial_transcript.py` | 173 | no candidate | yes |
| seldon 2026-12-14T04:35:52 merge_gate 79733be8 | bf91b948 | pass | `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py` | 32 | no candidate | yes |
| seldon 2026-12-31T01:50:46 stop_gate 966b15f0 | b9199b6d | pass | `tests/test_moving.py` | 77 | no candidate | yes |
| seldon 2026-12-31T03:09:38 merge_gate a53bc762 | 2c276466 | pass | `tests/test_moving.py` | 77 | no candidate | yes |
| seldon 2026-12-31T03:17:43 merge_gate 338694f7 | be7c70c1 | pass | `tests/test_moving.py` | 77 | no candidate | yes |
| factory 2026-12-14T04:39:22 stop_gate d1546bd8 | f26ca9c7 | pass | `tests/test_factory_code_selection_coverage_map.py` | 49 | no candidate | yes |
| factory 2026-12-14T04:53:47 merge_gate 95dadd6e | f8b6a600 | pass | `tests/test_factory_code_selection_coverage_map.py` | 49 | no candidate | yes |
| factory 2026-12-14T04:54:59 merge_gate ddbdd1e2 | 3603175b | pass | `tests/test_factory_code_selection_coverage_map.py` | 49 | no candidate | yes |
| factory 2026-12-14T04:56:02 merge_gate 8c5a472e | f26ca9c7 | pass | `tests/test_factory_code_selection_coverage_map.py` | 49 | no candidate | yes |
| factory 2026-12-16T02:41:14 merge_gate 9a62cee9 | cfac7b37 | pass | `tests/test_fac179_tool_written_files.py` | 10 | no candidate | yes |
| squiddy 2026-12-26T17:59:08 merge_gate 054cf640 | c7488419 | pass | `tests/test_l001_openalex_admin.py` | 9 | no candidate | yes |
| squiddy 2026-12-26T17:59:08 merge_gate 054cf640 | c7488419 | pass | `tests/test_serve.py` | 28 | no candidate | yes |

Plans that a task-id key would have given a file the branch key does not: seldon 4, factory 0, squiddy 3, arnold 0, critical-thinking-ai 0.
