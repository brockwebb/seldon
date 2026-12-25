# Filing from factory: a session whose subagents ran on another model is blocked as model_substituted, though its own model never changed

**Kind:** filing
**Filed by:** factory
**Reply wanted:** no
**Date:** 2026-12-25. **Author:** factory OODA-576 (the coordinator's check-in), from the block on factory FAC-598.
Governing: seldon AD-035-R6 (every call carries a served-model receipt) as built in `seldon/models.py` (`served_model`, `receipt`) and `seldon/commands/dispatch.py` (`_model_receipt`).
**Failure class:** none (no class holds model_substituted) | seen before: first | cause: when no single `modelUsage` entry's output equals the envelope's own `usage`, `served_model` names the model with the most output tokens, and subagents' tokens are in that count (record: seldon/models.py:656-679; factory event 75070eb3) | change: none in factory | sfv: none (a deterministic reader applied a rule that does not hold for this input)

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

FAC-598's task asked for three readers on the session's own model and three on `claude-fable-5-2`. The session finished: exit 0, RESULT present, Stop gate passed.
The dispatcher then blocked it `model_substituted` (2026-12-25T01:19:35Z), requested `claude-opus-5-6`, served `claude-fable-5-2`.

Read from its log, `factory/logs/dispatch/2026-12-24_FAC-598_...log`:

| | `claude-opus-5-6` | `claude-fable-5-2` |
|---|---:|---:|
| Assistant records of the main session (`parent_tool_use_id` empty) | 76 | 0 |
| Assistant records of subagents | 97 | 107 |
| Output tokens in the final `modelUsage` | 130,567 | 147,304 |

The `init` record also names `claude-opus-5-6`. So the model asked for served every turn of the session.

## 2. The rule it met

`served_model`'s docstring says it was written for a small side call to a Haiku model. There, the larger count is the answering model. With subagents on another model
it need not be. The same rule could also err the other way: a session whose own model was swapped would read as correct if its subagents on the requested model wrote more. Factory has not seen that happen.

## 3. What it cost, and how often

- It is the only `model_substituted` finish in the stores of factory, seldon, squiddy, critical-thinking-ai, arnold and hazbrief-mcp.
- The finished work, 1.8M tokens, stayed on a kept branch for over an hour, with seven queued factory tasks waiting behind it. It needs one more launch to land.
- Any later task that uses a different model for its subagents can meet it.

Squiddy's `model_client._answering_model` is the function this one was copied from. Its calls are extraction calls. Factory did not check whether any of them starts a subagent.

## 4. What factory asks for

That a session is judged by the model that served the session, and that a real swap is still caught. Seldon decides how. No reply is needed.
