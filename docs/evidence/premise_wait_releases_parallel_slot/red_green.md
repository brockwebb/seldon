# SEL-137: red before the change, green after

Test file: `tests/test_premise_wait_releases_parallel_slot.py` (6 tests, real `seldon dispatch once` passes against a
scratch repository and the per-process test database; launches start real detached supervisors running the stub
`claude`; zero model calls).

## Red: the test file run against main before the change (`910f2e6a`)

Recipe: `git archive 910f2e6a | tar -x -C /tmp/sel137_red`, the test file copied in, then
`PYTHONPATH=/tmp/sel137_red python -m dotenv -f <primary>/.env run -- python -m pytest
tests/test_premise_wait_releases_parallel_slot.py -q -p no:randomly -p no:cacheprovider` from `/tmp/sel137_red`.
Result: **6 failed in 101.53 s**.

| Test | Failure on main | What it shows |
|---|---|---|
| `test_a_waiting_premise_gives_its_slot_to_the_task_deferred_behind_it` | `assert 0 == 1` on the launch count; output `waiting <w>: premise_waiting ...` then `nothing launched: every task this pass would launch has a false premise` | FAC-173's stall reproduced: the task deferred (overlap) behind the waiting one was never reviewed or launched |
| `test_a_waiting_premise_and_an_unrelated_task_are_both_reviewed_and_the_unrelated_one_launches` | `KeyError: 'outcome'` (the launch assertions before it held) | the unrelated task already launched on main (kept so); the record carried no outcome |
| `test_every_eligible_premise_waits_nothing_launches_and_the_record_says_premise_waiting` | the `premise_waiting` records named fewer tasks than the three that wait | `w2`, deferred behind `w1`, was never reviewed |
| `test_the_serial_pass_records_its_outcome_too` | `KeyError: 'outcome'` | no outcome field |
| `test_a_pass_that_evaluates_nothing_records_why` | `KeyError: 'outcome'` | a STOP-file pass recorded nothing |
| `test_the_outcome_set_is_closed` | `AttributeError: ... no attribute 'PASS_OUTCOMES'` | no closed set |

## Green: after the change (`d8bbd36c`)

`python -m dotenv -f <primary>/.env run -- python -m pytest tests/test_premise_wait_releases_parallel_slot.py -q
-p no:randomly` in the task worktree: **6 passed in 66.23 s**.

The dispatcher test files that exercise the passes touched here (`test_sel065_seven_filings.py`,
`test_dispatch_parallel.py`, `test_dispatch_serial_transcript.py`, `test_dispatch_stuck_and_journal.py`,
`test_friction001_reconcile.py`, `test_dispatch_parallel_held.py`) ran 81 passed, 1 failed before the commit; the one
failure was `test_a_project_with_no_dispatch_block_is_left_alone`, which reads "uncommitted changes under seldon/"
while the change is uncommitted (the known trap). The full suite's result is in the RESULT.
