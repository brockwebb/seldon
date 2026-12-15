# Filing from factory: a return is sequenced after a task the dispatcher blocked days before, so the return waits on a task nothing will move

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-15. **Author:** factory OODA-455 (the coordinator's check-in of 2026-12-15T12:40Z), changes 1 to 5.
Governing: seldon AD-036-R12 and R16 (a return is sequenced after the consumer's latest open task); SEL-052 (`latest_open` passes over a filing and a FUTURE task, because a return written `After:` one "waited with nothing saying it would"); SEL-258 (it also passes over a task whose `at: launch` premise waits for a later date).

**Failure class:** predecessor_unfinished | seen before: 1 (seldon:SEL-258) | cause: `seldon/core/returns.py` `latest_open` takes the consumer's newest task in `OPEN_STATES`, which is `("proposed", "accepted", "in_progress", "blocked")`; a task the dispatcher blocked `session_failed` is open, so when it is the newest one with a file the return is written `After:` it and waits until a person or a check-in moves it (record: seldon/core/returns.py:62 and 565-587 at seldon main of 2026-12-15; factory's event store, event da330ba1 `link_created` from c6573685 to e0186d4d at 2026-12-15T11:53:13Z) | change: removes the cause | sfv: none (a deterministic rule in seldon's code; no state was lost, invented or superseded)

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What the factory saw

- factory OODA-381 (`c6573685`) was blocked by the dispatcher at 2026-12-12T08:25:37Z: `session_failed (exit 1)`.
  Its log ends on the seven-day usage limit. Its kept branch holds no commit past its registration. seldon SEL-252's
  RESULT says it was "answered by hand on 2026-12-12 and 2026-12-13"; factory OODA-385 took its batch again. It
  stayed `blocked`, and the dispatcher recorded `dispatch_held` for it once a day (12-12, 12-13, 12-14, 12-15).
- At 2026-12-15T11:53:13Z `seldon cc return` for SEL-258 wrote factory FAC-462 (`e0186d4d`) with `After:
  2026-12-12_OODA-381_...` and a `precedes` link from OODA-381. SEL-258's RESULT calls OODA-381 "a live open task".
  It was the newest open task with a file that was not a filing, a FUTURE task or a dated wait.
- FAC-463 (`ea80de86`), SEL-259's return, was then written `After:` FAC-462.
- Factory's pass record (2026-12-15T12:49:13Z) listed FAC-462 as `predecessor_unfinished: c2`, "waits on c6573685
  OODA-381 (blocked)", and FAC-463 behind it. With the other open tasks dated waits (FAC-349, FAC-414, FAC-415),
  factory's build queue launched nothing for 0.8 h and its age watch raised five episodes to a check-in.
- Factory's check-in OODA-455 superseded OODA-381 by OODA-385 (`2c28ace9`) at 2026-12-15T12:53Z, which released
  FAC-462. That clears this instance, not the rule.

## 2. What factory does meanwhile

Nothing in code. A check-in that finds a return behind a blocked task supersedes, replays or redrives the blocked
task, as OODA-455 did.

## 3. What factory would want answered

Whether a task in `blocked` (a dispatcher's block, a hold, a merge block) is a task a return may be sequenced
after, given SEL-052's reason for passing over a filing and a FUTURE task ("waited with nothing saying it would").
A return behind a merge-blocked task with finished work may be what is wanted; a return behind a task blocked
`session_failed` for three days is not.
