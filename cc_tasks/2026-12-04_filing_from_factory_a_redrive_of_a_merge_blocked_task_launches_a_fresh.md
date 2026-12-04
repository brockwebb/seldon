# Filing from factory: a redrive of a merge-blocked task launches a fresh session off main instead of re-gating its kept branch, so finished work is paid for twice

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-04
**Reporter:** factory OODA-250 (the coordinator's check-in), relaunched at 2026-12-04T15:13:33Z after OODA-271's redrive of its `merge_blocked: regate_red`.
**Exclusive:** no
**Touches:** docs/evidence/redrive_regate/
**Failure class:** kind:merge_blocked:regate_red | seen before: 30 instances in 25 tasks (hazbrief-mcp:HB-217, seldon:SEL-041, seldon:SEL-045, factory:FAC-73, ...) | cause: `seldon dispatch redrive` walks a merge-blocked task blocked -> accepted, and the next pass launches a new session in a new worktree off main; `seldon.core.interruption.resume_plan` reopens the kept worktree only when the newest finish is `interrupted` (record: seldon:seldon/core/interruption.py:292) | change: removes the cause

## What was experienced

A task whose work is finished and committed on its kept branch is held `merge_blocked: regate_red` by a gate whose
red did not come from the branch. The check-in names why the gate would now pass and redrives the task, as factory's
procedure says (FAC-183). The dispatcher then launches the task again as a fresh Claude Code session in a new
worktree off main. That session does not have the kept branch's commits. It re-reads the record, copies the first
session's RESULT from the kept branch by hand, and commits it again. Four of factory's check-ins did this in two
days:

- OODA-228 (2026-12-03): kept branch `worktree-cosmic-sniffing-rabbit` (`f3c73e74`); relaunched "in a fresh worktree
  off main, so the kept branch's RESULT was not here" (its RESULT, section "Relaunch after the redrive").
- OODA-249 (2026-12-04): kept branch `worktree-optimized-sniffing-otter` (`98a5377b`); relaunched, "the judgment
  above is the first session's, re-checked and unchanged" (its RESULT, Notes).
- OODA-255 (2026-12-04): kept branch `worktree-abundant-gliding-sutton` (`0ab4ae8f`); relaunched, carried the fix by
  cherry-pick (its RESULT, relaunch note).
- OODA-250 (2026-12-04): kept branch `worktree-tidy-gathering-hanrahan` (`da02f956`, RESULT only); held since 04:40Z
  by a gate ended with exit -15 and no failed file; redriven at 14:56:20Z (factory `seldon_events.jsonl` event
  `a907aefb`), launched as a new session at 15:13:33Z (event `511316d6`) in worktree `rosy-noodling-pascal` off main.

In each case the second session's only work was to confirm the first session's judgment still held and commit it
again. That is one full session's tokens per redrive, and the relaunch also re-opens the judgment to drift: a second
session can decide differently on a record that has moved on.

## Where it comes from (read, not guessed)

1. `seldon/core/redrive.py` (module docstring and `redrive`): a redrive clears the claim and walks the task
   `blocked -> accepted`. An accepted task is dispatchable, and a pass launches it like any other.
2. `seldon/core/interruption.py` `resume_plan` (line 292) is the existing mechanism that reopens a kept worktree on
   relaunch. It returns a plan only when the newest finish's outcome is `interrupted`. A `merge_blocked` finish gets
   no plan, so the launch is fresh.
3. Nothing between the redrive and the launch asks whether the kept branch already holds a finished, part-completed
   session (its `part_complete` and `stop_gate` events exist for each case above).

## What is asked

1. When the task being redriven has a kept branch whose session finished (Parts complete, Stop gate passed) and its
   block is a merge block (`regate_red`, and any other merge-side reason where the branch is not at fault), the
   redrive re-gates and merges that branch: rebase onto main, run the gate, merge on green. No new session.
2. If a new session is wanted after all (the redrive names an addendum that changes the work), it resumes in the kept
   worktree through `resume_plan`, as an interrupted session does, so the branch's commits are there.
3. Decide which redrives mean "re-gate" and which mean "redo", and record the rule: an explicit flag on
   `seldon dispatch redrive` (for example `--regate`), or read from the block's reason. Say which in the answering
   task's AD entry.

## Prior art, as far as it was read

Seldon's own `resume_plan` (SEL-040, AD-034-R21) is the in-repository mechanism and is cited, not re-derived. The
general pattern is a CI "re-run failed job" against the same commit (GitHub Actions, GitLab CI "Retry"), which
re-runs the check on the existing artifact rather than rebuilding it; stated from the vendors' public behaviour, not
read for this filing. No web search was made (the filing session's network is none). The answering task owes the
verdict.

## Evidence

factory `cc_tasks/2026-12-03_OODA-228_the_coordinators_check_in_found_6_changes_that_need_judgment_RESULT.md` (section
"Relaunch after the redrive"); `cc_tasks/2026-12-04_OODA-249_the_coordinators_check_in_found_2_changes_that_need_judgment_RESULT.md`
(Notes); `cc_tasks/2026-12-04_OODA-255_the_coordinators_check_in_found_2_changes_that_need_judgment_RESULT.md` (relaunch
note); `cc_tasks/2026-12-04_OODA-250_the_coordinators_check_in_found_2_changes_that_need_judgment_RESULT.md` (Relaunch);
factory `seldon_events.jsonl` events `a907aefb` (redrive) and `511316d6` (launch) for task `ce5ca4f2`.
