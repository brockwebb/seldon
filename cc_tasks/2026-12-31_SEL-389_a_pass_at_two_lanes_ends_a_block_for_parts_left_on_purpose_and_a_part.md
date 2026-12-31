# SEL-389: a pass at two lanes ends a block for Parts left on purpose, and a Part another open task carries is not called done

**Status:** proposed
**Author:** REVIEW-031 (a dispatched session that did not write the reviewed code), 2026-12-31, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748
**Found in:** seldon:docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/review.md#F-01
**Failure class:** none (no failure is recorded; two red tests show the faults) | seen before: first | cause: the steps before the queue is read are written out in both passes, and SEL-386 added `_settle_left` to the serial one only; a `lands` edge is counted for every missing Part (record: docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml F-01, F-02) | change: removes the cause | sfv: unclassed
**Governing:** AD-037-R39 (`docs/design/AD-037_ADDENDUM_24_a_part_left_on_purpose_is_told_from_one_forgotten.md`). F-01 needs no new decision. F-02 narrows one sentence of it: see step 3.
**Prior art:** this repository's own: `evaluate_queue` and `pass_alarms`, each made one function for both passes after the same kind of drift (AD-038-R46), and SEL-155, which found `_auto_redrive` missing from the parallel pass. Followed; no departure.
**Spend:** est. 250k tokens. Basis: judgment: one shared function and one rule in one function, with their red tests written; the two pass functions have to be read whole.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, tests/test_a_left_part_is_settled_at_every_number_of_lanes.py, docs/design/AD-037_ADDENDUM_24_a_part_left_on_purpose_is_told_from_one_forgotten.md, docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/
**Parts:** A 1.0.

Read first: `findings.yaml`, `red_tests_queued.py` and `reviewer.md` in `docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/`. Find each function by its name: line numbers are those of `f0f92bf2`.
Follow the fixing-a-fault skill.

## Part A: both passes settle left Parts, and each Part is judged by its own carrier

Move the tests of `red_tests_queued.py` into `tests/test_a_left_part_is_settled_at_every_number_of_lanes.py` and run them red: three fail, and the two at one lane pass.

1. F-01 (`dispatch._pass`, `dispatch_worktree.pass_parallel`): `_settle_left` is called by the serial pass only. Seldon, factory, squiddy, arnold and
   critical-thinking-ai run at two lanes, so there a block for a left Part never ends, and a carrying task that comes after the blocked one is
   refused `predecessor_unfinished`: each waits on the other.
2. Repair the cause, not only the missing call: one function holds the steps both passes run from the sweep to the OODA step, and both call it. The
   parallel pass's own step (`_commit_shared`) keeps its place. Neither pass's order of steps changes, apart from the added one:
   `tests/test_dispatch_serial_transcript.py` holds the serial one.
3. F-02 (`dispatch_worktree.settle_left_parts`): when Part B names an open task and Part C has none, the block asks for a task with `**Lands:**`. When
   that task completes, Part B is called done by it too, and the block ends with that written as its reason. While a Part's named carrier is open or done, a `lands`
   edge says nothing of that Part; when the named one has ended undone, or none was named, the edge counts as today. Say so in one dated
   sentence under section 5 of the addendum. If the governed-document rules want the ruling itself amended, do that by their form.
4. Run the tests the changes touch, with `tests/test_a_part_left_on_purpose_is_told_from_one_forgotten.py`, `tests/test_dispatch_serial_transcript.py` and
   `tests/test_dispatch_parallel.py`.
5. Set the rows of F-01 and F-02 in `findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with `evidence:`), keep `task:`,
   remove `red_tests_queued.py`, and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_left_part_is_settled_at_every_number_of_lanes.py -q -p no:cacheprovider` passes.

**This task may not:** count a left Part as complete, end a block a person has written over, or edit a file in another repository.
