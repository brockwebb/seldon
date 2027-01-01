# RESULT: SEL-396, three readings no longer trust a record they cannot rely on, and two messages now say why

**All five findings are fixed, each with a test that failed first.** No branch can merge on less than before; two of the changes make a branch wait or
run one more file.

| Finding | Before | Now |
|---|---|---|
| F-01 | A gate that passed with uncommitted files took the branch's red file off its list | Such a gate answers no red. What it fails on is still a red |
| F-02 | Another checkout's pending record that could not be read was skipped, so a record it amends could be closed | The closing is refused, and the message names the file |
| F-03 | A red run of main with no commit, or one not on main, was passed over, and the branch's only re-gate was spent | The branch waits until main's next whole run settles it |
| F-04 | A merge refused over a red scoped gate was said to have deferred its gate | The refusal says the gate had not passed, and on which files |
| F-05 | `seldon gate plan` did not say why it ran a branch's own red file | It prints them as "this branch's own red" |

Recall used: seldon:AD-034-R31, seldon:AD-034-R34, seldon:AD-034-R42, seldon:AD-033-R18, seldon:2026-12-31_SEL-390_a_branch_blocked_on_main_s_red_is_re_gated_once_those_files_pass_on_main_RESULT, seldon:2026-12-31_SEL-392_filing_de071b38_is_answered_when_a_refused_stop_round_changed_nothing_RESULT
**Failure class:** none | seen before: first | cause: as filed | change: removes the cause | sfv: unclassed
**Addenda to the task:** none. **Part A:** done. **Date:** 2026-12-31.

## How often this happened

F-01 and F-03 have not happened in the record. Of 2,180 gates of changes in five stores, five ran on a dirty tree, and none of them answered a
red of its branch. All 18 red whole runs on main name a commit that is on main. So neither fix changes a past plan. I did not count F-02 and F-04.

## What to know about the changes

- **F-03 also holds back a branch that repairs main** (Amendment 63.1), which the finding did not name. That rule asks that the branch passed every
  file main is red on, and for such a run this is not known. The task says the block waits, so it waits under both rules.
- **The merge round's verdicts are the same** (F-04). One function now gives the cause in words, and the yes-or-no answer is read from it.
- **The ruling** is Amendment 72.2 of AD-034-R31, in section 6 of ADDENDUM 72, with its register record. F-02 and F-03 needed no new ruling.

## Checks

- **Tests first:** the six moved cases failed before the change. The new file has 12 tests and all pass.
- **The tests the change touches:** 353 tests in 25 files pass, the four files the task names among them.
- **The addendum's receipts:** `seldon prior-art verify` passes (ledger event `12a9319b`).
- **The findings record:** F-01 to F-05 are `fixed` with their new tests, their five Issues are updated, and the record's `check` is OK.
- **The whole suite was not run.** F-06's test is still red in `red_tests_queued.py`, as it should be until SEL-397.

**The number to watch:** gates on a dirty tree that passed a file their branch was still red on. Before: none. `count_dirty_and_unplaced.py`, beside the
findings record, prints it in two seconds. Nobody is assigned to read it.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
