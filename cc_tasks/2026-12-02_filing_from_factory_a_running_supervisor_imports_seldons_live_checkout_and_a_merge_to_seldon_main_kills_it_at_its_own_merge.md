# Filing from factory: a supervisor that started before a merge to seldon's main imports the new code lazily against the old modules already in memory, and dies at its own task's merge after the gate has passed

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory coordinator, Desktop thread FCT-13, from a read-only diagnosis (a Fable
session over every registered repository's record, 22:25Z). A report, not a fix: nothing in seldon was changed.

## What is true

- Factory OODA-200 (`c1e499fc`) was blocked `released_unfinished` at 2026-12-02T22:16Z. Factory's dispatcher log:
  `STALE: c1e499fc ... supervisor dispatcher:HexagonMBP.local:69282 is gone (released_unfinished); blocked; worktree
  None and lease kept`.
- Its supervisor log (factory `logs/dispatch/2026-12-02_OODA-200_*.supervisor.log`) ends in
  `ImportError: cannot import name 'store_relpath' from 'seldon.core.events'`.
- The order of events: the supervisor started at 22:00:15Z. Seldon SEL-101 (`ac2d071c`, which adds `store_relpath`)
  reached seldon's main at 22:04Z. At 22:16:10Z, after OODA-200's full gate had passed (1,602 tests), the supervisor
  first imported the new `reconcile.py`, which asks the `events` module already loaded in that process for a name it
  does not have. The session's work is finished and gated on `worktree-generic-bouncing-aho`, unmerged.
- It was not the lid and not a kill. The machine was awake and passes were firing.
- Factory FAC-189's supervisor also started (21:54Z) before the 22:04Z merge. The diagnosis expects the same death at
  its merge; this was not observed at the time of filing.
- Earlier instances of the same class, a consumer's process running against seldon's moving checkout: squiddy SQ-167
  (a kit pass recorded FAIL when seldon merged during it; fixed for the kit pass alone by pinning seldon at a clone)
  and factory's filing `a16f4a24` (57 minutes of refused passes on 2026-12-01 after a seldon merge changed how the
  parallel opt-in is read). Three in two days, one fixed on one path.

## What factory asks for

- A ruling on how a dispatcher's long-lived processes (the standing dispatcher, a detached supervisor, the merge
  round) are kept on one version of seldon from start to finish, in every consumer and not only where one consumer
  pinned it.
- A way to land a task whose supervisor died after its gate passed, without redoing the session, and the word on
  whether `seldon dispatch lease reap` followed by a redrive is that way for OODA-200 and, if it dies, FAC-189.

## How factory will know it held

- A merge to seldon's main while a consumer's task is between launch and merge does not change that task's outcome.
- Factory's record shows no `released_unfinished` whose supervisor log ends in an `ImportError`.
