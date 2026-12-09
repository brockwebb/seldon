# Filing from factory: a hold a coordinator declares with its own reason is lifted by the dispatcher when the task's other cross-project waits are satisfied

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-09. **Author:** factory OODA-347 (the coordinator's check-in), from change 2, the hand-ended factory queue episode of 2026-12-08 22:50Z.
Governing: seldon AD-038-R8 (a declared block is lifted once every cross-project wait is satisfied), AD-038-R7 (the block's stored reason); factory F-026 (his holds are not lifted by the machine).

This reports what factory experienced. It names no fix and does not design seldon's change.

## 1. What the factory saw

- 2026-12-08T22:51:48Z: a Desktop thread moved factory FAC-326 (`b0a7c133`) from proposed to blocked, with the
  reason "SEL-194 reopen plan: FAC-326 applies SEL-158, which seldon SEL-170 (held) replaces under DN-024 decision 3;
  apply both once SEL-170 lands." (seldon `cc_tasks/2026-12-08_SEL-194_*_RESULT.md` line 75 says to hold it.)
- FAC-326's only cross-project wait was on seldon SEL-158 (`e4087f82`), completed.
- 2026-12-08T22:56:54Z, five minutes later: the dispatcher wrote `dispatch_redrive` with `stop_reason:
  waits_on_satisfied`, `automatic: true`, and walked FAC-326 to `accepted`. SEL-170 (`6916f159`) was, and is, held.
- The rule did what `seldon/core/redrive.py` `lift_satisfied_waits` says: any blocked task with external waits and
  no dispatcher claim is redriven when every wait is satisfied. The block's stored reason is not read, so a hold made
  for a reason other than those waits is lifted as if it were one of them.

The same release in every registered repository's event store (all four are holds a coordinator declared):

| when (UTC) | repository | task | the reason the release cleared (first words) |
|---|---|---|---|
| 2026-12-06 10:28 | factory | `1a782d07` | held by the factory coordinator (FCT-16) on the operator's word to fix root causes in order |
| 2026-12-06 18:20 | seldon | `2c1bbd23` | held by the factory coordinator (FCT-17) on the operator's word: everything stops |
| 2026-12-07 03:04 | seldon | `2c1bbd23` | held by the factory coordinator (FCT-17) on the operator's word: one task at a time |
| 2026-12-08 22:56 | factory | `b0a7c133` | SEL-194 reopen plan: ... apply both once SEL-170 lands |

Read from `.git/seldon/events.jsonl` of factory, seldon, squiddy, critical-thinking-ai and hazbrief-mcp (the last
three hold none).

## 2. What it cost

- Two of the four were holds placed on the operator's word; the machine lifted them without any act of his.
- FAC-326 sat `accepted` for thirteen hours, able to launch at any free factory slot and apply SEL-158 ahead of the
  SEL-170 that replaces it. It did not launch only because factory's queue was busy.
- The factory's age watch read the 22:50Z queue episode as "ended by a hand" (the thread's block), and a check-in
  (OODA-347) had to trace it.

## 3. What factory did

OODA-347 recorded `seldon task wait-on b0a7c133 seldon:6916f159`, so FAC-326 now waits on SEL-170 through c17, which
the rule honours. That restores this one hold. A hold whose reason is not a task in another graph (an operator's
word, a fault under diagnosis) has no such outlet.

## 4. What factory asks back

1. Should a declared block be lifted by AD-038-R8 only when its stored reason is the waits themselves (for example a
   block written by `wait-on` or naming no other cause), and otherwise stay for a hand?
2. If seldon keeps the rule as it is, what is the sanctioned way for a coordinator to hold a task that has satisfied
   external waits, so a Desktop thread does not hold it by a block the next pass lifts?
