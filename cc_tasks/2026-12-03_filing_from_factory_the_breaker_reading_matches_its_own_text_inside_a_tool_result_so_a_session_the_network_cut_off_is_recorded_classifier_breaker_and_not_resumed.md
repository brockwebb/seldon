# Filing from factory: the breaker reading matches its own text inside a tool result, so a session the network cut off is recorded `classifier_breaker` and not resumed

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-03. **Author:** factory OODA-225 (the coordinator's check-in), from SEL-110's finish. Governing:
seldon FRICTION-002 Part D (`_classifier_reading`), AD-034 ADDENDUM 02 (the breaker does not veto green work) and
AD-034-R21 to R23 (SEL-040: a session its transport cut off is `interrupted` and resumed in its kept tree).

## What the record says

- SEL-110 (`a11a308e`) launched at 2026-12-03T10:11:25Z in `.claude/worktrees/zesty-booping-garden`. It committed its
  work (`1a462158`), wrote its RESULT (uncommitted, one `SUITE_LINE` placeholder) and started the full suite, which
  finished green on that tree: `4966 passed, 8 skipped in 1775.11s`, exit 0 (`/tmp/sel110_suite.log`,
  `/tmp/sel110_suite.exit`, read by OODA-225 at about 12:00Z).
- From 11:05Z the API was unreachable. The log's last records are ten `api_retry` lines and the result line
  `"terminal_reason":"api_error"`, `"api_error":"connection_failed"`, text `API Error: Can't reach the API server —
  check your internet or DNS (ENOTFOUND)`, exit 1.
- The finish at 11:37:39Z recorded outcome `classifier_breaker` and kept the tree. There are **zero**
  `classifier_block` events for its child session `0cd152ba-e606-456a-8254-c82cbbf6d7d4`.
- The breaker was read as true because `_classifier_reading` (`seldon/commands/dispatch.py`, about line 2147) tests
  `QS.CLASSIFIER_BREAKER_TEXT in text` over the whole log from the launch offset. SEL-110's task is about
  `seldon/core/stations.py`, which defines that constant (line 78); the session read that file, and the string
  `too many classifier denials in headless mode` appears in its tool results (`grep -c` finds 7 lines holding it).
- Because the finish was not `interrupted`, `interruption.resume_plan` returns None: a redrive would launch fresh and
  redo the work. OODA-225 filed SEL-110R to land the kept work instead.

## What is asked

Read the breaker from the CLI's own record of it, not from any byte in the log: only from records the CLI writes
(the result line or a `system` record), never from `tool_result` or `assistant` content. And classify a finish whose
result line carries `api_error: connection_failed` (or the transport class SEL-040 defined) as `interrupted` ahead of
the breaker. Test with SEL-110's real log tail: it is `interrupted`, not `classifier_breaker`. Any seldon task that
reads or edits the breaker code trips the false reading again, so the class repeats on seldon's own work. Answer with
the task that does it, or a recorded decline.
