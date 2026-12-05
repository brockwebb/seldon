# Filing from factory: a return whose steps run a build, a release or an extraction keeps the 0.1M default Spend and is hard-stopped at its ceiling

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory OODA-295 (the coordinator's check-in), from CTAI-076's hard stop.
**Spend:** est. 0.1M tokens (the filing's own size; seldon sizes its answering task).
Governing: factory F-047 item 8 (a fix of the cause first); seldon SEL-126 and `seldon/core/returns.py`
`DEFAULT_HEADERS`; factory FAC-266 (the spend-ceiling lesson, recounted from 2026-12-02).

## What factory saw

- critical-thinking-ai CTAI-076 (`a7c62126`) was written by `seldon cc return` for squiddy SQ-182. Its header is the
  default: `**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its
  own.` Its steps, from SQ-182's "For critical-thinking-ai" section, are a declaration, a config re-render, a catalog
  and a graph build (`squiddy build`, whose write node takes 36 to 58 minutes), an install and the consumer's
  generated pages and suite. It was hard-stopped at 2026-12-05T04:10:51Z, 140,315 tokens against a 120,000 ceiling,
  before its build (critical-thinking-ai `logs/dispatch/2026-12-04_CTAI-076_*.log`; RESULT on branch
  `worktree-playful-forging-pretzel`, commit `c1772a7`).
- CTAI-077 (`b421ffc5`), written the same way for squiddy SQ-186, carries the same 0.1M default. Its steps are a paid
  one-entry extraction (`squiddy extract`), a release, and the suite. It had not launched. Factory OODA-295 re-filed
  both by hand with a sized Spend (CTAI-076R `fed867d0`, CTAI-077R `d80dc029`, each 0.8M).
- Neither answering RESULT's consumer section set a `**Spend:**` line, so `write_return` used the default.
- The failure class, from factory's register (`scripts/failure_classes.py lookup critical-thinking-ai:CTAI-076`):
  `kind:session_stop:spend_ceiling`, 21 instances in 21 tasks from 2026-10-19 to 2026-12-05. Its one fix is factory
  FAC-266, whose ref names `seldon/core/returns.py` line 68 as the change that raised the return default. CTAI-076 is an
  instance after that fix's date (2026-12-02).

## What factory asks

1. Is the default meant to hold for a return whose consumer steps run a build, a release or a paid extraction, or is
   the answering session meant to set `**Spend:**` in its consumer section whenever its steps do more than edit?
2. If the latter, can `seldon cc return` (or the answering session's Stop gate) refuse or flag a consumer section whose
   steps name a long or paid command (for squiddy: `squiddy build`, `squiddy release`, `squiddy extract`) and set no
   Spend, so the return is sized where the steps are written rather than after a hard stop?
3. How many returns written since 2026-12-02 carry the default and were stopped at their ceiling, across the
   registered repositories.
