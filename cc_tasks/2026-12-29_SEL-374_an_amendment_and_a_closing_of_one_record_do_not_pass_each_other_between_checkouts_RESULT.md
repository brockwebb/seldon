# RESULT: SEL-374, an amendment and a closing of one record do not pass each other between checkouts

1. **One branch can no longer amend a record that another branch closes, in either order** (F-02). The second of the two is refused when it writes, and nothing is written.
2. **A worktree removed, or a pending record numbered, while the registers are read no longer ends the look** (F-05).
3. **Two tests on main fail for another reason.** I filed them and did not fix them (last section).

**Task:** `cc_tasks/2026-12-29_SEL-374_an_amendment_and_a_closing_of_one_record_do_not_pass_each_other_between_checkouts.md`. There were no addenda.
Recall used: seldon:AD-033-R17, seldon:AD-034-R80, seldon:2026-12-28_SEL-359_two_tasks_that_each_add_a_decision_record_run_side_by_side_the_registe_RESULT

## The decision on the other order (item 2)

**A closing is refused while another checkout holds an amendment that main has not numbered.** The red test stands as the review wrote it. A report at the merge would block a task that is already finished; a refusal at the write meets a session that can still act.

- **It will be rare.** The registers of seldon, squiddy and factory hold 22 closings and 963 amendments.
- **I added one exception.** An amendment main has already numbered refuses nothing, because the closing can only come after it. Without this, a branch cut earlier could never close the record.
- **A new record that names the record in `amends` counts as an amendment**, in both orders.

The ruling is AD-033-R18, in `docs/design/AD-033_ADDENDUM_06_an_amendment_and_a_closing_do_not_pass_each_other.md`, with its register record and an amendment of AD-033-R17.

## The reading (item 4)

- A file that is gone is listed again while its checkout stands. A checkout that is gone holds nothing.
- A file with the wanted id in its name that is listed and cannot be read now refuses the write. Before, a broken YAML file was passed over and its id was given out.
- Main is read after the branches, and pending records before numbered ones. Records move that way, so one that lands during the look is still met.

## What was checked

| Check | Result |
|---|---|
| The new test file before the change | 13 of 15 failed; 2 of those 13 only because my fixture lacked a field |
| The new test file after the change (the task's check) | 15 passed |
| Every test file that names `seldon.core.decisions`, with the two the task names | 190 passed, 2 failed; both also fail on an untouched copy of main |
| The two test files the task names, again after the ruling was recorded | 38 passed |
| `seldon decision check` | clean |
| The look on seldon's own register, 730 records | about 1 s for a closing, under 0.4 s for an amendment |

The rows of F-02 and F-05 are `fixed` with their new tests, both Issues are updated, and `red_tests_queued.py` is gone because no test was left in it.

## What is left

- **A branch whose worktree is gone and that was not merged is not seen.** If it is merged later, its amendment can still follow a closing, and the merge does not check for that. ADDENDUM 06 says so.
- **An abandoned worktree with a pending amendment keeps its record open** until it merges or is removed. The refusal names the file.
- **The number to watch** is amendments that stand after a closing of their record: 0 in the three registers today.
- **Red on main, not from this task:** two tests in `tests/test_sel063_part_a.py`. SEL-370 made `history` a required argument of recall's `_touch_hits`, and the test's call lacks it. The fix is one argument. The file is outside this task's Touches, and it is not in this branch's gate plan. Filed as an Issue, "two recall tests call _touch_hits without history".
