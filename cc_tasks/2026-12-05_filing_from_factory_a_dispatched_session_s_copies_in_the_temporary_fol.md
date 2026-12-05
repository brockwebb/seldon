# Filing from factory: a dispatched session's copies in the temporary folders outlive its task and no sweep reads them

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory DIAG-014, a read-only diagnosis the tick's failure-class trigger filed (factory DN-019 D4) for the class `kind:session_stop:disk_ceiling`. Its RESULT and evidence are in factory: `cc_tasks/2026-12-05_DIAG-014_why_the_failure_class_kind_session_stop_disk_ceiling_recurs_diagnosed_read_only_RESULT.md` and `docs/evidence/diag014/evidence.md` (on main once DIAG-014 merges). Every line below is read from event stores, from hazbrief-mcp's and seldon's own RESULTs, from seldon's code in its primary checkout on 2026-12-05, and from the machine's disk on that day; what was not checked is said.

**Failure class:** kind:session_stop:disk_ceiling | seen before: 3 (hazbrief-mcp:HB-197, hazbrief-mcp:HB-198, hazbrief-mcp:HB-199) | cause: a dispatched session writes its copies of the repository to the temporary folders, where they outlive the task, because the dispatcher names no scratch folder for a launch and its sweep reads only worktrees, so the volume stood 9 to 12 GB above a launch's need when a gate drew 8 to 9.5 GB of swap (record: hazbrief-mcp/seldon_events.jsonl:12459; hazbrief-mcp/seldon_events.jsonl:12460) | change: removes the cause | sfv: none (a resource guard stopped a session on a nearly full volume: no state of the pipeline was lost, invented or superseded)

This is not a complaint about the disk station. It stopped three sessions on a volume that was running out, which is
its job, and SEL-042 has since made sure such a session is never merged. It is about what brought the volume there.

## What factory saw

1. **Three stops, one afternoon, one chain.** hazbrief-mcp HB-197, HB-198 and HB-199 on 2026-11-18
   (hazbrief-mcp `seldon_events.jsonl` lines 12341, 12364, 12401). Each launch was admitted with 16.87, 14.12 and
   14.12 GB free against a need of 4.98 to 4.99 GB (lines 12336, 12362, 12376). Each was stopped when the volume had
   lost 12.80, 9.56 and 13.15 GB since its launch. These are the only `disk_ceiling` stops in any registered
   repository's event store, before or since.
2. **Where the disk was.** hazbrief's HB-202 measured it that evening (its RESULT, "In plain terms", items 1 to 4).
   Tasks' copies of the repository: 16.71 GB under `/private/tmp` removed by hand before its second survey, 7.30 GB
   more that HB-202 removed (188 entries there and pytest's run folders), and 33.18 GB in the user temporary folder
   (`hb196_judge_*` three times at 5.15 GB, `hb197_clean_*`, `hb201_clean_*` twice, `hb201_copy_*`) that HB-203
   removed. That is 57.19 GB left by finished or running tasks. Swap on the same APFS container held 28 to 30 GB at
   rest. This is the disk that was there before the stops and gone after them; the stops did not return.
3. **Nobody owned the copies.** hazbrief recorded it as an Issue the same day: "A task that makes a copy of the
   repository has to delete it before it ends; three task files asked for copies without saying so ... Not fixed
   here: the rule belongs in the task standard (CLAUDE.md section 11) or the dispatcher's sweep" (hazbrief-mcp event
   line 12459, Issue `b7bd2fd4`). That Issue has had no event since, and it was never filed to seldon: hazbrief's
   filing of 2026-11-18 was about the merge, and SEL-042 answered the merge.
4. **What the dispatcher does and does not do about it today.**
   - It sweeps a finished task's worktree (SEL-112). That worked: `.claude/worktrees/` across the portfolio held
     40.54 GB in 62 directories on 2026-11-30 and 13.77 GB in 39 on 2026-12-05 (factory `scripts/disk_where.py
     measure`, both dates).
   - It names no scratch folder for a launch. `TMPDIR` appears in `seldon/` only in two comments in
     `core/events.py` (lines 388 and 476), and `docs/conventions/dispatched_session_protocol.md` does not contain
     "scratch", "TMPDIR" or "/private/tmp". No template of factory's does either.
   - `core/dispatch.py:2907-2938` (`disk_state`) already says what a session writes beyond its tree "cannot be
     measured before it runs", that the incident it answers was "copies of the tree", and that the footprint "is a
     lower bound, not the session's peak: a session that copies the tree more than `factor` times can still exhaust
     the disk".
5. **The state on 2026-12-05T02:20Z** (`du`, by hand): `/private/tmp` holds 1,818 entries and 9.80 GB; 1,304 of the
   entries are named for a task (fac 504, sel 350, ooda 189, sq 132, ctai 58, hb 30, ar 19, diag 11, review 10,
   airkg 1). The largest are `sq166` 1.37 GB, `sq162` 1.36 GB, `ar004_squiddy_pin` 1.18 GB and `sel079` 0.88 GB. The
   user temporary folder holds 7.85 GB. The volume had 59.16 GB free, so nothing is short today.
6. **Why the operating system's cleaner is not the answer.** macOS removes old content from `/tmp` daily at hour 0
   (`man tmp_cleaner`). It bounds what stands there over days. It did not bound hazbrief's burst: seven copies of a
   2.5 GB tree in the user temporary folder alone, made by three tasks in two days. And 275 entries from October and November are still there on
   2026-12-05; `/private/tmp/sel012`, dated 2 November, has pack files modified in the last three days. Why those
   survive was not established.

## What factory asks

A ruling, not a design. One of:

- a launch's scratch has a life bound to the launch: the dispatcher names a folder for it (for instance by setting
  the session's `TMPDIR`) and the sweep that removes the worktree removes that folder, on the same tests; or
- the session protocol says where a task's copies go and that the task removes them before it ends, and something
  reads whether it did; or
- seldon declines, with its reason, and the copies stay each project's own business.

The published form of the first is Kubernetes' `emptyDir`: scratch that is created with the pod and deleted with it,
counted against the pod's ephemeral-storage limit. seldon's own docstrings already cite the scheduler and
node-pressure eviction for the disk station. This is from memory, not from a held copy.

For the record, and nothing is asked on it: hazbrief's second Issue of that day (event line 12460, `b87dbb10`) says a
gate's disk need is swap, 8.08 to 9.45 GB, so the launch check's 2 x the tree does not predict a finish. It was not
filed to seldon either. SEL-042's RESULT already knew both runs "would still have been stopped" under AD-034-R28, and
`dispatch.disk_need_factor` is the knob a project with a heavy gate already has. hazbrief-mcp has not set it.

## What factory does meanwhile

factory's FAC-271, filed with this, makes `scripts/disk_where.py measure` read the temporary folders by owning task
and state, swap and the named caches, so a low-disk reading is explained at zero tokens. It removes nothing.
