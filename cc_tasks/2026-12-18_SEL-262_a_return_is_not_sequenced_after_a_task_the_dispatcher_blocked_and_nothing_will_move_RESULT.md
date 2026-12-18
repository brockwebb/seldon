# RESULT: SEL-262, a return is not sequenced after a task the dispatcher blocked and nothing will move (filing 79ef7fd2 answered)

**Task:** `cc_tasks/2026-12-18_SEL-262_a_return_is_not_sequenced_after_a_task_the_dispatcher_blocked_and_nothing_will_move.md`
**Date:** 2026-12-18
**Answers:** seldon:79ef7fd2

Recall used: seldon:2026-12-15_SEL-258_filing_6321c318_is_answered_a_return_is_not_sequenced_after_a_task_whose_premise_waits_for_a_later_date_RESULT, seldon:AD-038-R55, seldon:2026-12-13_SEL-235_filing_ad57d4de_is_answered_a_declared_block_is_lifted_by_its_satisfie_RESULT

(SEL-258's test shape, a stand-in driver over real task files, is the new test's; AD-038-R55 and SEL-235 gave the
wait-block versus hold split the decision keeps.)

## What was done

- **Decision** (`docs/evidence/return_after_blocked/decision.md`): a blocked task is a return's predecessor only when
  the machine lifts its block with no hand on it: a dispatcher block whose outcome is in
  `redrive.AUTO_REDRIVE_REASONS` (`usage_limit`, `interrupted`, `database_unavailable`, `check_unrunnable_wrong_tree`),
  or a declared block with cross-project waits whose reason opens "waits on" (AD-038-R9, R55). Every other block is
  passed over: `session_failed` (the filing's OODA-381), `session_stopped`, `hard_stopped`, `stop_gate_unpassed`,
  `interrupted_thrice`, `merge_blocked`, `return_unfiled`, a hold in a person's words, a block with no reason.
- **Merge block** (the filing's question): passed over. It reaches a terminal state only by a person resolving its
  Issue and redriving, or by a registered replay landing it (that replay is itself a newer open task and is chosen).
  A return's `After:` keeps queue order; it is not a data dependency on the blocked branch.
- **Prior art:** implements Airflow's trigger-rule idea (a downstream is not left queued behind an upstream that will
  not finish), departing in that the return is re-sequenced, not failed, because it does not consume the blocked
  task's output. Cited as recorded in the task and filing; not re-read here (`Network: none`). Internal: SEL-052,
  SEL-258, SEL-261, AD-038-R2/R53/R9/R55.
- **Build** (`seldon/core/returns.py`): `block_outcome` reads the dispatcher's outcome from the stored `block_reason`
  in the writers' grammar (`dispatcher: <outcome>...`, the reading `held_remedy` already makes); `block_moves_itself`
  applies the decision from `block_reason`, `claimed_by` and `waits_on_external`; `latest_open`'s query returns those
  three and the state, and skips a blocked row that does not move itself. `OPEN_STATES` is unchanged.
- **Test first:** `tests/test_a_return_is_not_sequenced_after_a_blocked_task_nothing_moves.py`, 12 tests. Red run:
  8 failed, 4 passed (`docs/evidence/return_after_blocked/red.txt`; the 4 that passed are the kept cases and the
  SEL-052/SEL-258 unchanged cases, which held before the change).

## Verification

- New test, SEL-052 (`tests/test_sel052_returns.py`), SEL-258 (`tests/test_a_return_is_not_sequenced_after_a_dated_wait.py`)
  and SEL-261 (`tests/test_a_premise_wait_with_a_time_is_read_to_that_time.py`): **50 passed**. `test_sel052_returns.py`
  with the new test under `.env` credentials: 17 passed.
- `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`: 29 passed (the new test reads no source as text,
  so no `source_readers` entry is needed).
- Acceptance, as written: `test -f docs/evidence/return_after_blocked/decision.md` exit 0; the new test file, 12 passed.
- The whole suite was not run (the merge gate selects it).

## Residuals, recorded

- A declared "waits on" block whose named tasks are not its recorded waits is kept as a predecessor; R9 keeps it as
  a hold (`dispatch_hold_kept`) and the held ring shows it. The full R55 name check needs the other graphs and is not
  repeated at return time.
- Existing returns are not re-sequenced.

## For factory

0. Before acting on this, check that the code is merged:
   `grep -q "def block_moves_itself" ../seldon/seldon/core/returns.py`. That checks a function name, never a commit
   sha, because the dispatcher rebases.
1. Filing 79ef7fd2's question: a blocked task is now a return's predecessor only when the machine lifts the block
   itself: a dispatcher block it redrives on its own (`usage_limit`, `interrupted`, `database_unavailable`,
   `check_unrunnable_wrong_tree`), or a declared block written for its cross-project waits ("waits on ..."). A task
   blocked `session_failed` (OODA-381's case), any merge block, a stop-gate or hard stop, and a hold in a person's
   words are passed over to the next open task, or no `After:` when none is open. The decision and its reasons are in
   seldon's `docs/evidence/return_after_blocked/decision.md`.
2. Existing returns are not re-sequenced. A return already written `After:` such a block still needs a check-in to
   move it, as OODA-455 did. Once this is merged, factory's check-in rule for a return behind a blocked task may be
   kept as a watch or retired; that is factory's call. A new return written `After:` a `session_failed` block would be
   a defect in this change.
