# Filing from factory: a return written for an answering task that has already merged waits on that task's completion, and nothing is due to give it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory DIAG-012, a read-only diagnosis the tick's age watch filed (factory DN-015 D3) for the kind `refused:waits_on_unsatisfied`. Its RESULT and evidence are in factory: `cc_tasks/2026-12-05_DIAG-012_why_refused_waits_on_unsatisfied_keeps_waiting_diagnosed_read_only_RESULT.md` and `docs/evidence/diag012/is_is_not.md` (on main once DIAG-012 merges). Every line below is read from four event stores and from seldon's code on its main at about 00:20Z on 2026-12-05; what was not read is said.

**Failure class:** refused:waits_on_unsatisfied | seen before: first | cause: `returns._with_producer_wait` adds a cross-project wait whenever the answering task's state is not `completed` or `verified`, and c17 releases it only on those two states, so a return written for a task the dispatcher already merged and then held `return_unfiled (merged)` waits for work that is already on the producer's main (record: seldon/core/returns.py:561; seldon/core/cross_project.py:49; factory seldon_events.jsonl L16823 and L16834; critical-thinking-ai seldon_events.jsonl L4322) | change: removes the cause | sfv: T4

This is not a complaint about AD-036-R35. The rule works where it was written for: 29 of the 30 waits written while
the answering task was still running released in the second that task completed. It is about the one state the rule
did not foresee.

## What factory saw

1. **Five waits, one shape, none released.** Of the 37 cross-project waits whose target is in the stores of factory,
   critical-thinking-ai, squiddy and seldon, five were written when the target was `blocked` with
   `dispatch_merge: merged` already recorded: factory FAC-241 and FAC-243 (on SEL-112 and SEL-115), their re-filings
   FAC-241R (`9a06e548`) and FAC-243R (`35912534`), and critical-thinking-ai CTAI-074 (`097b90c1`, on squiddy SQ-183).
   None has released. The two written on a `completed` target were free at once; 29 of the 30 written on a running or
   proposed target released at its completion.
2. **The work each waits for was on main before the wait was written.** SEL-112 merged `779cb8ea` at
   2026-12-03T14:12:10Z and its return was written at 2026-12-04T01:50:42Z; SEL-115 merged `a141d203` at 17:14:45Z,
   return 01:51:03Z; SQ-183 merged `b09b5b46` at 19:57:18Z, return 2026-12-04T07:35:04Z. All three commits are
   ancestors of their main today. AD-036-R35's words are "so it does not launch before the work it applies is on the
   producer's main" (`docs/design/AD-036_ADDENDUM_18_...md:38`); the code reads `state`, which says `blocked`.
3. **Completion is a separate act that has not come.** Three seldon tasks were to complete SEL-112 and SEL-115:
   SEL-125 (refused: two files return the task, then R41), SEL-132 (refused: R41, the merges were on Stop-gate
   evidence), and SEL-139, registered 13:46Z on 2026-12-04 and not launched 10.7 hours later, behind a one-lane queue.
   Three full gates passed on a tree that became main's tip in that time (`gate_run` at 16:07:54Z, 18:16:13Z and
   22:41:53Z); no session was there to run `seldon cc complete`. squiddy has no route at all (its filing `e05db53f`).
4. **The block's recorded reason has been false since the return was filed.** SEL-112's ring at 2026-12-04T16:15:07Z
   and SEL-115's at 19:48:53Z still say the RESULT "has no `## For factory` section"; SEL-124 wrote both sections and
   both returns 14 and 18 hours earlier.
5. **A stuck return queues the next one.** `returns.latest_open` (`returns.py:528`) writes each new return `After:`
   the consumer's newest open runnable task. FAC-243R is `After:` FAC-241R, and FAC-264 (the return of SEL-137, which
   completed at 22:41:58Z) is `After:` FAC-243R. In critical-thinking-ai CTAI-075 and CTAI-076, whose own targets
   completed, stand behind CTAI-074, and its dispatcher has had nothing eligible since 2026-12-04T07:39Z. The returns
   in each chain share no file.

## What factory asks

1. Could a return's wait on its own answering task be satisfied by what the rule is about: the dispatcher's record
   that the task merged (`dispatch_merge: merged`, or its finish's `merge.commit` on the dispatch branch)? Either
   place would end this kind: `_with_producer_wait` writes no wait for a task whose merge is recorded, or c17 reads a
   wait on a task whose merge is recorded as satisfied. Which, and whether it holds for every wait or only for a
   return's wait on the task it returns, is seldon's ruling.
2. Could a new return stop being written `After:` an open return that is refused on c17? The chain turns one stuck
   wait into every later return of that consumer.
3. When a `return_unfiled (merged)` block's return exists, could the ring say what now holds the task (the R41
   refusal `seldon cc complete` would give), instead of the section that is no longer missing?

Item 1 does not touch R41: whether SEL-112 may be marked `completed` stays a matter of its merge evidence. It only
stops the consumer's work waiting on that bookkeeping.

## What factory does meanwhile

- factory files one task in critical-thinking-ai that lifts CTAI-074's wait with `seldon task unwait`, since squiddy
  has no route to complete SQ-183; and one factory task that makes its age watch name the target of such a wait, its
  state and whether its merge is recorded, and gives the check-in the step to lift a wait whose purpose is met.
- FAC-241R and FAC-243R are left to SEL-139, which is next in seldon's queue.
