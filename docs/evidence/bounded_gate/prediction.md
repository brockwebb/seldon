# SEL-293: the prediction, written before any planner code changed

**Date:** 2026-12-24. **Base:** seldon main at `75661e36`. No test was run and no model was called.

## 1. FCT-38's replay, run again as a check

`../factory/docs/evidence/fct38_bounded_gate/replay.py` and `summary.py`, with only their scratch paths changed:

| | FCT-38 | Run again |
|---|---|---|
| Factory: gates, measured median, total | 66, 1,085 s, 19.6 h | 66, 1,085 s, 19.6 h |
| Factory at 250: predicted median, longest | 56 s, 126 s | 56 s, 126 s |
| Seldon: gates, measured median, total | 39, 2,259 s, 26.1 h | 40, 2,298 s, 27.5 h |
| Seldon at 250: predicted median, longest | 40 s, 84 s | 40 s, 84 s |
| Reds with a failing file planned at 250 | 10 of 17 | 10 of 18 |

Seldon has one gate more: a red one of 2026-12-24 17:33 UTC. FCT-38's figures hold.

## 2. The same gates under the rule ADDENDUM 51 states

FCT-38's replay ran whatever the slices and the table chose. The ruling also fills the budget from the rest of the suite
when a cause names no tests (a changed `conftest.py`, a lock file, a project that declares nothing), and it lets only
changed and recently failed test files pass the budget. `tools/predict.py` applies those two rules to every whole-suite
merge gate since 2026-12-12 in four repositories; `tools/table.py` counts its rows.

| Repository | Gates | Measured median, longest, total | Budget | Predicted median, longest, total | Red gates, with a failing file planned |
|---|---:|---|---:|---|---|
| seldon | 40 | 2,298 s, 4,975 s, 27.5 h | 1,000 (its own) | 114 s, 204 s, 1.4 h | 9, 3 |
| factory | 66 | 1,085 s, 1,567 s, 19.6 h | 250 | 75 s, 125 s, 1.3 h | 9, 5 |
| critical-thinking-ai | 58 | 1,209 s, 3,014 s, 23.9 h | 250 | 260 s, 1,080 s, 6.0 h | 6, 2 |
| squiddy | 8 | -, 3,799 s, 1.7 h | 250 | 81 s, 239 s, 0.2 h | 0, 0 |

- **The book's longest gates come from recent failures.** One red gate of 2026-12-22 failed 16 files, and those files run
  in every gate for 24 hours whatever they cost. Its suite also runs in one process, so 250 test-seconds take 250 s.
- **Squiddy has eight gates.** Some of its recorded whole gates took 0 s, because its ledger already covered the tree, so
  no measured median is given.
- **A check on the scale.** Scoped gates measured since 12-12 have a median of 131 s in seldon (55 gates), 63 s in
  factory (368) and 81 s in squiddy (31).

## 3. What is predicted for the first 40 merges after a consumer runs this

"Merge gate" is a `gate_run` with `call_site` `merge_gate`, `regate` or `stop_gate` that is the merge's evidence.

| What | Predicted | Refuted when |
|---|---|---|
| Whole-suite gates before a merge that no task header asked for, every repository whose gate is planned | 0 | any 1 |
| seldon: median, largest | 114 s, 204 s | median over 260 s, or one over 600 s |
| factory: median, largest | 75 s, 125 s | median over 150 s, or one over 400 s |
| critical-thinking-ai: median, largest | 260 s, 1,080 s | median over 400 s, or one over 1,500 s |
| squiddy: median, largest | 81 s, 239 s | median over 200 s, or one over 600 s |
| Escapes: red files on main's whole run that a landed change's gate left out and that were that change's fault | 1 to 2 | 5 or more |

**Where the escape number comes from.** 24 of the 172 gates were red. A failing file is planned in 10 of them. FCT-38 read
seven of the other 14 one by one: two were plain faults of the change, one showed only in some test orders, four were not
the change's. The book's four and three further seldon and factory rows were not read, and are counted here as faults of
the change. That gives at most 10 in 172 gates, or 2.3 in 40, and at least 3 in 172, or 0.7 in 40. With a mean of 2.3,
five or more would come up by chance about one time in twelve.

**The refutation limits** for gate seconds are about twice the predicted median and three times the predicted largest
(less for the book, whose largest is already set by a run of failures). They allow for load, which the replay cannot see.

## 4. What this does not show

- It plans; it runs no test.
- Every repository's tables here are stale by up to eight days. A fresher one selects better.
- After this lands main's whole run comes more often, so fewer files are "not run within 48 hours" than in the replay.
