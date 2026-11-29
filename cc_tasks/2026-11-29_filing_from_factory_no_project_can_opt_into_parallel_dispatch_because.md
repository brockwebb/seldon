# Filing from factory: no project can opt into parallel dispatch, because stations_live() hardcodes the worktree station as not live

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory FAC-85 (ADDENDUM 01 Part 0 step 3), from the operator's question of 2026-11-29 00:01 EST, his words: "Is anything blocking from working things in parallel? ... working things in parallel that can be worked in parallel, that aren't held back by serial efforts." Need: factory FAC-StRS-077.

## What was experienced

Every repository's dispatcher runs one task at a time (`dispatch.max_parallel: 1`). AD-037-R9 holds it there "until
R6 (a) to (d) and the dispatcher's disk preflight (SQ-010 ADDENDUM 02 D3.4) are live", after which "a project opts in
only on measured demand" by an accepted record anchored at AD-037-R9 (`seldon/core/qc.py` `parallel_opt_ins`).

`seldon/core/qc.py` `parallel_opted_in` returns False before it reads any record when
`stations.stations_live()["all"]` is False. Read on 2026-11-29 05:25Z under /opt/anaconda3/bin/python from the seldon
checkout: `{"a": true, "b": true, "c": true, "d": true, "worktree": false, "all": false}`. The `worktree` key is the
literal `False` in `seldon/core/stations.py` `stations_live`, with the comment: "The worktree supervisor (SEL-004)
does not inspect its session yet: its session writes to the worktree's event store, which the primary's inspector
does not read."

So R6 (a) to (d) are live by the function's own reading, and still no record can opt any project in: an opt-in
record written today would be ignored by the dispatcher. Nothing in the record says what makes `worktree` True, or
which task carries it.

The cost on factory's side: the hazbrief-mcp after-action (factory `docs/after_action/2026-11-28_hazbrief_after_action.md`,
problem 2) found that most of a task's filing-to-merge hours were spent waiting to launch, one task at a time per
repository. On 2026-11-28 factory's own queue held four exclusive tasks in series while seldon's and squiddy's
dispatchers had no candidate at all. Factory has not measured R9's demand condition (3 of 7 days with two or more
gate-clean, disjoint-Touches tasks waiting over 24 hours); that count is the opt-in record's to make.

## What factory asks

1. Name the work that makes the worktree station live (the primary's inspector reads a worktree session's event
   store, or the worktree supervisor inspects its own session), and carry it as a task, or record why it is not to
   be done.
2. When it is live, say so where a consumer reads it (`seldon dispatch status`, or the refusal text), so a consumer
   knows an opt-in record would now take effect.
3. Until then, `seldon dispatch status` (or the spec check's seldon_project component) could print that parallel
   dispatch is held by the worktree station, not only by the absence of an opt-in record. Factory found this by
   reading code.

## What factory does meanwhile

FAC-85 files work across the repositories so their dispatchers run side by side, and files each task as
`Exclusive: no` with a `Touches` line naming what it writes, so a task is ready to run beside another once a
project opts in. No opt-in record is written by factory, and no seldon code is changed by factory.
