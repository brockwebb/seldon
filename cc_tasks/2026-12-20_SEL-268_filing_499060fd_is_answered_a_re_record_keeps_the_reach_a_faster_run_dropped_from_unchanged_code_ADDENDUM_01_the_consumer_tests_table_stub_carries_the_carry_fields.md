# SEL-268 ADDENDUM 01: the merge gate was red on the branch's own change; the table stub in `tests/test_a_reach_re_record_does_not_hold_a_consumer.py` lacks the new `carried_pairs` and `carry` fields

**Author:** factory OODA-483 (the coordinator's check-in; F-044, DN-003), 2026-12-20.
**Amends:** Part A: adds step 0 (before every other step). The other steps, the Acceptance list and "What not to do" stand.

## Why

This task's first session finished its work and its RESULT on branch `worktree-crispy-questing-noodle` (commit
`ef36ac64`; kept). The dispatcher's merge stopped at 2026-12-20T07:46:37Z `merge_blocked`, reason `regate_red`,
classed `branch` by seldon: `tests/test_a_reach_re_record_does_not_hold_a_consumer.py` failed alone on the merged
tip and passed on main's base. Read from the gate log
(`logs/dispatch/2026-12-20_SEL-268_filing_499060fd_is_answered_a_re_record_keeps_the_reach_a_faster_run_dropped_from_unchanged_code.gate.log`):

    scheduled gate: reach table not_recorded on 591bf84147d3: AttributeError: '_Table' object has no attribute 'carried_pairs'
    FAILED tests/test_a_reach_re_record_does_not_hold_a_consumer.py::test_a_consumer_is_not_held_while_the_reach_table_is_recorded_and_is_held_while_it_is_committed

The cause is in the branch: `record_reach` in `seldon/commands/dispatch_gate.py` now reads `table.carried_pairs` and
`table.carry` from what `GR.table_from_checkpoint` returns. That test (SEL-218) monkeypatches
`table_from_checkpoint` to return a stub `class _Table` that has only `units` and `by_func`, and its stub
`table_from_checkpoint(checkpoint, built, **kw)` already takes the new `previous=` and `tree=` keywords. Nothing on
seldon main changed since the branch's base (`6297d7b5`): no commit touches the test, `seldon/core/gate_reach.py`
or `seldon/commands/dispatch_gate.py`. So the redrive is justified by this addendum, which changes the branch.

## Step 0 (new, first)

1. Run `git log --oneline --all -- cc_tasks/2026-12-20_SEL-268_filing_499060fd_is_answered_a_re_record_keeps_the_reach_a_faster_run_dropped_from_unchanged_code_RESULT.md`
   to confirm the kept branch. If this session runs in `.claude/worktrees/crispy-questing-noodle`, rebase it onto
   main; otherwise cherry-pick `ef36ac64` onto this session's branch. Do not redo the work and do not re-file the
   return to squiddy if the RESULT shows it filed.
2. Give the stub the table's interface, not the code a special case: in
   `tests/test_a_reach_re_record_does_not_hold_a_consumer.py` add to `class _Table` the two fields the real `Table`
   now has, `carry = None` and `carried_pairs = 0` (a re-record with nothing carried). Do not make
   `record_reach` read them with `getattr` defaults: the real `Table` always has them, and a default would hide the
   next stub that drifts.
3. Before committing, list every other test that stubs the table `record_reach` reads
   (`grep -rln "table_from_checkpoint" tests/`) and give each stub the same two fields if it lacks them. Name each
   file you changed in the RESULT under Departures: they are outside this task's Touches line, which a registered
   task cannot change (AD-038-R48); a stub of an interface this task changed is part of the change.
4. Run `/opt/anaconda3/bin/python -m pytest tests/test_a_reach_re_record_does_not_hold_a_consumer.py tests/test_sel268_a_re_record_keeps_reach_a_faster_run_dropped.py -q`
   and every file step 3 changed, and record the summary lines in `docs/evidence/sel268/green_after_addendum_01.txt`.
   Commit, add a short "ADDENDUM 01" paragraph to the RESULT, and go on to the Acceptance list.
