# SEL-208 evidence: the scheduled run comes due by the reach table's age

Written by Claude Code, SEL-208 (`cbbc822a`), 2026-12-09 (times UTC). The ruling is AD-034 ADDENDUM 35
(`docs/design/AD-034_ADDENDUM_35_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_holds_new_launches_once_the_table_is_stale.md`).

| file | what it holds | made by |
|---|---|---|
| `due_replay.txt` | both rules at each of 204 passes, 2026-12-07T05:33:47Z to 2026-12-09T12:00Z; the gates' forks and the table age each met, as it was and under the rule | `tools/due_replay.py` |
| `tools/schedule_replay.py`, `tools/passes.py` | DIAG-008's two tools, copied unchanged (DIAG-008's evidence is not edited) | DIAG-008 |
| `base_probe.txt` | the base code (`a0586e88`) on the test file's shapes (a) and (b): not due, and the pass launches, as the task predicted | `tools/base_probe.py` |
| `tests_red_on_base.txt` | the test file run on the base code: 14 failed, 0 passed | pytest |

## How to re-run

The store is `<git common dir>/seldon/events.jsonl`; the pass logs are the primary checkout's
`logs/dispatch/seldon_dispatch.20261208T102953Z.log` (12-01T16:10Z to 12-08T10:29Z) and `logs/seldon_dispatch.log`.
From the repository (the tool asks git for main's reflog and commit times in the tree it is run from):

    python docs/evidence/sel208/tools/due_replay.py <store> 2026-12-07T05:33:47Z 2026-12-09T12:00:00Z \
        38a53fb045... <rotated pass log> <current pass log>

`tools/base_probe.py <worktree>` needs the base code on `PYTHONPATH` (check out `a0586e88` in a scratch tree).

## What it found

- The rule first fires at **2026-12-08T02:42:57Z** (predicted 02:37:46Z by the wall clock; on the planner's clock the
  table turned 24 h old only when main's head was a commit made after 02:36:47Z). 23.9 h before the table went stale:
  the prediction holds; not refuted.
- R38's rule as it stood was due on **0** of 97 passes with no session in flight in the window: no run was due and
  missed. It was never due.
- Of 40 gates in the window, **9** forks met a table past `max_age_s` as it was; **0** under the rule (largest age met:
  91,276 s against 172,800).
- The hold would have held **0** passes: in this window the run comes due a day before the table is stale.

Limits: after the first firing the record is counterfactual (the run's lease time, about 5,640 s, is modelled by
landing the simulated table that much later; the sessions and passes that came after are the record's). Sessions in
flight on a pass that printed no `running` count are read from the store's `dispatch_launched` and
`dispatch_finished` records (a launch with no finish for two days is not counted).
