# RESULT: SEL-328, a merged task held for its return completes on the pass that finds the return filed

**The hold now ends by itself.** When a task merged and was blocked only because its answer could not be delivered, the
dispatcher's next pass completes it once the answer is filed. It also closes the filing the task answered. No session is started.

**The replay shows it on the three held squiddy tasks.** SQ-180, SQ-183 and SQ-267 all complete on a copy of squiddy, and their
three filings close, as predicted.

**The three are still blocked in the real squiddy.** I did not touch them. Squiddy's own pass completes them once the release that
holds this is `current` there. That is the reading that shows the fix holds.

**Done: Part A.**

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-26_SEL-328_a_merged_task_held_for_its_unfiled_return_is_completed_by_the_dispatch.md`. No addendum.
**Failure class:** kind:return_unfiled | seen before: 13 (seldon:SEL-106, seldon:SEL-112, seldon:SEL-113, seldon:SEL-115, squiddy:SQ-180, seldon:SEL-116, seldon:SEL-124, squiddy:SQ-190, ...) | cause: nothing re-read a `return_unfiled (merged)` block when its return was filed, and `merged_finish` asked a full gate of a merge that `merge_completion` accepts at the finish (record: docs/evidence/return_filed_completes/red.txt) | change: removes the cause | sfv: T5
Recall used: seldon:AD-034-R41, seldon:AD-034-R26, seldon:2026-12-24_SEL-293_no_merge_gate_falls_back_to_the_whole_suite_what_the_planner_cannot_judge_runs_a_bounded_set_RESULT, seldon:LESSON-004

## The rule

AD-034-R41 is amended by ADDENDUM 59. A merge the dispatcher recorded is judged as it was at the finish, so a scoped gate counts.

| Case | Before | Now |
|---|---|---|
| Merged on a scoped gate or a scoped pass record, return filed | refused | completes |
| Merged on a Stop gate that deferred its gate to the merge round (SEL-132) | refused | refused |
| Merged without one of its Parts | refused | refused |
| The merge commit is no longer on main | refused | refused |
| Blocked again after that finish, for another reason | full-gate merges were admitted | refused |
| The return is still not filed | refused, by the full gate | refused, and the refusal says so |

- **What REVIEW-001 F-03 protects is kept.** It is about a scoped gate of main's own tree, which selects no test. That check is
  unchanged. A merge's gate was planned from the branch's own change.
- **A refused block says today's refusal.** The reason is rewritten only when it changes.
- **A block a person wrote is never touched.**

## Tests

- The new file: 13 passed. All 13 failed before the change, by a pass and by `seldon cc complete`.
- SEL-125's file: four cases asserted the old refusal. They now assert the completion, or the exclusion that is still ruled.
- 48 neighbouring test files (dispatcher, returns, gates, holds): 1,072 passed. The files closest to the change passed too, after one
  of them was pointed at the moved function.
- The whole suite was not run; the merge gate selects its own tests.

**Files outside Touches:** `seldon/commands/dispatch.py` (both passes call the step), `seldon/core/dispatch.py` (the ring no longer
asks for a return that is filed), `tests/test_no_gate_runs_under_the_filing_lock.py` (it patched a function that moved), and the
prior-art ledgers.

## The number to watch

Tasks blocked `return_unfiled (merged)` whose return is filed for longer than one pass: 3 on 2026-12-26, expected 0 after the
release. Record: `docs/evidence/return_filed_completes/replay.md`.

## For factory

**Nothing to build:** the hold ends by code in seldon; the next check-in only reads that squiddy's three tasks completed.

**Your three questions in `454661b4`:**

1. **Can a pass complete the task, with no session? Yes.** It closes the filing first, then completes the task.
2. **On what evidence?**
   - A merge on evidence the round still accepts: yes, it is read as it was at the finish.
   - A merge on evidence since ruled short: a full gate of an older head does not count. No task is held for that reason now, and
     since SEL-293 the round runs its own gate in that case, so no new one should be. The four seldon tasks you named are no longer
     blocked.
3. **Can `e05db53f` be answered with it? Its two tasks are, by the first half of 2.** Its option 2 was already built by SEL-266:
   `seldon gate main` runs squiddy's own record command, and squiddy's store holds 13 passing full `gate_run`s. I see nothing left to
   build for it. It is still `proposed`, because this task could return only one filing.

**What becomes of the three tasks:**

| Task | Its return | In the replay | Filing that closes |
|---|---|---|---|
| SQ-180 | CTAI-073 | completed | `1fd5bf30` |
| SQ-183 | CTAI-074 | completed | `5a9496cb` |
| SQ-267 | CTAI-200 | completed | `fe9556d1` |

No one should complete them by hand. If one is still blocked after a squiddy pass on the new release, its block reason says why.
