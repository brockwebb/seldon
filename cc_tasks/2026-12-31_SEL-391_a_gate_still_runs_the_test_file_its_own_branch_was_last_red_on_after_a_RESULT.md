# RESULT: SEL-391, a gate keeps running the file its own branch was red on until that branch has passed it

**What changed.** A test file that a gate of this branch failed on is now in every later plan of the branch, until a gate of the same branch has run and
passed it. What other branches' gates do in between no longer matters. SEL-387R's fourth Stop round would have run `tests/test_moving.py`.

**What did not change:** the project's last failed files are still read as before. The new files come first inside the budget, never whatever they
cost, and are named in `owed` when they do not fit.

Recall used: seldon:AD-034-R31, seldon:AD-034-R56, seldon:2026-12-31_SEL-387R_sel_387_s_finished_repair_lands_from_its_kept_branch_RESULT
**Failure class:** none | seen before: ten gates in five stores (the task knew of one true case) | cause: as filed, and one more: a branch's own gate that was cut short names no file and empties "the last gate" too | change: removes the cause | sfv: none (a deterministic rule in code)
**Addenda to the task:** none. **Part A:** done. **Date:** 2026-12-31.

## What the replay shows

1,516 scoped gates in five stores, up to 2026-12-31T05:20Z (`docs/evidence/own_red_stays_a_candidate/replay.md`):

| | |
|---|---|
| Gates that passed without a file their branch was still red on | 10: seldon 4, factory 5, squiddy 1 |
| Of those, would now run it | 10 |
| Plans that gain a file | the same 10, 12 files |
| Test-seconds of those files | 679 |
| Growth of the plans | 216; the budget takes these files in place of others |

- **Two were Stop gates on a branch nobody had repaired:** SEL-387R's, and one of factory's on 2026-12-14 (OODA-423). The factory one needed no second
  lane. The branch's own gate before it was cut short, and the merge gate met the same file red 81 seconds later.
- **Eight were the one re-gate that AD-034-R42 gives a branch blocked on main's red.** Each passed without the file the branch had been
  blocked on. Main had been repaired in all eight, so the merges were right.
- **No red reached main this way**, and none of the ten is shown to be the change's own fault. The case the task fears is still not in the record.

My count is higher than the task's three because it reads five stores and any earlier red of the branch. Two seldon gates also came after the
task's reading.

## How a branch is known

By its name, not the task's id. Every recorded gate names its branch, and no name served two tasks or came back after landing. A relaunch starts a new
branch from main, so the old branch's red says nothing certain about it. A kept branch keeps its name through a rebase and its re-gate.

## What was read first

ADDENDA 12, 13 and 62 give no reason against this. ADDENDUM 62 accepts that a branch's own red may be left out when it does not fit, and that
still holds.

## What was built

- `gate_plan.own_reds`, used by the normal plan and by the plan made when git cannot be read. The record gets `always.own_red`.
- `gate_budget.RECENT_RED` takes those files first.
- Amendment 72.1 of AD-034-R31, in ADDENDUM 72 (72 was free), with its register record.
- `tests/test_sel041_gate_plan.py` and `tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py` needed no change.

## Checks

- **Tests first:** 12 of the first 18 cases failed before the change. One more was added for the factory case. All 19 pass.
- **The acceptance tests pass.**
- **The other tests that touch the planner or the gate:** 1,616 tests in 71 files, the acceptance files among them, all pass.
- **The addendum's receipts:** both saved searches pass `seldon prior-art verify` (ledger event `a6020046`).
- **The whole suite was not run,** as the task says.

## Limits

- **A session red on main's fault now stays red**, whatever the other lane does. It is let go after two rounds that changed nothing (SEL-392), and
  R42 re-gates the branch once main is repaired.
- **`seldon gate plan` lists such a file among the tests, but its "first in the budget" line does not name it.** That line is in
  `seldon/commands/gate.py`, outside `Touches`. `--json` shows it under `always.own_red`.

**The number to watch:** gates that pass without running a file their own branch is still red on. Before: 10. Expected: none that `owed` does not name.
`tools/replay.py` beside the evidence prints it for any later time. ADDENDUM 72 section 5 says what would refute the rule. Nobody is assigned to read it.
