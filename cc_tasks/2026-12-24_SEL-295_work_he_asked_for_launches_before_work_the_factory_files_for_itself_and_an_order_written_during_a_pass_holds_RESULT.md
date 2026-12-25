# RESULT: SEL-295, work he asked for launches first, and an order written during a pass is kept

**Work he asked for now launches before work the factory files for itself, in every repository.** Finished work waiting to
land and a fix for a fault that has recurred still go ahead of it. Replayed over the last 14 days, the wait that 80% of
his factory tasks stay under falls from 3.2 h to 2.0 h, and the longest from 11.3 h to 5.0 h. For other work in factory that
80% wait goes from 12.8 h to 13.1 h.

**A `precedes` edge written while a pass runs is now kept by that pass.** It holds the task put behind, says so in one
line, and evaluates the queue again.

Recall used: seldon:2026-12-06_SEL-162_a_fix_for_a_fault_that_has_recurred_launches_ahead_of_other_work_as_a_class_named_once_in_configuration_RESULT, seldon:AD-038-R40, seldon:2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85_RESULT, seldon:LESSON-003, seldon:LESSON-004

**Addenda read:** ADDENDUM_01, all three items followed. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## Part A: the class

| Repository | Whose | Launched | Median, h | 80th percentile, h | Longest, h |
|---|---|---:|---|---|---|
| factory | he asked | 49 | 0.5 to 0.3 | 3.2 to 2.0 | 11.3 to 5.0 |
| | the rest | 190 | 1.6 to 1.7 | 12.8 to 13.1 | 166.7 to 166.9 |
| critical-thinking-ai | he asked | 23 | 0.3 to 0.3 | 2.9 to 2.1 | 6.6 to 6.0 |
| | the rest | 40 | 1.5 to 1.5 | 4.8 to 5.5 | 386.1 to 386.1 |

Seldon and squiddy do not change. The prediction was written first and held; the stop condition (other work's 80th
percentile up by more than half) was not met. The full table and the replay's limits are in
`docs/evidence/asked_first/replay.md`. FCT-38's hand-written edges are part of what happened, so they are in today's order.

- **Who counts.** A task whose author line opens with a thread he speaks in. Only the opening is read, so a check-in that
  quotes him is not one. The default list is in `seldon/core/asked_first.py`, and `dispatch.asked_first` changes it.
- **What the narrow pattern would have missed:** 26 files in the window, 21 tasks and 5 filings. Most use `**Author:**`, not
  `**Authored by:**`; five are "a Claude app thread"; one is "factory coordinator, Desktop thread".
- **On everywhere.** This class and the recurring-fault class need no line in `seldon.yaml`. `asked_first: false` and
  `recurring_fix_first: false` turn them off.
- **Shown.** `seldon dispatch status` has an `order:` line for each candidate. A pass prints one `order:` line when any task goes ahead
  of filing order, and one under each launch.
- **The count in the task's "Why".** The event store agrees with ADDENDUM 01: seven tasks stood ahead, not nine.

## Part B: an order written during a pass

The claim reads the task's unfinished predecessors again, by the same rule the queue uses. The serial pass, a build launched
beside a check-in, and the parallel pass all evaluate the queue again when one has appeared. The lane's look makes the same
check, launches nothing, and looks again at its next tick, which is one poll away.

Eight of the nine tests failed before the change (`docs/evidence/asked_first/red.txt`). The ninth is the control: a `writes`
edge orders nothing, so it holds nothing.

## Choices to know about

- **The author decides, not the kind of task.** I read "a diagnosis is never one" as a diagnosis that wrote the task. So
  DIAG-034 and DIAG-035, which a Desktop thread wrote because he asked, are in the class.
- **A thread's own follow-up counts as his,** even when the line names no word of his. The task's rule says so.
- **An order across repositories is not read again at the claim.** Only `precedes` edges in the same graph are.
- **His tasks can still be held** by the recurring-class hold (AD-034 ADDENDUM 36), like any ordinary build.
- **A held claim writes no `dispatch_refused` event,** because factory counts those as refusals. The pass's log has the line.

## Records

AD-034 ADDENDUM 52, with AD-034-R70 (the order) and AD-034-R71 (the claim) as pending records, numbered at merge.

## Tests

- The task's two files pass: 21 tests for the order, 9 for the claim.
- I ran 38 neighbouring files, in parts. Two tests needed a change, because they read the source of `_pass` and
  `pass_parallel` for a call that now sits in `_launch_first` and `_launch_planned`:
  `tests/test_sel075_parallel_ruling.py` and `tests/test_sel040_addendum_files_and_launch_premises.py`. Both are outside the
  Touches line. Every neighbouring file passes with that change.
- The serial transcript was re-recorded. It differs from the old one by one `order: first_filed` line for each of its two launches.
- The whole suite was not run here. The merge gate selects and runs the tests for the change.

## For factory

- The number to watch is the 80th percentile of filing to first launch for his tasks, 14 days, from
  `docs/evidence/asked_first/replay.py`: 3.2 h before, 2.0 h predicted. Refuted if it does not fall, or if other work's grows
  by more than half.
- The repositories pinned to a release get this at their next promotion.
- `dispatch.recurring_fix_first` in factory's `seldon.yaml` now repeats the default and can be deleted.
