# SEL-293: every way a merge gate becomes whole at `75661e36`, read from the code

| # | Path | Where | After ADDENDUM 51 |
|---|---|---|---|
| 1 | `no_slices`: the project declares nothing | `gate_plan.plan` | owed; every test file is a candidate |
| 2 | the reach table is too old, off the branch's history, undated, made by another recorder or with other `copies` | `gate_reach.load` | owed; the table still chooses |
| 3 | the table is missing or unreadable | `gate_reach.load` | owed; every test file is a candidate |
| 4 | `conftest`: a `conftest.py` changed | `plan` | owed; the test files under it are candidates |
| 5 | `conftest_imports_deleted` | `_deleted_tests` | as 4 |
| 6 | `full_path`: a lock or project file changed | `plan` | owed; every test file is a candidate |
| 7 | `coverage_forced`: the table itself or a `forced` glob changed | `plan` | as 6, after what the slices and the table say of the path |
| 8 | `coverage_forced: new top-level entry` | `plan` | as 6 |
| 9 | `unmatched`: no slice and no table for the path | `plan` | as 6 |
| 10 | `slice_tests_missing` | `plan` | as 6 |
| 11 | `gate_config_changed` | `plan` | as 6 |
| 12 | `main_red` named no failed file | `plan` | as 6 |
| 13 | `plan_failed`: git refused, or no merge base | `unplanned`, `_stop_gate_plan` | as 6 |
| 14 | the Stop gate deferred a full plan, so the round asks `full=True` | `dispatch_worktree._merge` | only a tier the task's header asked for is deferred |
| 15 | `**Gate:** full` in the task's header | `task_requests_full` | unchanged: this is the one that stays |
| 16 | `seldon gate run --full` by hand | `commands/gate.py` | unchanged: no merge calls it |

Whole in effect, though the tier says scoped:

| # | Path | After ADDENDUM 51 |
|---|---|---|
| 17 | R56 runs its always-run set "whatever it costs" | only changed and recently failed test files do |
| 18 | every file counts as not run within We once main's run is overdue | bounded |
| 19 | every test file outside the table runs | bounded |
| 20 | no `budget` is declared, so a plan is as wide as its selection. Factory's is such a project; seldon's widest selection in the replay was 22,116 of 25,342 test-seconds | the default budget applies |
| 21 | a table that is not trusted and that no path needs is dropped, and the budget with it | the budget still costs files by it |
| 22 | a test file with no known cost counts as 0 s, so any number of them fit | costed from main's newest per-test record, else at the mean |

Not changed, and why:

| # | Path | Why |
|---|---|---|
| 23 | `gate_record.at: merge`: the declared record is every merge's gate | no project declares it (read 2026-12-24 in every repository but hazbrief-mcp, which this task does not open). A project that does has asked for it |
| 24 | a slice's `marker:` tests and `commands` | the project declared them for those paths; the planner has no cost for either. No project read declares one |
| 25 | a gate command that is no pytest call on a test directory (`make ci-local`, `bash ... && make gate-task`) | there is nothing to choose from. The record says `unbounded` and why |
| 26 | a release trial (AD-037-R34) | not a merge gate; ADDENDUM 51 section 4 |
