# SEL-228: seldon's graph against its event store, before and after the evented repair

**Before: 106 items. After: 9.** The repairs wrote 175 store lines: 156 from `seldon issue dedupe-links`, then 19 from
`seldon artifact update` and `seldon link create`. Nothing was written by Cypher and no store line was removed. The
9 items left, and why no command can repair them, are in `not_repaired.md`.

## Files

| file | what | how |
|---|---|---|
| `before.txt` | replay-check before any repair | `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- seldon events replay-check --project-dir . --verbose`, 2026-12-11T23:47:27Z to 23:50:03Z, exit 2 |
| `dedupe_ids.txt` | the 78 Issues holding a doubled `REMEDIATED_BY` | the sources of `before.txt`'s live-only `REMEDIATED_BY` edges, `sort -u` |
| `dedupe_output.txt` | `seldon issue dedupe-links $(cat dedupe_ids.txt)` | 2026-12-11T23:50:58Z, exit 0, 78 lines `2 -> 1` |
| `repair_states_and_link.sh`, `repair_output.txt` | the 19 other evented repairs, with each one's reason | 2026-12-11T23:56:03Z, exit 0 |
| `after.txt` | replay-check after the repairs | the same command, 2026-12-11T23:56:25Z to 23:59:11Z, exit 2 |
| `not_repaired.md` | the 9 items left | |

## Step 1: the baseline is SEL-222's 106 items

`before.txt` with the `Unknown event_type` lines removed is identical to SEL-222's
`docs/evidence/sel103_part_c/replay_check_now_verbose.txt`, except for one line. The relationship count is live 7180,
replayed 7096 against SEL-222's 7151 and 7067. Both sides grew by 29 edges written since 2026-12-10T09:38Z, and replay
reproduces them, so the difference is still 84. Every id in every item is the same. The task's stop condition was not
met.

## Step 2: the 78 doubled `REMEDIATED_BY` edges

Before running the repair, a read-only query (`MATCH (i)-[r]->(t) WITH i, type(r), t, count(r) AS n WHERE n > 1`) of
the live graph returned 78 rows: every one an Issue, `REMEDIATED_BY`, `n = 2`, and the same 78 Issue ids as
`dedupe_ids.txt`. No other repeated edge exists. `seldon issue dedupe-links` collapsed each to one copy. It wrote 156
store lines (78 `link_removed`, 78 `link_created`; store lines 24152 to 24307), and the same query then returned 0
rows.

## Step 3: the 28 other items

| items | live / replay | cause found (record) | repair | after |
|---|---|---|---|---|
| 9 AgentRole/Workflow (`6813530a`, `188fc871`, `3d5d178e`, `5d2f0178`, `22e6e45f`, `5e7dec49`, `0adabae9`, `3cf1d01e`, `d40b94e6`) | `active` / `proposed` | Their `proposed -> active` events are the store's legacy lines 1 to 9: no `event_id`, no timestamp, and written **before** their `artifact_created` (lines 31 to 39). Replay applies line order, so each state change met no node. | `seldon artifact update <id> -p state=active` | gone |
| 6 ResearchTasks (`14d2e57a`, `3754fa65`, `38b0698b`, `71bc12e4`, `de84cb6a`, `e5af26f8`) | `completed` / `proposed` | Closed `completed` on 2026-04-18 by a write that left no event (`handoffs/2026-04-18_evolution_burst_closeout.md` lines 12 and 70; `cc_tasks/2026-04-18_phase_c_closure.md` Deliverable 4). Each has only its `artifact_created` (lines 632 to 638). Their live `updated_at` still equals `created_at`. `38b0698b`'s `completion_note` was written the same way, and it was the only other property the log lacked across the 18. | `seldon artifact update <id> -p state=completed` (`38b0698b` also `-p completion_note=...`) | gone |
| 3 DesignNotes (`5d15c856`, `92f7a5bc`, `a3e3810b`) | `proposed` / `final`, `active`, `active` | Their `artifact_created` events (lines 669 to 671) carry `to_state: proposed` and also the caller's `state` inside `properties` (`cc_tasks/2026-04-18_phase_c_closure.md` passed `--property state=...`). Live creation sets the initial state; replay's `props.update(properties)` lets the caller's value win. These are the only 3 such events in the store, but today's code still does it: **Issue `0b18194c`**. | `seldon artifact update <id> -p state=proposed` | gone |
| 1 `PRECEDES` `481d2c09 -> 3dffb4f2` | edge / none | Its `link_created` is store line 14817 (06:02:39Z). Its from-node's `artifact_created` is line 14841 (05:19:25Z), appended 24 lines later. Replay applies line order, so the link met no node. | `seldon link create 481d2c09... precedes 3dffb4f2...` (store line 24341) | gone |
| 2 live-only DesignNotes and their 5 `INFORMS` edges | node / none | Raw Cypher, 2026-04-05: no event names either id. The live nodes lack `authority` and `created_by` and carry Neo4j `datetime()` timestamps. SEL-222's "created at lines 2793, 2842" were governed-sync Documents whose `seldon_artifact_id` names them. | none: no command writes `artifact_created` for an existing id | **left (7)** |
| 2 replay-only ResearchTasks (`b90ebeef`, `c8e02c9f`) | none / node | Lines 11329 and 11330 (2026-10-15, desktop, twins, no `name`). The append succeeded and the projection did not. No log records why. | none: no command projects a past event or withdraws a named line | **left (2)** |

### Why `artifact_updated`, not `artifact_state_changed`, for the 18 states

Each live state is right by the record, so the event has to move replay to the state live already holds:
- `seldon task`/`transition_state` validate from the **live** state. `active -> active` and `completed -> completed` are
  not transitions, so they refuse. `final -> proposed` is no transition either: `final` is not a DesignNote state.
- A `-> completed` event dated today would count as a completion today. `seldon/core/portfolio.py` line 232 counts
  `artifact_state_changed` into a done state by timestamp, and `seldon/core/dispatch.py` `ooda_index` treats the
  newest `-> completed` as the completion time. Six April tasks would appear as this week's throughput.
- An `artifact_updated` that sets `state` is applied by replay as `SET a += props` (`seldon/core/sync.py`), after
  creation. On live it sets the state the node already has. The original transition lines (1 to 9) stay as the
  history.

## Step 4: after

`after.txt`: relationship count live 7102, replayed 7097. That is 7180 minus the 78 removed copies, and 7096 plus the
`PRECEDES` edge. The items left:

| MISMATCH line | before | after |
|---|---|---|
| live-only artifacts | 2 | 2 (`not_repaired.md`) |
| replay-only artifacts | 2 | 2 (`not_repaired.md`) |
| state differences | 18 | 0 |
| live-only relationships | 84 | 5 (the live-only DesignNotes' `INFORMS`) |
| **items** | **106** | **9** |

## Causes, as found

1. **Writes outside the event path.** The `CREATE` projection SEL-101 replaced doubled 78 `REMEDIATED_BY` edges. In
   2026-04, raw graph writes created 2 DesignNotes with 5 `INFORMS` edges and closed 6 ResearchTasks. Repaired except
   the 2 nodes and 5 edges.
2. **Store line order is not causal order, and replay applies line order.** The legacy lines 1 to 9 come before their
   nodes' creation, and line 14817 comes before line 14841. A state change or link that names a not-yet-created node is
   dropped without a word. Repaired for all 10 items.
3. **Live creation and replay disagree on a caller's `state`.** Issue `0b18194c`. 3 items repaired; the code path is
   still open.
4. **A projection that failed after its append.** 2 replay-only twins, cause not recorded. Left.
