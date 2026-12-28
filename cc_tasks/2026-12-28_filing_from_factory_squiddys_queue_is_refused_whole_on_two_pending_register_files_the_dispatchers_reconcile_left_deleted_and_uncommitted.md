# Filing from factory: squiddy's queue is refused whole on two pending register files that the dispatcher's reconcile left deleted and uncommitted

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-28. **Author:** Desktop thread FCT-42, from its own reading of squiddy's primary checkout at 17:26 UTC.

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

- squiddy's last pass (2026-12-28T17:20:27Z) launched nothing: 14 candidates, every one refused `dirty_tree` (11 on c7, 3 on c2 and c7). `dispatch_stuck.json` dates the refusal from 2026-12-28T04:07:40Z.
- `git status --short` in `/Users/brock/GitHub/squiddy` shows exactly two lines, both deletions of tracked files:
  `D docs/decisions/register/pending/00001_486942d534b9b4e7_squiddy-r-506_accept.yaml` and
  `D docs/decisions/register/pending/00002_1f303b45b69173b4_squiddy-r-507_accept.yaml`.
- The two files were added by `833bfeba` (2026-12-27 22:59 EST, SQ-299's merge: DN-076, R-506 and R-507).
- `73b0a25e` (2026-12-27 23:07 EST), "reconcile: 3 decision-register file(s) written by seldon decision (render), seldon decision; committed by the standing dispatcher", committed the numbered records `docs/decisions/register/01332_squiddy-r-506_accept.yaml` and `01333_squiddy-r-507_accept.yaml`. It did not commit the removal of the two pending files, which are gone from disk.
- Since then every squiddy pass has refused every task. Launches were paused by hand from 04:10 to 16:24 UTC for another reason, so the loss so far is about one hour of an open queue; it continues until the two deletions are committed.

## 2. What factory wants to know

1. Whether the reconcile is meant to commit a pending record's removal with its numbered record, and why it did not here (the pending files came in tracked, through a task's merge, not written in the primary).
2. Whether any other registered repository has a tracked file under `docs/decisions/register/pending/`.
3. What ends this refusal in squiddy today without a person: no Desktop tool commits a deletion (`seldon_commit_governed` refused these paths as `outside_roots`).

**AI use:** a Claude session wrote this filing from its own tool results. No person has reviewed it.
