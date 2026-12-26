# Replay: squiddy's three held tasks, predicted beside actual (SEL-328, 2026-12-26)

The act itself (`dispatch_worktree.complete_returned`) ran on a clone of squiddy with its store copied and a throwaway graph that
held the three tasks and their filings. squiddy, critical-thinking-ai and their graphs were only read. The clone and the
graph are removed. Script: `replay.py`; the prediction was written before the code (`prediction.md`).

| Task | Its merge, and the evidence | Its return, in critical-thinking-ai | Predicted | Actual | The filing it answered |
|---|---|---|---|---|---|
| SQ-180 `3f38eaec` | `114c977c`, pass record scoped by `tree_paths` | CTAI-073, filed | completes | completed | `1fd5bf30`: proposed, now completed |
| SQ-183 `7939522d` | `b09b5b46`, pass record scoped by `tree_paths` | CTAI-074, filed | completes | completed | `5a9496cb`: proposed, now completed |
| SQ-267 `36da6f1a` | `255f71e9`, scoped `gate_run` `fb43a282` | CTAI-200, filed | completes | completed | `fe9556d1`: proposed, now completed |

**Every other blocked task in nine stores: predicted no change, and none changes.** Of the tasks blocked now, only these three
record a merge that the rule admits. The first run also read a fourth, squiddy `d17c952c`, and refused it: its finish is
`parts_not_in_merge`. Squiddy had taken it up again by the second run.

**The first run was refused, by the replay and not by the rule:** the clone had no `.venv`, so squiddy's dispatch block did not
load. The act left the three blocked and wrote that as the reason. The clone now links squiddy's `.venv`.

**The reading that shows the fix holds** is live: once the release that carries this is `current` in squiddy, its next pass
completes the three by itself. After that, the number to watch is tasks blocked `return_unfiled (merged)` whose return is filed
for longer than one pass. It was 3 on 2026-12-26, the oldest for 23 days; expected 0.
