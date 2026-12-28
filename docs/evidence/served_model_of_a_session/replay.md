# The old and the new reading over the kept logs (SEL-346)

Run on 2026-12-27 at commit-time code with `replay.py` in this directory: 9 seconds, 11 repositories. `prediction.md` was committed
first (81c61196).

**The two readings differ on 1 launch of 3,067: FAC-598's first. The new one is right there, so the prediction held.**

| | Launches |
|---|---:|
| Kept launches | 3,124 |
| With the model asked for on their command line (read) | 3,067 |
| With a result that names a served model | 3,020 |
| Whose `modelUsage` names more than one model | 31 |
| Old reading: a model other than the one asked for | 1 |
| New reading: a model other than the one asked for | 0 |

The one that differs, factory FAC-598, launched 2026-12-25T00:46:06Z: asked `claude-opus-5-6`; old reading `claude-fable-5-2`,
not ok; new reading `claude-opus-5-6`, ok. Its own turns name `claude-opus-5-6` only.

**What this does not show.** No kept launch holds a real swap, so that a swap is still caught rests on the tests and not on a log.

## The names on a session's own turns

`survey.txt` is `survey.py`'s output, one launch fewer because it ran earlier the same day. A session's own turns name one real
model in every launch, the one its `init` record names. The only other name is `<synthetic>`: 60 messages in 59 launches, each
written by the CLI itself.

## The CLI's own description of the stream

The published pages at code.claude.com could not be read: this task's `Network` header is `none` and the gate refused the four
fetches. Read instead were the descriptions the CLI carries in its binary (2.1.358, a plain byte search):

- `--forward-subagent-text`: "Forward subagent text and thinking blocks as assistant/user messages with parent_tool_use_id set".
- On a subagent's subagents: "each with `parent_tool_use_id` set to the call that started it".
- On the model fallback: "Emitted when the current turn is switched to the configured fallback model because the primary model
  failed [...] Turn-scoped — the primary is re-tried on the next user turn."
- On `usage`: "a per-turn main-loop usage keeps its turn-end value", while `modelUsage` is a running total.

No kept log holds a `model_fallback` or `model_refusal_fallback` record.
