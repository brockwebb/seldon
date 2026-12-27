# RESULT: SEL-333, a release that holds a change's code is read as holding it

**Date:** 2026-12-27. **Outcome:** done, Part A.

A task that names a seldon task in its `Needs seldon` line can now launch on the release built from that task's merge. Before,
it waited until some later, unrelated change to seldon's package had been released.

Recall used: seldon:AD-037-R37, seldon:AD-037-R26, seldon:LESSON-004

**Failure class:** kind:stuck:release_lacks_change | seen before: 3 (squiddy:SQ-285, factory:FAC-678, squiddy:SQ-288) | cause: c20 asks whether the release's commit descends from the commit the merge recorded, but a release is named by the newest commit that touches the package, and a task's merged tip is usually a later commit that touches none (its RESULT and records), so the release built from a merge fails the test for that merge and the task waits for the next unrelated seldon release (record: seldon seldon/release.py:421 and :503; seldon seldon/commands/dispatch.py:372 and :427; seldon .git/seldon/events.jsonl lines 29597, 29907 and 29980; factory docs/evidence/diag046/release_holds_merge.txt) | change: removes the cause | sfv: none (a deterministic comparison of two commits that are named by different rules; no state of the pipeline was lost, invented or superseded)

## The replay

Over the 113 merges seldon's dispatcher has recorded since 2026-12-13 (111 when the task was written):

| | Predicted | Actual |
|---|---|---|
| the release named at a merge holds that merge | all | 113 of 113 |
| the release one package commit older is refused | all | 113 of 113 |
| the release really promoted next after SEL-319, SEL-320 and SEL-325 holds each | 3 of 3 | 3 of 3 (the old test: 0 of 3) |
| each merge against the ten releases before and after it: disagreements with a separate git walk | 0 | 0 of 2,093 pairs |

The hypothesis stands. The first row follows from the rule itself, so the last two are the evidence.
Rows: `docs/evidence/release_named_by_its_package_commit/replay.md`.

## What changed

- **The test** (`seldon/release.py`, `lacking` and `holds`). The needed commit is first named the way a release is named, by the
  newest package commit it reaches, and then the two are compared by ancestry. The paths come from `PACKAGE_PATHS`.
- **A live checkout** read at its HEAD is still compared by plain ancestry, and so is a commit with no package history.
- **The hold's message** also names the package commit the release lacks, when that is not the needed commit itself.
- **The amended ruling:** `docs/design/AD-037_ADDENDUM_21_a_release_holds_a_change_when_it_holds_the_package_as_it_stood_there.md`
  (Amendment 21.1 of AD-037-R37), with its record in the decision register.

**A departure from the task's hypothesis wording.** It asks whether any commit the release lacks touches a package path. The code
does not use that walk: it refuses a release wrongly when the needed commit is a merge that brought the package in unchanged and
the release is later than the merged parent. No merge on record is such a case; a test holds it.

## Tests

- `tests/test_a_task_runs_on_a_release_that_holds_its_change.py`: six new tests, and the fixture has the third commit. Five of
  the six failed before the change (`red.txt` in the evidence folder); the sixth holds what must not change.
- 344 tests in 20 files pass: the two files the task names and the files that read the release or the queue.
- The whole suite was not run; the merge gate selects for this change.

## For factory and squiddy

- **The rule is in the release your own pass runs,** so it takes effect once that release holds SEL-333.
- **squiddy** has no link of its own. seldon's next pass after this merge promotes the release, and squiddy's passes run it from
  then on. After that, a squiddy task that names a seldon task launches on the first pass that starts on the release built from
  that task's merge.
- **factory** is pinned, so it gets the rule when its next trial moves its link to a release that holds SEL-333. After that, its
  task launches once its link is at the release built from the needed merge, or any later one. A trial still has to move it there.

**The number to watch:** the time from that release's promotion to the first full pass of an unpinned consumer that reports c20
ok. It was 23, 45 and 54 minutes or more on 2026-12-26; one pass interval is expected. It can only be read when the next task
with the header arrives.

**Files outside Touches:** the addendum and its decision record, and the prior-art logs that the searches and the note's
verification write.
