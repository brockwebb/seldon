# AD-035 ADDENDUM 04: a session is judged by the model that served its own turns

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-346
(`cc_tasks/2026-12-27_SEL-346_filings_b6229eb2_and_e713c897_are_answered_a_session_is_judged_by_the.md`), from factory's filing
`b6229eb2`. The operator may override it afterwards.
**Amends:** AD-035-R6 (Amendment 04.1). No new ruling.
**Code:** `seldon/models.py` (`own_turn_models`, `receipt`); `seldon/commands/dispatch.py` (`_model_receipt`).
**Tests:** `tests/test_a_session_is_judged_by_its_own_model.py`.
**Evidence:** `docs/evidence/served_model_of_a_session/` (prediction, survey, replay).

## 1. What was wrong

The receipt read only the session's closing envelope. Where no model's output equalled the envelope's own count, it named the model
with the most output. A subagent's tokens are in that count. Factory's FAC-598 asked for some readers on a second model; they wrote
more than the session did, and finished work was blocked `model_substituted`. The same rule could pass a real swap, if subagents on
the model asked for wrote more. No kept log shows that case.

## 2. Prior art

Internal: AD-035-R6, and squiddy's `model_client._answering_model`, from which the old rule was taken. Its stated case is a small
side call. External: the CLI's own description of its stream, read from its binary because the task has no network. The published
page was not read. Quotes are in the evidence directory's `replay.md`.

## 3. The ruling, as amended

<a id="AD-035-R6-SEL-346"></a>Amendment 04.1, of AD-035-R6: Where the call's stream is held, as it is for every dispatched session, the served model is read from the session's own turns: the `assistant` records with no `parent_tool_use_id`, leaving out those the CLI wrote itself under the name `<synthetic>`. If any own turn was served by a model other than the one requested, the session is `model_substituted` and the receipt names that model. A model that served only subagents or side calls is listed in `side_models` and decides nothing. A session whose own turns name no model, and a call of which only the envelope is held, are read from the envelope as before. A session with no result object still has no receipt.

## 4. What follows from it

- **One own turn on another model is a substitution.** The CLI's fallback is scoped to a turn, so a session can be swapped for one
  turn and come back. R6 says a mismatch stops the unit, and gives no share below which it does not. The old rule passed such a
  session. None is in the kept logs.
- **A task may choose its subagents' models.** The receipt lists them.
- **A call held only as an envelope keeps the old rule,** which is right while the call starts no subagent. Three places in seldon
  use it: the paper audit, the lock's refresh, and one probe script. The audit's call does not forbid subagents; none has been seen.

## 5. What to watch

`dispatch_finished` records with `failure: model_substituted` whose log holds no own turn by another model. Expected: zero.
`replay.py` prints every launch either reading calls substituted.
