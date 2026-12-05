# AD-034 ADDENDUM 30: finished work waiting to land goes first under `declared` too

**Date:** 2026-12-05. **Status:** Accepted. Decided in the task that builds it, SEL-142 (`5c1ea701`,
`cc_tasks/2026-12-04_SEL-142_filing_4584424b_is_answered_finished_work_lands_first_a_replay_says_what_it_lands_and_no_write_defaults_to_human.md`),
answering factory filing `4584424b` item 1. The operator may override it afterwards.
**Amends:** AD-034-R46 (SEL-098: under `optimistic` a kept branch's redrive goes first among launches).
**Reads, does not amend:** DN-006 decision 9 (FIFO, unless measured); AD-038-R40 (the coordination lane goes first).
**Code:** `seldon/core/dispatch.py` `finished_first`, `fifo`; `seldon/commands/dispatch.py` `_redrive_first`;
`seldon/core/filing.py` `landing_tasks` (the `lands` edge, SEL-142 Part B).
**Tests:** `tests/test_finished_work_lands_first.py`. **Decision and grounds:**
`docs/evidence/finished_work_first/decision.md`.

## 1. Why

Factory DIAG-003: for 33 landed merge blocks, block to landing summed to 521.6 h against 284.2 h to the first act; a
replay or a redrive then waited behind tasks registered earlier that had not started (squiddy REVIEW-006-F1: 10.7 h),
and main moved under it (seldon SEL-099: `rebase_conflict` after a 3.6 h wait; FAC-155 ADDENDUM 01 section 3: conflicts
0, 2, 8 with each wait). R46's "redrive first" applied only under `optimistic`, which no registered repository sets.

## 2. Prior art

Shortest remaining processing time (Schrage 1968; Schrage and Miller 1966) and its non-preemptive form, shortest
processing time first (Smith 1956): serving the least remaining work first minimises mean time in system on one
server. A finished, kept branch has the least remaining work of any queued task. Stated from memory and not verified
against a held copy (the library arms hold neither; receipts in the decision file). Kanban's finish-before-start pull
rule (Sugimori et al. 1977) is the manufacturing form of the same order.

## 3. Ruling

<a id="AD-034-R46-SEL-142"></a>Amendment 30.1: under `dispatch.concurrency: declared`, the tasks whose launch goes first
among build launches, FIFO by `created_at` among themselves and behind the coordination lane, are the finished work
waiting to land: (a) a task whose newest `dispatch_finished` did not land and named a branch that still exists
(`refs/heads/<branch>`), which is a candidate again only once redriven; and (b) an open task carrying a `lands` edge to
a blocked task. A `declared` project with neither orders exactly as before. Under `optimistic` R46's own reading (a
kept branch that holds a path) is unchanged.

## 4. What it does not do

- It changes no repository's `dispatch.concurrency`, nor `optimistic`'s order, nor the kept-branch hold at the merge.
- It sets no per-task priority: both classes are read from the record each pass.
