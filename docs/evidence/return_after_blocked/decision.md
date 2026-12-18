# SEL-262 decision: which blocked tasks a return may be sequenced after

Answers factory filing `79ef7fd2` (`cc_tasks/2026-12-15_filing_from_factory_a_return_is_sequenced_after_a_blocked_task.md`).
Built in `seldon/core/returns.py` (`block_outcome`, `block_moves_itself`, `latest_open`); asserted by
`tests/test_a_return_is_not_sequenced_after_a_blocked_task_nothing_moves.py`; red run in `red.txt` beside this file.

## The rule

A return is written `After:` the consumer's newest open task that will run (AD-036-R16, AD-029). SEL-052 passed over a
filing and a FUTURE task because a return written after one "waited with nothing saying it would"; SEL-258 and SEL-261
passed over a dated launch wait. This extends that reason to `blocked`:

**A blocked task is a return's predecessor only when the machine lifts its block with no hand on it.** That is two
kinds of block, each named by the rule that lifts it:

| Block (as the graph stores it) | Lifted by | Predecessor? |
|---|---|---|
| dispatcher block (`block_reason` starts `dispatcher: `) whose outcome is in `redrive.AUTO_REDRIVE_REASONS` (`usage_limit`, `interrupted`, `database_unavailable`, `check_unrunnable_wrong_tree`) | the dispatcher's own redrive (AD-038-R2, R53; SEL-040) | **kept** |
| declared block (no `dispatcher:` claim) with `waits_on_external` and a reason opening "waits on" | AD-038-R9, when the waits are met (R55's form) | **kept** |
| `session_failed`, `session_stopped`, `hard_stopped`, `stop_gate_unpassed`, `interrupted_thrice`, `launch_failed`, `return_unfiled` | a hand (`dispatch.held_remedy` names it) | passed over |
| `merge_blocked` (incl. `ungated`) | a hand resolving its Issue, then a redrive | passed over |
| a hold in a person's words, with or without waits; a block with no reason | a hand (Kubernetes `spec.suspend`, AD-038-R55) | passed over |

When the passed-over task was the only open one, `latest_open` returns None and the return is written with no `After:`,
as it already was for a consumer with nothing open.

## The merge block, which the filing asked about

The filing suggested a merge-blocked task with finished work on a kept branch may be a fair predecessor. It is passed
over, for the same reason as the others: `predecessor_unfinished` (c2) holds the return until the predecessor reaches
a terminal state, and a merge block reaches one only when a person resolves what its Issue names and redrives it
(`held_remedy`), or a registered replay lands it (SEL-142), in which case the replay is itself a newer open task and is
chosen. A return applies work another repository has already landed; its `After:` keeps the consumer's queue order, it
is not a data dependency on the blocked branch. Ordering a return behind a block nothing will clear buys no order and
costs the queue (the filing: factory's build queue launched nothing for 0.8 h with FAC-462 and FAC-463 behind
OODA-381, blocked three days by then, until a check-in superseded it at 12:53Z).

## Reading the block

From what the graph stores, never a new parse of prose (task step 4):

- the outcome is the first word after `BLOCK_REASON_PREFIX` in `block_reason` (AD-038-R7), the grammar both of the
  dispatcher's writers use (`commands.dispatch.block_reason`, `dispatch_worktree.unfiled_block_reason`) and that
  `dispatch.held_remedy` already reads;
- declared versus dispatcher is `claimed_by` starting `dispatcher:`, the test `redrive.lift_satisfied_waits` applies;
- a wait block is `waits_on_external` non-empty and `redrive.WAIT_BLOCK_OPENING`, R55's own opening.

The full R55 test (every task the reason names is a recorded wait, `redrive.block_for_waits`) needs a read of the other
graphs for task names. It is not repeated at return time: a "waits on" block whose names are not its waits is kept as a
predecessor, and R9 keeps it as a hold (`dispatch_hold_kept`), which the held ring (AD-038-R36) shows daily. Residual,
recorded: such a return waits behind it until a hand lifts the hold.

`OPEN_STATES` is unchanged; only the choice of predecessor reads the block (the task's "What not to do").

## Prior art

- **Implemented: Apache Airflow trigger rules.** Under the default `all_success`, a downstream task whose upstream
  failed is marked `upstream_failed` rather than left queued behind it (Airflow docs, "DAGs: Trigger Rules"). Here the
  analogue is not to queue the return behind a predecessor that will not finish. **Departure:** Airflow fails the
  downstream; a return does not depend on the blocked task's output, so it is re-sequenced to the next live task
  instead of failed. Cited as recorded in the task and the filing; not re-read in this session (the task declares
  `Network: none`).
- **Internal, extended:** SEL-052 (FUTURE, filings), SEL-258 and SEL-261 (dated waits) pass over an open task nothing
  will run; AD-038-R2 and R53 (`AUTO_REDRIVE_REASONS`), AD-038-R9 and R55 (wait blocks versus holds) are the rules
  that say which blocks lift themselves; Amazon SQS dead-letter redrive and Kubernetes `spec.suspend`, already cited in
  `seldon/core/redrive.py`, are the two halves: a block the system redrives, and a hold only its setter clears.
