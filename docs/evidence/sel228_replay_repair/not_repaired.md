# SEL-228: the 9 items no seldon command can repair, and why

`after.txt` lists 9 replay-check items. Each one is below with its record and the reason no seldon command can write the
compensating event. None was written by Cypher, and no store line was removed (AD-040-R4).

## 2 live-only DesignNotes and their 5 `INFORMS` edges (7 items)

| id | name | live `created_at` | edges |
|---|---|---|---|
| `a3defc3f-aceb-4d8b-a968-f0235c169a07` | `sprint_contracts_for_cc_tasks` | `2026-04-05T13:28:13.116000000+00:00` | `INFORMS` AD-020 `886086a5`, AD-021 `8fce3818` |
| `c28689c9-153f-4a0d-9f3f-25221b940d7c` | `hard_threshold_gating_for_mechanical_qc` | `2026-04-05T13:28:23.924000000+00:00` | `INFORMS` AD-016 `9ad12dbc`, AD-018 `e0857685`, AD-020 `886086a5` |

**Record.** These nodes were written by raw Cypher on 2026-04-05, not by seldon:
- No store line has an event whose `payload.artifact_id` (or link end) is either id. SEL-222 cited store lines 2793 and
  2842 as their `artifact_created` events. That was a substring match: those lines create **Documents** `3578e2c4` and
  `4a1e5fc1` (governed sync, 2026-09-12), whose `seldon_artifact_id` property names the DesignNote.
- The live nodes have no `authority` and no `created_by`, which every seldon creation sets
  (`seldon/core/artifacts.py` `plan_artifact`). Their `created_at` has nanosecond precision (`.116000000+00:00`), which
  is Neo4j's `datetime()`, not seldon's `_now_iso()`. The edges' `created_at` is a Neo4j `DateTime` value, not a string.

**Why no command can write it.** The compensating event is an `artifact_created` carrying the node's **existing** id.
`seldon artifact create` always mints a new id: `plan_artifact` takes `artifact_id=None` from every CLI caller, and no
command passes one. A twin with a new id would add a third DesignNote, leave the live-only one in place, and not match
the governed Documents' `seldon_artifact_id`. A `link_created` for the 5 edges would replay to nothing, because replay
has no node to attach them to (`seldon/core/graph.py` `create_link` matches both ends). `seldon rebuild` would make
replay and live agree only by deleting these 7 items from the live graph.

**What would repair it.** A command that writes `artifact_created` for an existing live node with that node's id and
properties (an "adopt" of out-of-path state), followed by `seldon link create` for the 5 edges. That is a code change,
outside this task's Touches.

## 2 replay-only ResearchTasks (2 items)

| id | store line | timestamp | actor |
|---|---|---|---|
| `b90ebeef-f41a-4e15-a5e6-ea4739047332` | 11329 | 2026-10-15T17:20:51Z | desktop |
| `c8e02c9f-8e0b-4c80-b497-1ebf92e1cd91` | 11330 | 2026-10-15T17:21:00Z | desktop |

**Record.** Each has one event, an `artifact_created` (`to_state: proposed`, no `name`, the same description: the
DISP-c7 MCP prior-art defect `module 'seldon.core.prior_art' has no attribute 'calling_project'`). They are twins 9.5
seconds apart, and the second looks like a retry of the first. No live node has either id. `commit_writes` appends to
the store and then projects, so the append succeeded and the projection did not. No log in
`$SELDON_PRIMARY_CHECKOUT/logs/` records the failure. `handoffs/2026-10-17_desktop_sq8_friction_class_ad038_work_order.md`
lines 68 and 69 list them as created. The defect they describe was fixed by DISP-c7 Parts A-B (`f7d4b1da`).

**Why no command can write it.** Agreement needs one of two events:
- A live node with the same id. No command projects an existing store event onto the live graph except
  `seldon rebuild`, which replays the whole store and would delete the 7 live-only items above.
- An `events_discarded` record with `withdrawn_in_store: true` naming lines 11329 and 11330, which replay skips
  (`seldon/core/sync.py` `withdrawn_ids`, AD-040-R4). The only writer of that record is the dispatcher's discard path
  for a withdrawn task's own session lines (`seldon/commands/dispatch_worktree.py`, around line 3570). No command
  withdraws arbitrary lines.

An `artifact_state_changed` to `withdrawn` would not help: replay would still produce the node, and replay-check
compares presence before state.

**What would repair it.** A command that withdraws named store lines with an `events_discarded` record and a reason
(the twins are an unprojected duplicate of a fixed defect), or one that projects a named past event. Either is a code
change, outside this task's Touches.
