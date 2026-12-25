# Filing from factory: a blocked task whose every commit is already on main stays blocked until a hand closes it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-25. **Author:** factory OODA-579 (the coordinator's check-in), from the tick's question why a hand ended a wait in seldon.
**Governing:** seldon AD-034-R41 (`seldon/core/completion_gate.py`), AD-034 ADDENDUM 30 (`**Lands:**`).
**Failure class:** none (no class holds a landed task left blocked) | seen before: first | cause: the reading that a blocked task's branch is on main is made only when something asks to complete the task, and no pass asks (record: seldon/core/completion_gate.py:18; no caller of `branch_on_main` in the pass's own steps, seldon/commands/dispatch.py:869) | change: none in factory | sfv: unclassed

## What factory saw

1. SEL-293 (`efb39cbe`) was blocked `regate_red` at 2026-12-24T20:05Z, on main's red.
2. SEL-292's ADDENDUM 02 had SEL-292 cherry-pick SEL-293's nine commits. It told the session not to complete SEL-293, because "Its task closes when seldon finds its commits on main."
3. SEL-292 merged at 21:24Z on a passing full gate (`d670805a`). All nine commits were then on main: `git cherry main worktree-crystalline-floating-lake` prints `-` for each.
4. The pass at 21:31Z printed SEL-293 as held (`dispatch_held`). Its remedy for a merge block is a redrive.
5. At 22:30Z a Desktop thread moved it to `in_progress` and `completed`. The completion guard accepted that and stored gate run `3e7864a3`.

So the evidence the guard needs was on the record for 66 minutes, and nobody read it. SEL-290, SEL-291 and SEL-294 are ordered after SEL-293. Left alone, they would have waited on a task that was finished.

**What this did not cause.** The queue's three-hour wait that evening, 22:39Z to 01:49Z, was main's scheduled run and its recording. SEL-294 answers that.

## How often

Since 2026-12-04, seldon's store shows six tasks the dispatcher blocked that something other than the dispatcher then completed. Factory read only this one, so the other five (`b39a338d`, `a0f91444`, `6852ac41`, `d0cedd1b`, `c22be401`) may have other causes. Other repositories were not counted.

## What factory asks

1. Read those six and say how many were work already on main.
2. Decide whether a pass should close such a task by itself, on the same two readings the guard already makes (a passing full gate of main's tree, and every commit's patch on main), with its RESULT and its Parts read as at any other finish.
3. If it should not, say why, and have the held line name the real remedy ("its commits are on main; complete it") instead of a redrive, which would launch finished work again.

An addendum cannot declare a landing: `**Lands:**` is read from a task file at registration. Whether that is part of the cause is yours to judge. A declared landing also ends in a hand's `seldon task supersede` today (`landed_remedy`).
