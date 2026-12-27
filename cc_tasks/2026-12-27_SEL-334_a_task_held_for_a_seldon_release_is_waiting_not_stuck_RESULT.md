# RESULT: SEL-334, a task held for a seldon release is waiting, not stuck, while that release is on its way

**Date:** 2026-12-27. **Outcome:** done, Part A.

A task held by its `Needs seldon` line no longer rings while the merge, release or trial it needs is still to come. If that event
passes and the task is still held, it rings on the third pass, and the alarm now says what is missing.

Recall used: seldon:AD-037-R37, seldon:AD-037-R34, seldon:2026-12-13_SEL-241_filing_47ed7cac_is_answered_a_candidate_held_only_by_an_unfinished_pre_RESULT, seldon:LESSON-004

**Failure class:** kind:stuck:release_lacks_change | seen before: 3 (squiddy:SQ-285, factory:FAC-678, squiddy:SQ-288) | cause: the stuck streak counts a `Needs seldon` hold from its first pass and rings at three passes, while the hold is a wait whose end the record names (the needed task's merge, then the repository's next release); on two of the three rings that end was still ahead, every one of the three tasks was launched by the dispatcher itself, and the alarm's record holds none of what c20 read (record: seldon seldon/commands/dispatch.py:3818 and :3536; squiddy seldon_events.jsonl lines 19616 and 19978; factory .git/seldon/events.jsonl line 43598; factory docs/evidence/diag046/episodes.md) | change: removes the cause | sfv: none (an alarm rule that takes a wait for a standstill; no state of the pipeline was lost, invented or superseded)

## The replay, ring by ring

Every pass of 2026-12-26 between each task's registration and its launch, read from the three stores as they stood then:

| Ring | Predicted | Actual, with that day's containment test | Actual, with SEL-333's (on main now) |
|---|---|---|---|
| squiddy SQ-285, 13:54 | rung | rung, pass 3 | c20 met at its first pass |
| factory FAC-678, 18:22 | not rung | not rung, up to its launch | the same |
| squiddy SQ-288, 20:25 | not rung | not rung: SEL-325 was open | not rung |
| squiddy SQ-288, later | rung on its third full pass after 21:05:16 | rung at 21:19:24, its third pass | c20 met at 21:05:43 |

The hypothesis stands, so the rule is on. One wording differs: passes refused as `environment_in_flight` count toward the streak
too, so the third pass came before the third full one. Rows: `docs/evidence/held_for_a_release_is_waiting/replay.md`.

## What changed

- **The streak** leaves the hold out while its end is ahead and starts at the pass where the end passes. `stuck_after_passes` is
  unchanged, and so is every other refusal.
- **The pass's line** says what the task waits for: the needed task's merge and its state, seldon's next release, or this
  repository's trial. A pass that launches nothing prints it too.
- **The alarm's record** carries the refs, the release and c20's message. Its line and notification carry that message in place of
  `dirty: (none)`.
- **The amended ruling:** `docs/design/AD-037_ADDENDUM_22_a_task_held_for_a_release_on_its_way_is_waiting_not_stuck.md`
  (Amendment 22.1 of AD-037-R37), with its record in the decision register.

**Choices the task did not spell out:**

- A release counts as arrived when seldon's record shows a promotion after the merge, not when c20's own test says so. Otherwise
  a fault in that test would silence the alarm, and SQ-285 would not have rung.
- The hold also counts when no trial will come (a person rolled that release back from the repository, or the trial times cannot
  be read), when a named commit is not on seldon's branch, and when the reading itself fails.
- The needed task's state is read from seldon's event store, which the pass already loads, not from its graph.

**One wait stays quiet:** a seldon release that failed its smoke. Its own `release_held` record and notification are the signal.

## Tests

- `tests/test_a_task_held_for_a_release_is_waiting.py`: 25 tests. 11 failed before the change (`red.txt` in the evidence folder);
  the other 14 hold what must still count.
- 421 tests in 24 files pass: the two files the task names and the files that read the streak, the refusal lines or the releases.
- The whole suite was not run; the merge gate selects for this change.

## For factory: what this alarm now means

- **`dispatch_stuck` with criterion `release_lacks_change` is now a failure, not a wait.** The event that should have ended the hold
  has passed, and nothing on its way will clear it. Read `message` in the record: it names the ref, the release and why.
- **The usual causes:** a mistyped ref, a needed task closed without a merge, a failed trial, or a fault in c20 itself.
- **A waiting task rings nothing.** Its line in the pass log and in `seldon go` says what it waits for.
- **When it takes effect:** once your own pass runs a release that holds SEL-334, so for factory after its next trial.
- **The number to watch:** these records whose task the dispatcher then launched with no hand's act between. Three of three on
  2026-12-26; expected zero.

**Files outside Touches:** `seldon/commands/release.py` (the reading sits beside the trial's own, and a test keeps every read of
`current` out of the dispatcher's files), the addendum and its decision record, and the prior-art logs. `seldon/core/dispatch.py`
needed no change.
