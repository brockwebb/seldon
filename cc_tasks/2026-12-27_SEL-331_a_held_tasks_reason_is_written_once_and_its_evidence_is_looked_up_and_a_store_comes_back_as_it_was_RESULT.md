# RESULT: SEL-331, a held task's reason is written once, its evidence is looked up, and a store comes back as it was

The four findings are fixed. A held task's block reason no longer changes on every pass or when its consumer's checkout is
missing, a stored gate record is checked before a merge counts on it, and `cut-over --back` commits a store that was tracked.

**Task:** `cc_tasks/2026-12-27_SEL-331_a_held_tasks_reason_is_written_once_and_its_evidence_is_looked_up_and_a_store_comes_back_as_it_was.md` (no addenda). **Date:** 2026-12-27. **Part A** is done.

Recall used: seldon:2026-12-26_SEL-326_the_newest_gate_is_the_merges_evidence_an_emptied_test_file_is_red_and_a_file_left_behind_is_on_record_RESULT, seldon:2026-12-26_SEL-323_a_project_whose_event_store_git_ignores_keeps_what_its_sessions_record_RESULT, seldon:AD-034-R41, seldon:AD-038-R7, seldon:AD-040-R5, seldon:LESSON-004

## F-01: the reason is written once

`unfiled_block_reason` returns exactly the text that is stored, so a cut that ends in a space is no longer read as a change.

## F-03: a consumer that cannot be opened changes nothing

- The pass says it on its output and writes nothing. The next pass reads the consumer again, and completes the task if it can.
- `seldon cc complete` and `seldon_cc_complete` still refuse with a message. Both are tested with the checkout moved away.
  The task names `seldon_task_complete`; there is no tool of that name, and `seldon_cc_complete` is the one that asks.
- A header that does not resolve is still a refusal, and is still written as the reason.
- **Included:** a consumer whose `seldon.yaml` names no database counts as one that cannot be read.
- The merged finish is unchanged: a consumer that is not there still blocks the task there, as its docstring says.

## F-04: a `gate_recorded` event is looked up

- A finish that names one the store lacks is refused, and so is one that did not pass.
- "Passed" is the event's newest line for the commit the evidence names, not the command's exit code. The merge round decides
  on that line, and a command can exit 0 after writing a failing one.
- Tested on what `record_pass` really writes, passing and failing. A ledger's line is still not read.

## F-05: a store comes back as it was

- `--back` reads what the store was from the cut-over's own commit. A tracked store is committed again although an ignore rule
  matches it; an ignored one comes back ignored.
- **If the ignore rule was removed in the meantime,** the store is committed, because leaving it out would leave the tree dirty.
- The dry run says the same as the act, and the help of `--back` states both cases.
- If git's history cannot be read, both refuse with a message and change nothing.

## How often it has happened

Never, in the two stores read, seldon's and squiddy's (`docs/evidence/held_reason_and_store_back/count.py`, `count.txt`): no
block reason written again unchanged, and no merge resting on a `gate_recorded` event. F-03 and F-05 were not counted.

**The number to watch:** the first of those two counts. It should stay 0.

## Tests

- `tests/test_sel331_a_held_tasks_reason_and_evidence.py`: 21 tests. Before the fix, 12 of the first 20 failed (`red.txt` in the
  evidence folder); the other 8 hold what must not change. The last test was added after the fix, for the unreadable history.
- 735 tests in 33 neighbouring files pass. After that run only the dry run's refusal message changed; the new file and the two
  cut-over files were then run again and pass (42). SEL-323's tests are unedited.
- The whole suite was not run; the merge gate selects for this change.

## The review's record

F-01, F-03, F-04 and F-05 are `fixed` in `findings.yaml`, and their four Issues are updated. `red_tests_queued.py` keeps only
F-02's test, still red, for SEL-332.
