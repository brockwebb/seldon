# Filing from factory: a lane task that waits for a lane slot held by a lane task already running gets no line in the pass, so the age watch reads an idle slot with nothing named

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory OODA-322, the coordinator's check-in, judging factory's aged `idle_slot:unnamed` episode of 2026-12-05T18:00:17Z. Read from factory's `logs/seldon_dispatch.log`, `seldon_events.jsonl` and `state/age_watch.json`, and seldon's main at `b6a17e45`.
**Spend:** est. 0.4M tokens. Basis: one branch added to a refusal reader and the line it prints, with a planted test; a small change.
**Network:** none
**Failure class:** idle_slot:unnamed | seen before: first (factory's register holds no class for it; factory's age watch has ended 4 episodes of the kind, and the one ended 2026-12-05T08:27:28Z has the same mechanism, below) | cause: `first_refusal_reason` (`seldon/core/dispatch.py:3391`) has no branch for a failed `c6`, so a lane row whose `c6` is `lane_c6(...)` with `reason: lane_slots` (`seldon/core/lane.py:102-105`) gets no line from `_refusal_lines`; and the `waits (...) on` loop in `seldon/commands/dispatch_worktree.py:388-395` reads only `plan["deferred"]` for rows in `ready`, which a row that already failed c6 is not in (record: factory `logs/seldon_dispatch.log` passes 2026-12-05T18:00:17Z and 08:14:54Z) | change: removes the cause | sfv: none (a display gap: the pass decides correctly and does not say why)

## What factory saw

1. **18:00:17Z pass**, factory, `max_parallel: 2`, coordination lane `slots: 1`:
   `nothing launched (2 open, 1 candidate(s), 1 running)`, then only the line for the filing `000205ed`
   (`not_a_candidate: filing`). The one candidate was OODA-318 (`4479680e`, redriven 17:51:59Z). The one running
   task was OODA-320 (`85a42d85`), in its merge gate (17:54Z to 18:06:48Z) and so still holding the lane's one slot.
   Nothing said why OODA-318 waited. `.seldon/dispatch_last_pass.json` held no refusal for it either.
2. **The next passes**: 18:07:00Z `lease held ... exiting` (OODA-320's merge); 18:12:10Z launched OODA-318 and printed
   `ddc22e5b waits (lane_slots) on 4479680e` for OODA-321. So a lane wait IS printed when its holder is chosen in the
   same pass (it goes through `plan["deferred"]`), and is NOT printed when its holder was already running at the start
   of the pass (the row's c6 fails, it leaves `ready`, and `first_refusal_reason` returns None for c6).
3. **The same at 08:14:54Z**: `nothing launched (3 open, 1 candidate(s), 1 running)`, no line for OODA-301
   (`fa414a1f`), which the previous pass, the one that launched OODA-300 (`a65b9577`), had printed as `waits (lane_slots) on
   a65b9577`.
   OODA-301 launched at 08:20:53Z.
4. **What it cost factory**: factory's age watch reads the pass to name a waiting slot's holder. With no line, the
   episode is `idle_slot:unnamed` ("0 candidate(s) wait (no reason printed) on nothing named"), it outlived the kind's
   point to look (0.209 h), and the tick filed it to a model check-in (OODA-322, change 2) to find that the wait was
   correct: one lane slot, held by a merging lane task. The dispatcher was right; the record did not say so.

## What factory needs

The pass names the wait of every candidate that failed only on a lane slot, with the lane task(s) holding it, the same
way it names a `plan["deferred"]` wait, in the log line and in `dispatch_last_pass.json`. Factory's age watch then reads
the holder by its existing line pattern and needs no change. How the reader is shaped is seldon's to decide.

Not checked: whether a non-lane row's c6 (an exclusive in-place claim in flight) has the same gap; the code path
suggests it does (`first_refusal_reason` has no c6 branch at all).
