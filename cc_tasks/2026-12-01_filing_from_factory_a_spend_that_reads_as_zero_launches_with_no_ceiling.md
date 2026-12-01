# Filing from factory: a task whose Spend reads as zero launches with no spend ceiling, and no record says so

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-01
**Reporter:** factory OODA-133, from factory FAC-139 (task `addaf511`). Evidence: factory
`docs/after_action/2026-11-30_fmea_of_the_factorys_irreversible_guards.md` row S1, and the count in factory
`docs/evidence/fac139/guards_tally.json` (`launched_with_no_spend_ceiling`), read at zero tokens.

## What was experienced

- `seldon/core/stations.py` `spend_ceiling` returns `{"ceiling": None}` when `not estimate`. `spend_tokens` in
  `seldon/core/dispatch.py` returns 0 for a Spend line that matches `\bzero\b` and carries no strict token count.
  So a Spend line that reads as zero gives its session no ceiling. A Spend of zero is never true of a session: it
  spends tokens to load before it does any work.
- The Spend lines that read as zero mostly describe the work's own pipeline, not the session. One example is
  hazbrief-mcp HB-104's "zero model calls".
- 33 launches ran with no ceiling: hazbrief-mcp 32 (7,294,378 tokens in all, the largest 546,929) and seldon 1
  (QC-002, 317,556, before the QC-002 fix that lets a strict count outrank `zero`). The last was on 2026-11-04.
  The code that gives no ceiling is unchanged on seldon main of 2026-12-01.
- No event marks a launch as having no ceiling. `limits_tried` tries the ceiling only where one exists.

## The question

What ceiling does a launch get when its Spend reads as zero? One candidate is the measured floor (the cost of
loading a session) times the factor, which `spend_ceiling` already uses when the estimate is below the floor.
And should a launch that has no ceiling be recorded as such?

This report records what was seen. It proposes no fix.
