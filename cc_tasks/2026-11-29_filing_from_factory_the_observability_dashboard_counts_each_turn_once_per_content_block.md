# Filing from factory: the observability dashboard counts each Claude Code turn once per content block, about twice the real tokens

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory OODA-061, from FAC-84 Part D step 1 (a dispatched Claude Code session).

## What was experienced

factory's FAC-84 compared seldon's dashboard (AD-024, `http://localhost:8080/`) with factory's bank over the same
hours, 2026-11-21T08:00:04Z to 2026-11-28T08:00:04Z, in one measure (input plus cache writes plus output):

- seldon's stored `metrics.db` figure: 119,593,505;
- seldon's method re-run by factory: 119,599,291;
- factory's transcript reader (the bank): 60,130,710.

The script and its output are factory's `docs/evidence/fac84/compare_seldon_dashboard_with_bank.py` and `.out.txt`;
the account is entry 1 of factory's `docs/evaluations/2026-11-28_cost_dashboards.md`.

## Why, read from the code

Claude Code writes one transcript line per content block of an assistant message (text, thinking, each tool use)
and repeats the whole message's `usage` on every one of those lines. `scripts/observability_collect.py`
`collect_tokens` (about lines 382 to 400) adds `usage` for every `type: assistant` line, so a message with two blocks
is counted twice, one with five blocks five times. factory's bank keys a turn by `message.id` and counts it once.

## What factory asks

Count each assistant message once: key on `message.id` (falling back to the line's `requestId` or `uuid` when there
is no id) within each transcript, and take that message's usage once. A test with a two-block message whose usage is
repeated would hold it. factory's CLAUDE.md links the dashboard and says it double counts; factory will drop that
clause once this lands.

## What factory does meanwhile

factory reads spend from its own bank statement, which counts each message once. Nothing in factory reads seldon's
figures for a decision.
