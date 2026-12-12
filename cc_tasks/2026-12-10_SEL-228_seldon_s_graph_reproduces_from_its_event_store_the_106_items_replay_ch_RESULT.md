# RESULT: SEL-228, seldon's graph against its event store: 106 replay-check items before, 9 after

**Date:** 2026-12-11. **Task:** `cc_tasks/2026-12-10_SEL-228_seldon_s_graph_reproduces_from_its_event_store_the_106_items_replay_ch.md`
(task `2bc9af4c`). No addenda (globbed: none exists).
**Recall used:** seldon:2026-12-10_SEL-222_sel_103_part_c_is_judged_seldon_s_store_reading_a_week_after_its_cut_o_RESULT.
Its judgment named the 106 ids, which gave the baseline. Checked against the store, its "created events at lines 2793,
2842" for the live-only DesignNotes turned out to be Documents that only reference them, so those 2 nodes were
re-classed as raw-Cypher writes. The other hits (SEL-224, SEL-101, SEL-085, SEL-092, AD-040-R4, AD-029-A, AD-034-R16)
are the task's own citations or unrelated. AD-040-R4 was followed as the task states it.
**Spend:** 155,715 tokens at `part_complete` Part A (est. 0.4M), wall 824.4 s.
**Evidence:** `docs/evidence/sel228_replay_repair/` (`summary.md` in full, `not_repaired.md`, `before.txt`,
`after.txt`, `dedupe_ids.txt`, `dedupe_output.txt`, `repair_states_and_link.sh`, `repair_output.txt`). Commit `abb0945f`.

## Before and after

| MISMATCH line | before (`before.txt`, 23:47Z) | after (`after.txt`, 23:56Z) | repaired by |
|---|---|---|---|
| live-only relationships | 84 | 5 | 78 `REMEDIATED_BY` copies: `seldon issue dedupe-links` (156 lines, `link_removed` + `link_created`). 1 `PRECEDES`: `seldon link create` |
| state differences | 18 | 0 | `seldon artifact update <id> -p state=<live state>` (18 `artifact_updated`) |
| live-only artifacts | 2 | 2 | none: `not_repaired.md` |
| replay-only artifacts | 2 | 2 | none: `not_repaired.md` |
| **items** | **106** | **9** | |

The baseline is SEL-222's 106 items, id for id. The only line that differs is the relationship total (7180/7096 against
7151/7067): both sides grew by 29 edges written after 2026-12-10T09:38Z. The stop condition was not met. Store lines
written: 175 (24152 to 24307, 24323 to 24341). Nothing wrote the graph by Cypher, no store line was removed, and the
seal, the ref, the placement and `docs/evidence/sel091/data.py` were not touched.

**Why `artifact_updated` for the 18 states.** Every live state is right by the record. `transition_state` validates
from the live state, so it refuses `active -> active`, and `final` is no DesignNote state. A `-> completed` event dated
today would count 6 April tasks as this week's completions (`portfolio.py` line 232, `dispatch.ooda_index`). Replay
applies an `artifact_updated` after creation. The full reasoning is in `summary.md`, step 3.

## The 9 left (`not_repaired.md`)

- **2 live-only DesignNotes, `a3defc3f` and `c28689c9`, and their 5 `INFORMS` edges.** These were written by raw Cypher
  on 2026-04-05: no event names either id, and they have no `authority`/`created_by` and Neo4j `datetime()`
  timestamps. No command writes `artifact_created` for an existing id. Re-creating them would mint a new id, and the
  edges cannot replay without their nodes.
- **2 replay-only ResearchTasks, `b90ebeef` and `c8e02c9f`.** These are twins from 2026-10-15 at store lines 11329 and
  11330. The append landed, the projection did not, and nothing records why. No command projects a past event, and
  the only `withdrawn_in_store` writer is the dispatcher's discard path. `seldon rebuild` would delete the 7 live-only
  items above.

**Failure class:** first | seen before: first | cause: writes outside the event path (the `CREATE` projection SEL-101 replaced, 78 doubled `REMEDIATED_BY`; 2026-04 raw writes, 6 ResearchTasks closed and 2 DesignNotes with 5 `INFORMS` created), store line order that is not causal order under a replay that applies line order (legacy lines 1 to 9 before their nodes' creation at 31 to 39, and line 14817 before 14841), live creation and replay disagreeing on a caller's `state` (lines 669 to 671, Issue `0b18194c`), and an unrecorded projection failure after an append (lines 11329, 11330) (record: docs/evidence/sel228_replay_repair/summary.md, "Causes, as found") | change: removes the cause

What "removes the cause" covers, and what it leaves out. It removes the cause for the 97 repaired items: each now has
the event its live state needed. It does not close the third cause's code path. `seldon artifact create -p state=...`
still makes the mismatch, and that is Issue `0b18194c`. The 9 items left stand as `not_repaired.md` says.

## For the coordinator (candidate filings, none fixed here)

1. **Issue `0b18194c` (filed).** `plan_artifact` keeps a caller's `state` in the event's `properties`, and replay
   (`sync._apply_event`, `props.update`) lets it beat `to_state`. Any `seldon artifact create X -p state=...` today
   makes a new replay-check mismatch. Fix: refuse `state` at creation, or apply `to_state` last in replay.
2. **Replay drops an event that names a node not yet created, and says nothing.** `create_link` and `change_state`
   `MATCH` and do nothing when the node is missing. 10 of the 106 came from this. A replay that counted such misses, or
   replay-check reporting them by store line, would have named this cause directly. Whether the common-dir store can
   still append out of causal order (SEL-222 counted 47 adjacent timestamp inversions after the cut-over) is not
   established here.
3. **An adopt command for out-of-path live state.** A command that writes `artifact_created` with an existing node's id
   and properties would clear the last 7 items.
4. **A command that withdraws named store lines** with an `events_discarded` record and a reason would clear the 2
   replay-only twins without a rebuild.

## Acceptance

- `check: test -f docs/evidence/sel228_replay_repair/summary.md` passes (run in this worktree before `part-complete`:
  `CHECK_PASS`).
- `seldon dispatch part-complete --part A` exit 0.
