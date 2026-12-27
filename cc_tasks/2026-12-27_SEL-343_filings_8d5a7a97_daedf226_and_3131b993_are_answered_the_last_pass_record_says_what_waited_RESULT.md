# RESULT: SEL-343, the last-pass record says which tasks waited, on what, and since when

**Date:** 2026-12-27. **Outcome:** done, Part A. **Answers:** seldon:8d5a7a97, seldon:daedf226, seldon:3131b993

A ready task that waits is now in `.seldon/dispatch_last_pass.json`, with the reason, the tasks it waits on, the paths they share
and when the wait was first seen. A task waiting on a lane task that was already running gets its log line too.

**One finding to know about:** a wait that nothing ends is possible on this Mac, because its host name changes. It now rings.

Recall used: seldon:AD-037-R37, seldon:2026-12-27_SEL-334_a_task_held_for_a_seldon_release_is_waiting_not_stuck_RESULT, seldon:2026-12-04_SEL-137_filings_0cb59fb7_and_de4c18d2_are_answered_a_task_whose_premise_waits_gives_its_slot_to_the_next_task_in_the_same_parallel_pass_RESULT, seldon:2026-12-13_SEL-241_filing_47ed7cac_is_answered_a_candidate_held_only_by_an_unfinished_pre_RESULT, seldon:LESSON-004

**Failure class:** none (no class holds deferred_unrecorded or idle_slot:unnamed) | seen before: first | cause: the last-pass record listed refusals only and was written before the pass planned, and the log's wait lines read the plan, which a task whose holder was already running is not in (record: docs/evidence/waits_in_the_record/answers.md) | change: removes the cause | sfv: none

## The new fields

`deferred` is a list, empty when nothing waits. `deferred_at` is when the plan was made. Copied from a test:

```json
{
 "deferred": [
  {
   "task_id": "6feccbb3-0b4f-45e3-a4e4-c1eb68c01f31",
   "source_file": "cc_tasks/shares.md",
   "reason": "overlap",
   "with": [
    "f7adaea4-912f-4b15-a917-c61b30a82a68"
   ],
   "overlap": [
    "out/shared/** ~ out/shared/x.txt"
   ],
   "since": "2026-12-27T22:16:01.108455Z"
  }
 ],
 "deferred_at": "2026-12-27T22:16:01.108455Z"
}
```

- **`reason`:** `overlap`, `exclusive`, `exclusive_waits`, `max_parallel`, `one_at_a_time`, `writes_edge`, `lane_slots`,
  `in_place_claim` or `usage_limit_trial`.
- **`with`:** full task ids. **`overlap`:** the paths that meet, in pairs as the log prints them
  (`<path> ~ <path>`), empty unless the reason has some.
- **`since`:** kept from pass to pass while the task waits for the same reason, even when the holder changes.
- A pass that ends before its plan is final (stopped, lease held, refused whole) leaves the last list with its own
  `deferred_at`. `premise_waits` does not do that: such a pass empties it, and I left that as it is.
- Tasks waiting on a premise stay in `premise_waits`. Tasks behind a predecessor or a release stay in `refused`.

## What changed

- **The line and the record** come from one function, `concurrency_waits` in `seldon/core/dispatch.py`, which reads the evaluated
  rows. SEL-199's design would have made such a wait a refusal, and so a stuck streak. I kept it apart.
- **New log lines, in the existing form:** a wait on a running lane task, and a wait on an in-place claim, which `3131b993` had not
  checked and which had the same gap. Waits are also printed when every task a pass would launch was refused on its premise.
- **The serial pass** records its other eligible tasks as `max_parallel` behind the one it launched. It prints no line for them,
  as before.
- **The brief** says `4 cand, 1 refused, 3 waiting`, counting `deferred` and `premise_waits` together. It adds `(as of <time>)` when
  the list is older than the pass, and says nothing for a repository on an older release.
- What a pass decides is unchanged.

## The alarm (`daedf226`)

A wait whose end is ahead does not ring, as DN-006 ADDENDUM 09 and SEL-334 decided. `answers.md` lists what ends each kind.

One has no end. A claim made in place under another host name is never judged dead, so everything behind it waits for good, and
while a claim is in flight the stuck count is off. This Mac has launched as both `HexagonMBP.local` and `MacBookPro`, changing 25
times between launches across seven repositories. I did not look for a claim that was actually stranded this way. It now writes
one `dispatch_stuck` (`in_place_claim`) after three passes, naming the task and what to run.

**Left open:** the cause. Judging a holder by something steadier than the host name would let the pass end such a claim, but it
changes what a pass decides, which this task rules out.

## The rest of `8d5a7a97`

- **Ask 1, the opt-in:** fixed by SEL-113. Such a pass runs at one lane and says so.
- **Ask 2, `no_header`:** it could still happen, when the project's header list or model lock changes after registration, or the
  file was registered before the project had a dispatcher. Seldon raised nothing. It is now a stuck streak. No repository has such
  a task today.
- **Ask 4, a model role:** the registry holds no Fable role at medium effort. It would take one entry in `models/registry.yaml`.

## Tests

- `tests/test_a_waiting_task_is_named_in_the_last_pass_record.py`: 19 tests. 14 failed before the change (`red.txt`); the other
  five hold what must not change.
- 1,619 tests pass on the final code: these, the three other files the task names, every test file that mentions the pass, its
  record or its alarms, and the gate planner's selection. One of them first failed because it looks for the word "committed" and
  the tree then had uncommitted changes; it passes on the commit. No older test was edited.
- **Not tested:** the `usage_limit_trial` entry (a parallel pass holding back what a trial launch leaves). It is one line, and the
  existing trial tests pass over it.
- The whole suite was not run; the merge gate selects for this change.
- The return to factory was checked with `seldon cc return --dry-run` and not filed, because the task says to write to no other
  repository. The merge files it.

## Files outside Touches

None.

## Records

DN-006 ADDENDUM 10, with two pending decision records: DN-006-A10-R1 (the list) and DN-006-A10-R2 (which waits count as stuck).

**The number to watch:** factory's `idle_slot:unnamed` episodes. None should come from a pass on a release that holds this.

## For factory

**Title:** the age watch reads what waited from the last-pass record instead of the pass log
**Edit needed:** `last_pass_in_log` in `scripts/age_watch.py` reads `deferred` from `.seldon/dispatch_last_pass.json`

1. **Wait for the release.** The repository's dispatcher must run a seldon release that holds SEL-343's merge. Until its first plan on
   that release the record has no `deferred` key, so read a missing key as "use the log", never as "nothing waits".
2. **Read the record.** `deferred` is a list of `{task_id, source_file, reason, with, overlap, since}`, and `deferred_at` is when that
   plan was made. `with` holds full task ids, where the log prints eight characters. `overlap` holds the
   pairs the log prints (`<path> ~ <path>`). `since` is when the wait was first seen, so
   the watch need not keep that time itself.
3. **Check whose plan it is.** When `deferred_at` is earlier than `at`, the pass was refused before it planned: `outcome` and
   `outcome_detail` say why, and the list is an older plan's.
4. **Join the other two kinds.** `premise_waits` holds tasks waiting on a premise. `refused` holds those behind a predecessor
   (`predecessor_unfinished`) or a release. The running count is still printed only to the log.
5. **Know the new reasons.** `lane_slots` lines now appear when the lane's holder was already running. `in_place_claim` and
   `usage_limit_trial` are new. The form of the line is unchanged, so the existing pattern matches.
6. **Expect two new stuck notices.** `in_place_claim` names no waiting task: its `task_id` is null and `claimed_task` is the holder.
   A registered task whose file cannot run now has a streak under its reason (`no_header`, `model_not_in_lock` and the like), so
   `nothing_eligible_work_refused` may report the same task twice.

Answers to `8d5a7a97`: ask 1 was fixed by SEL-113. Ask 2 is fixed here. Ask 3 is the new list. Ask 4: no Fable role at medium effort
exists, so `diagnosis.model: judge` stays right until one is added to seldon's `models/registry.yaml`. Answer to `daedf226`'s alarm: a
wait whose end is ahead does not ring, and how long is too long stays the age watch's to judge.
