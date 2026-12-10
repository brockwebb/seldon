# SEL-165 Part A step 1: where the CLI records its classifier breaker

Date: 2026-12-09. Read by the SEL-165 session. Every read was read-only.

## 1. The dispatch logs: none holds the breaker in a record the CLI writes

`log_scan.py` → `log_scan.txt` read every `logs/dispatch/*.log` in the seven repositories that have one: aacps-ai-policy,
ai-readiness-kg, critical-thinking-ai, factory, hazbrief-mcp, seldon and squiddy (2,840 logs). It looked for the text
`too many classifier denials`, sorted by the type of record it sits in.

| Repository | Logs holding the text, by record type |
|---|---|
| seldon | `user` 77, `assistant` 4 |
| factory | `user` 5, `assistant` 1 |
| critical-thinking-ai | `user` 2 |
| hazbrief-mcp | `user` 1 |
| aacps-ai-policy, ai-readiness-kg, squiddy | none |

The text never sits in a `result` record, a `system` record or a plain (stderr) line. `userrec.py`, run from /tmp
and not kept, checked every conversation record that holds the text. None carries it as the CLI's whole message, such
as a short tool result that opens with `Agent aborted`. Each one quotes code or prose; for SEL-110 it was the Edit
tool's `originalFile` of `seldon/core/stations.py`. The one exception was this session's own log, written while this
search ran.

**Finishes with three or more `classifier_block` events** (`reread.py` → `reread.txt`): seldon has two such launches,
and no other repository records a `classifier_block` at all.
- `48f395a1`: 5 blocks, exit 0, merged.
- `6ab6be91`: 3 blocks, exit 0, merged.

Neither holds a breaker record from the CLI. Each reached a threshold, and the CLI did not stop the run.

## 2. The CLI itself: the shape, from its binary and its documentation

The logs gave no shape, so the task's next source was read.

**Binary.** `strings` was run over the installed CLI, `@anthropic-ai/claude-code` 2.1.337 (`claude.exe`). The text
occurs at two sites. Both are the denial-limit check, and both end
`throw new He("Agent aborted: too many classifier denials in headless mode")`, where
`class He extends Error{... this.name="AbortError"}`. Each throw is guarded by a headless-mode test and a second
condition. The turn loop catches what a turn throws (`catch(V){Be=d(V),...}`). It then builds the run's final
`result` record from it: `ns = Be!==null ? [Be] : ...`, then `{subtype:"error_during_execution", is_error:true,
errors: ns, ...}`. So when the breaker throws, its text reaches the log in the **`errors` list of the `result`
record** whose subtype is `error_during_execution`. The CLI's stderr is merged into the log (`dispatch_worktree._run`)
and is its other channel of its own.

**Documentation** (`code.claude.com`, the declared allowlist, read-only):
- `docs/en/headless.md`: "When a failure happens inside the run ... Claude Code prints the failure as the result on
  stdout." It also says: "With `--output-format stream-json`, denials appear as `permission_denied` system messages,
  and the final result message lists them in `permission_denials`."
- `docs/en/permission-modes.md`, *Repeated-block thresholds*: "The thresholds of 3 blocks in a row and 20 blocks total
  are not configurable." It also says: "A non-interactive `-p` run without a `--permission-prompt-tool` has no prompt to
  fall back to. When repeated blocks reach a threshold, the action doesn't run and Claude keeps working. Claude Code
  doesn't stop the run."

So the current CLI documents that a headless run is **not** stopped at the thresholds. The two launches in section 1
fit that: 5 and 3 blocks, exit 0. The binary still holds the abort, behind a condition this session did not resolve.
When the abort fires, its record is the `result` record's `errors`.

## 3. What the reader takes, and what it refuses

`stations.breaker_in_cli_record` (used by `dispatch._classifier_reading`, read line by line from the launch offset)
takes the breaker from two places only:

- **`result.errors`**: an entry of a `result` record's `errors` list that holds the text;
- **`stderr`**: a plain (non-stream-json) line that holds the text and comes after the CLI's first record. The plain
  lines before that record are `_run`'s header and the launch prompt it quotes. They are the dispatcher's, and a
  prompt can quote anything.

It never reads these, because each is conversation content:
- a `user` record, its tool results and its `tool_use_result`;
- an `assistant` record;
- a `result` record's `result` field, which is the final assistant text;
- a `system` record (for example `task_notification` carries a subagent's summary).

This is the standard cure for in-band signalling: control information is read from the producer's status channel
and never from its payload.

The count fallback ("the breaker from the recorded `classifier_block` count alone") was **not** needed: the CLI's
binary and documentation give the shape. The count is not a breaker either. Per the documentation, a headless run
that reaches 3 or 20 blocks keeps working.

## 4. The fake CLI in the tests

`tests/test_friction002_auto_mode.py` and `tests/test_disp002_breaker.py` printed the breaker as a plain stdout line
`Error: Agent aborted: ...`. No recorded log holds that line, and the binary builds no such line. Both fakes now print
the real form:

```
{"type": "result", "subtype": "error_during_execution", "is_error": true, "errors": ["Agent aborted: too many classifier denials in headless mode"]}
```

## 5. Step 4: the five recorded `classifier_breaker` finishes, re-read (no record changed)

The source is `reread.txt`. Each finish's segment is the launch header last before the finish's time. The CLI's
`session_id` is not the dispatcher's `child_session_id`, so the match by session id found none.

| Finish | Task | Exit | Blocks | Breaker text in | New reader | Transport | Verdict |
|---|---|---|---|---|---|---|---|
| 2026-10-19T16:51 | `eadf9e03` DISP-001R | 0 | 3 | `user` ×5 | no breaker | none | **false** (the CLI did not stop the run: exit 0, RESULT committed) |
| 2026-10-20T00:52 | `881f8fce` DISP-002 | 0 | 5 | `user` ×14, `assistant` ×1 | no breaker | none | **false** |
| 2026-10-20T03:37 | `729a80ba` STD-001R | 0 | 2 | `user` ×1 | no breaker | none | **false** |
| 2026-11-24T21:16 | `8315cc7a` SEL-045R | 0 | 0 | `user` ×1 | no breaker | none | **false** |
| 2026-12-03T11:37 | `a11a308e` SEL-110 | 1 | 0 | `user` ×7 | no breaker | ENOTFOUND; retries 10 of 10 | **false**, and `interrupted` under the new order |

All five were false readings. The first four exited 0 with their RESULT committed, which a real abort would not
leave. SEL-110's work was landed by SEL-122's replay. Under SEL-165 it would have been recorded `interrupted` and
resumed.
