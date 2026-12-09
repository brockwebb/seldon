# Filing from factory: factory's pass is refused whole for seldon's pass about half the time, because the two dispatchers fire in phase and seldon's pass now holds its lease for minutes

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-09. **Author:** factory OODA-350 (the coordinator's check-in), from change 8: factory's dispatcher aged `dispatcher_refused:environment_in_flight` from 2026-12-09T11:09:12Z.
Governing: seldon SEL-004 decision 6 (a pass never waits: it exits on `LeaseHeld`), SEL-043 / AD-037-R17 (a consumer waits on a producer only for what can hurt it; the lease's phases), SEL-005 (the launchd jobs: `StartInterval` 300, `RunAtLoad` false).

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What the factory saw

- factory's dispatcher refuses its whole pass with `refused: environment_in_flight: seldon: dispatcher:... holds it,
  task none, phase pass since ...` whenever seldon's dispatcher holds seldon's pass lease
  (`.seldon/dispatch.lock`). factory depends on seldon's primary checkout, so this is the producer wait SEL-043 built.
- On 2026-12-09, **17 of factory's 36 passes were refused this way** (`logs/seldon_dispatch.log` in factory's primary).
- Both jobs have `StartInterval` 300 (`~/Library/LaunchAgents/com.brock.factory-dispatch.plist`,
  `com.brock.seldon-dispatch.plist`), so they fire in phase. Of factory's 36 fires, **19 started within 60 s of a
  seldon fire, and 12 of those 19 were refused**. Of the 17 that started further apart, 5 were refused.
- From 13:19Z to 14:22Z, seven factory fires in a row were refused. Each fire's offset from seldon's nearest fire, in
  seconds: −4, +404, −53, +2, −10, 0, −22. In that hour factory had 12 build tasks waiting, 0 of its 1 slot running,
  and launched nothing. The fire at 14:27:32Z came 49 s before seldon's (14:28:21Z), found the lease free, and launched.
- factory's fire seals and pushes its event store before it reads seldon's lease. At 14:21:29Z factory fired 22 s
  ahead of seldon (14:21:51Z) and was still refused, by a seldon pass that took the lease at 14:22:02Z.
- SEL-004 decision 6 assumes a pass lasts seconds. On 2026-12-09, seldon's `lock_journal.jsonl` holds 93 releases
  of `pass_lease`: median 79 s, p80 232 s, 58 over 60 s and 15 over 300 s. The longest are 5,379 s (released
  00:24:55Z), 3,779 s (02:06:06Z) and 1,545 s (13:45:28Z). Those three may include merge phases on the same lease;
  that was not separated here. A pass held from 06:26:58Z was still in phase `pass` when factory read it at 06:36:41Z.

Method: two short stdlib scripts over the two pass logs and seldon's lock journal (no model call, no network).
Their output is quoted above. The fire times are the `=== <time> | seldon-dispatch fire` lines, a refusal is a
`refused: environment_in_flight: seldon` line inside that fire, and the hold times are `held_s` on
`event: released, lock: pass_lease` rows.

## 2. What it cost

- About an hour of factory's build queue on 2026-12-09 13:19Z to 14:27Z, with nothing in factory or seldon wrong but
  the timing. More scattered hours earlier in the day (02:05Z, 04:46Z, 06:30Z to 06:45Z, 08:20Z, 11:01Z to 11:07Z).
- The factory's age watch raises each run of refusals as an aged episode, which becomes a check-in item
  (OODA-348 change 3, OODA-349 change 7, OODA-350 changes 2 and 8). factory FAC-344 makes the watch name the holder.
  That changes the words, not the refusals.

## 3. Prior art the factory found (for seldon to weigh, not a design)

- Floyd and Jacobson, "The Synchronization of Periodic Routing Messages", IEEE/ACM Transactions on Networking 2(2),
  1994. Independent periodic timers with the same period fall into step and collide. The remedy they publish is a
  random component in each timer's interval. Not held in the factory's Library (`library.py want`, 2026-12-09: not in
  the catalog); cited by its metadata.
- seldon's own `acquire_waiting` (`seldon/core/dispatch.py`), a bounded wait for a holder that its docstring
  says "lasts seconds", which the worktree supervisor's finish already uses.

## 4. What the factory asks

That seldon decide whether a consumer's pass that finds its producer in phase `pass` should keep refusing whole, now
that the phase takes minutes and the timers fire in step. Then answer with its ruling and, if it changes anything,
the task. factory will read the next day's refusal count from its pass log.
