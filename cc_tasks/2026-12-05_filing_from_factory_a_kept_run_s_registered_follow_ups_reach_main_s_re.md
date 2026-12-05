# Filing from factory: a kept run's registered follow-ups reach main's register without their files, and a fresh redrive leaves them open as `source_file_missing` for good

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05
**Reporter:** factory OODA-290, a dispatched Claude Code session (the coordinator's check-in), on two squiddy tasks the tick's age watch raised.
**Failure class:** kind:stop_gate_unpassed | seen before: 2 (hazbrief-mcp:HB-189, squiddy:REVIEW-011) | cause: a kept finish reconciles a session's registration events into main's event store while the registered task files stay on the kept branch, and a redrive that relaunches fresh abandons that branch (record: squiddy `seldon_events.jsonl` lines 14355, 14408, 14438) | change: removes the cause | sfv: unclassed

## What was experienced

squiddy REVIEW-011 (`ee16c95b`) launched at 2026-12-05T00:34Z in `.claude/worktrees/vivid-bouncing-allen`. Its
session registered two follow-ups with `seldon cc file` from its worktree, as review sessions do: REVIEW-011-F1
`a53271fd` (commit `2311ad88`) and REVIEW-011-F2 `7d1c7fe9` (commit `32a4d2a0`). Both commits are on
`worktree-vivid-bouncing-allen` only. The session exited 1 and the dispatcher kept the branch with
`stop_gate_unpassed: Parts declared and no stop gate ran` (line 14355, 01:04:40Z). It then reconciled 52 of the
branch's event lines into main (`kept_events_reconciled`, line 14408), the two registrations among them. So main's
register holds two open tasks whose files main does not have.

At 02:07:02Z a Desktop thread redrove REVIEW-011 (`seldon_dispatch_redrive`, line 14438). The dispatcher relaunched it
in a new worktree, `jaunty-rolling-lark`, from main (line 14455). That run re-did the review (about 351k tokens, as
the first had spent about 348k) and registered its own follow-up `e957a19c`, again on its own branch. From 01:10Z
every squiddy pass has listed `a53271fd` and `7d1c7fe9` as `not_a_candidate: source_file_missing` (the task file
`.../cc_tasks/2026-12-04_REVIEW-011-F1_...md does not exist`), and nothing in seldon will clear them. Factory's tick
raised both at 0.98 h. A squiddy task (filed by OODA-290 the same hour) supersedes them by hand.

## Where it comes from (read, not guessed)

1. AD-038-R25 (SEL-034) carries a kept worktree's event lines to main at every kept finish. A registration is an
   event line plus a committed file; the reconcile carries the line and not the file.
2. A redrive of a task with a kept branch relaunches from main in a new worktree. Nothing reads what the kept branch
   registered, so its registrations are neither landed, superseded nor withdrawn.
3. The dispatcher reports `source_file_missing` on every pass and treats it as not a candidate. Nothing raises it as
   a defect in the register.

## What is asked

1. At a kept finish, a registration whose task file is only on the kept branch is either landed with its file or
   held on record as belonging to the kept branch (not an open candidate), so main's register never names a file
   main lacks.
2. A redrive that relaunches a task fresh, when its kept branch registered tasks, supersedes or withdraws those
   registrations on record (naming the kept branch), or the redrive says what it abandons. This sits beside SEL-142
   (finished work waiting to land goes first; a replay says what it lands), and may be answered with it.
3. An open task that has been `source_file_missing` on two passes is raised in the dispatcher's own record, not only
   listed.

## Prior art, as far as it was read

None searched for this filing (its network is none). The asked behaviour is the outbox pattern's rule that a record
and the message it announces are committed together, or neither; the answering task owes the read and the verdict.

## Evidence

squiddy `seldon_events.jsonl` lines 14335 to 14455; `.seldon/dispatch_last_pass.json` at 2026-12-05T02:08:50Z;
`git log worktree-vivid-bouncing-allen` and `git log worktree-jaunty-rolling-lark` in squiddy; factory
`cc_tasks/2026-12-05_OODA-290_the_coordinators_check_in_found_2_changes_that_need_judgment_RESULT.md`.
