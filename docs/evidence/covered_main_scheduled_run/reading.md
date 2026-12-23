# SEL-275 step 1: what each function does with a covered head

Written by Claude Code (SEL-275), 2026-12-22. Lines are at the task's base, `303b1cc4`. A covered head is a main whose
tree, over the project's `tree_paths`, a line in the ledger already records. On it squiddy's record command exits 0 and
appends nothing (its R-352).

| function | base lines | what it does with a covered head |
|---|---|---|
| `gate_record_rule.scheduled_reading` | 89 to 107 | Looks only at the lines the command appended for main's head commit. There are none, so line 103 returns `fail`, `no_line`. It is given no ledger, so it cannot tell a covered head from an unrecorded one. |
| `gate_record_rule.coverage_decision` | 110 to 139 | The merge round's rule. Walks the lines newest first, and the first whose commit has the tip's tree (the ledger and the housekeeping left out) decides: a pass is `covered`, a fail is `recorded_fail`. No such line is `no_line`. For a covered head it answers `covered`. |
| `gate_record.coverage` | 247 | Reads the ledger as the tip carries it and asks `coverage_decision`, comparing trees over `tree_paths`. Only `dispatch_worktree._coverage` called it. The scheduled run did not. |
| `dispatch_gate.run_record` | 233 to 276 | Runs the command, reads the appended lines (258) and calls `scheduled_reading` (259). With no line it writes `reason: no_line: the command appended no line` (265) and returns `ok: False`. |
| `dispatch_gate.run_scheduled` | 410 | On `ok: False` it skips `record_reach` (445), so an old reach table stays old. It then records the run `fail`, and with no closure open it rings `main_red` and opens the Issue (485). |
| `dispatch_gate.maybe_run` | 538 | Asks `scheduled_due`, then `table_age_due` (548). Both count a scheduled run of any outcome, so the false red also stopped the table's re-record from being tried again for `full_every_s`. |

So the merge round and the scheduled run asked different questions of one ledger. The filing's reading is confirmed.

## Who else reads a scheduled run's record

- `gate_plan.main_red`, `scheduled_due`, `_scheduled_recently` and `full_gate_age` read its call site, outcome and time.
- `gate_budget.ran_tests` reads a pass whose step kind is `gate_record` as every test file having run then
  (AD-034-R57 as amended by 44.3). A covered run ran none, so its step has its own kind, `gate_record_covered`.
- `check_limits.store_history` does not read `gate_run`, so a covered run's 0.4 s does not shorten the command's limit.

## Hypothesis (fixing-a-fault), written before the change

- **Predicted.** Both recorded runs read as a pass. A newest line that is a fail, a tree no line covers, and a command
  that did not pass all stay red. A covered run costs a few git calls and no test run.
- **Refuted if** either recorded run stays red, or any of those three cases turns green.
- **Actual.** As predicted: `replay.md`, `red.txt`, `green.txt`.
- **What to watch.** Scheduled `gate_run` records whose `gate_record.reading` is `no_line` beside
  `gate_record.gate.outcome` `pass`: 2 of 5 before the change, and each one after it is a command that passed on a tree
  its ledger does not hold.
