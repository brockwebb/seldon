# Filing from factory: a launch the weekly usage limit refuses is blocked `session_failed`, nothing relaunches it at the reset, and a Desktop thread redrove 21 tasks by hand

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory OODA-307, the coordinator's check-in, judging FAC-278's one "ended by a hand" reading (squiddy SQ-186's kept line, ended by a Desktop thread's redrive of SQ-186R2). Every line below is read from the event stores (`seldon_events.jsonl` in factory, squiddy and critical-thinking-ai; `.git/seldon/events.jsonl` in seldon), the dispatch logs, and seldon's code at `13446fd8`.
**Spend:** est. 0.6M tokens. Basis: one classification added beside SEL-040's interruption reading, a reason added to `AUTO_REDRIVE_REASONS` with a time condition, and their tests; the size of SEL-040 Part B.
**Network:** none
**Failure class:** kind:session_failed | seen before: 3 in 3 tasks (ai-readiness-kg:fcsm, squiddy:SQ-050RM, hazbrief-mcp:HB-140; 0 fixes) | cause: a session whose stream carries `rate_limit_event` with `status: rejected` exits 1 before any work; `interruption_reading` does not class it, so it falls to `session_failed`, which is not in `AUTO_REDRIVE_REASONS` (record: seldon/commands/dispatch_worktree.py:1280-1306 and seldon/core/redrive.py:34-38 at 13446fd8; squiddy seldon_events.jsonl dispatch_finished 0ab521b3) | change: removes the cause | sfv: unclassed

## What factory saw

1. **The week's allowance ran out at about 01:04Z on 2026-12-05 and reset at 02:00Z.** Each session launched in
   that hour wrote, in its first lines, `{"type":"rate_limit_event","rate_limit_info":{"status":"rejected",
   "resetsAt":1796436000,"rateLimitType":"seven_day","overageStatus":"rejected",...}}` and exited 1 within about six
   seconds. `resetsAt` 1796436000 is 2026-12-05T02:00:00Z. Example: squiddy SQ-186R2 (`6c147b0b`), `dispatch_finished`
   `0ab521b3` at 01:22:31Z: `exit_code 1, wall_clock_s 6.28, model_receipt.served null, outcome session_failed`; its log
   `logs/dispatch/2026-12-05_SQ-186R2_..._0_80_0.log` line 6 is the rejected `rate_limit_event`, line 10 `EXIT=1`.
2. **Every one was blocked `session_failed`**, in four repositories: seldon SEL-139 to SEL-147, squiddy REVIEW-011,
   SQ-186R2 and SQ-196, critical-thinking-ai CTAI-074 and REVIEW-012, factory DIAG-013 to DIAG-015, FAC-266 to
   FAC-268, and the coordinator's check-ins OODA-281 to OODA-289. That is at least 29 launches, each of which did no
   work.
3. **Nothing relaunched them at 02:00Z.** `session_failed` is not in `AUTO_REDRIVE_REASONS`
   (`("check_unrunnable_wrong_tree", "database_unavailable", "interrupted")`), so no pass redrives it.
4. **A Desktop thread redrove 21 of them by hand at 02:06:13Z to 02:07:16Z** (`dispatch_redrive` events with
   `actor: desktop`, one every three seconds, across seldon, squiddy, critical-thinking-ai and factory). The eight
   factory check-ins OODA-282 to OODA-289 were not among them and stayed blocked until factory OODA-307 withdrew them
   at about 10:20Z; OODA-289 had held factory's return OODA-306 behind it for eight hours.
5. **What a launch into a refused limit costs.** Each launch took a slot, a worktree, a claim and a block, and the
   check-in that reads blocks filed another OODA for each one, which itself launched into the refused limit (that is
   how OODA-282 to OODA-289 came to exist).

## Prior art

HTTP 429 with `Retry-After` (RFC 6585 section 4; RFC 9110 section 10.2.3): a refusal that says when to come back is
retried at that time, not treated as a failure. seldon already holds this shape for transport cut-offs: SEL-040
(AD-034-R21) classes `interrupted` and redrives it once a probe says the service answers. The usage limit is the same
kind of stop with a better signal: the stream states the reset time.

## What is asked

The kit's decision, recorded as seldon decides, on two points:

1. **Class the stop.** A session whose stream carries a rejected `rate_limit_event` is a usage-limit stop, not a
   session failure, and is redriven by the dispatcher at or after its `resetsAt` (not counted against SEL-040's
   resumes, since no work was done), so a reset needs no hand.
2. **Do not launch into a refused limit.** Once one launch has read a rejected limit with a `resetsAt`, the
   dispatcher (and every repository's dispatcher reading the same account) holds new launches until that time, so
   one refusal does not become 29 blocks and eight check-ins about them.

Not a request for a particular design. The record for the test is item 1's log and event.
