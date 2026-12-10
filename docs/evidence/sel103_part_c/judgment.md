# SEL-103 Part C, judged: seldon's store a week after its cut-over, read against AD-040 section 8

**Verdict: right.** No AD-040 section 8 reading follows seldon's cut-over (2026-12-03T04:53:22Z, `d98960d6`, first
seal `40d0364d`). The reading judged is factory's committed `docs/evidence/sel103/week_after_cut_over.txt` (`3dcdc508`,
2026-12-10T04:56Z to 04:59Z). The before side is `docs/evidence/sel103/data_before_cut_over.txt` and the replay-check
of the cut-over's sealed store (section 2).

Task: SEL-222 (`0420b54d`). Read-only: nothing here wrote to the live graph, the store or the ref. The two replay-checks
each ran in a scratch database the command creates and drops (`seldon/core/replay_check.py`), and `trace.py` issues
only `MATCH ... RETURN`.

## 1. Files in this directory

| file | what it is | how it was made |
|---|---|---|
| `replay_check_now_verbose.txt` | today's replay-check on the common-dir store, with every differing id | `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- seldon events replay-check --project-dir . --verbose`, 2026-12-10T09:38:38Z to 09:42:46Z, exit 2 |
| `replay_check_cut_over_store_verbose.txt` | the same check on the store as the cut-over sealed it | the same command with `--project-dir /tmp/sel222_before`, 2026-12-10T09:43:56Z to 09:47:04Z, exit 2 (section 2) |
| `trace.py`, `trace_output.txt` | the store's integrity against the seal, and each MISMATCH item traced to events and live timestamps | `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- python docs/evidence/sel103_part_c/trace.py` |

Today's verbose run gives the same five MISMATCH counts as factory's 04:59Z run (2, 2, 18, 84, and relationships live
minus replayed = 84). The relationship totals are 59 higher on both sides (7151/7067 against 7092/7008): those are
the edges written between the two runs, and replay reproduces them.

## 2. Before and after: the replay-check

**No replay-check from before the cut-over is in seldon's record.** These were searched:
- `git log -S "did not reproduce" --all -- docs/evidence cc_tasks`: three hits besides this task and its evidence.
  `e75ea707` (SEL-159) uses the phrase about a test red. `4498dfe7` and `78c3591a` are registrations and contain no
  replay-check output.
- `grep -rl "MISMATCH\|replay-check" docs/evidence cc_tasks handoffs`: no file holds a replay-check of seldon's own
  graph. SEL-103's RESULT names replay-check as a Part C reading but gives no output. SEL-091's and SEL-096's RESULTs
  hold no run. The cut-over's own `seldon verify` printed `Replay: Skipped (expensive)`
  (`docs/evidence/sel103/cut_over_output.txt`, line 328).

**So one was run, read-only, on a store copy cut at the cut-over's first sealed event.** How:
1. `git cat-file blob dcd8ec08`, the `seldon_events.jsonl` blob of seal `40d0364d`, the ref's root commit, was
   written to `/tmp/sel222_before/seldon_events.jsonl`: 18262 lines, 24273263 bytes, as `cut_over_output.txt`
   reports. The same blob is main's tracked file at the cut-over's parent: `git rev-parse
   03a66c7d:seldon_events.jsonl` = `dcd8ec08`.
2. `/tmp/sel222_before/seldon.yaml` is seldon's own `seldon.yaml` with `placement: working_tree`, so the store is
   that file. `neo4j.database` is still `seldon-seldon-self`.
3. `seldon events replay-check --project-dir /tmp/sel222_before --verbose`. It replays the cut-over's store into a
   scratch database and diffs it against today's live graph, read-only.

The live graph from before the cut-over no longer exists; only its log does. So the before run's counts also include
everything the week added: 345 live-only artifacts, 59 state differences and 1439 live-only edges. Most of those are
the week's own writes, which the cut-over store does not contain. Its 2 replay-only artifacts are the same 2 as
today's. **The test is item by item.** Each of today's 106 MISMATCH items should appear identically in the before
run, and nothing after the store's line 18262 should touch it:

| MISMATCH line (04:59Z reading) | today | identical in the cut-over-store run | touched by an event after line 18262 |
|---|---|---|---|
| relationship count live 7092, replayed 7008 | difference 84 | the 84 edges below | no |
| 2 live artifacts replay does not produce | 2 | 2 | 0 |
| 2 replayed artifacts absent live | 2 | 2 | 0 |
| 18 artifacts whose replayed state differs | 18 | 18 (same live and replayed states) | 0 |
| 84 live relationships written outside the event path | 84 | 84 | 0 |

## 3. Each AD-040 section 8 reading

| reading (AD-040 section 8) | before the cut-over | a week after | follows the cut-over? |
|---|---|---|---|
| **A merge block, stuck entry or refusal names the store** (`data.py`'s store-related rows) | 8 rows, 2026-11-24 to 12-01 (`data_before_cut_over.txt` lines 33 to 41) | 10 rows: the same 8, plus 2 new | **No.** Neither new row names the store (below). |
| **The seal's compare-and-swap refuses more than once a day** | no seal (placement `working_tree`) | `data.py`: "retries by day none; refusals by day {'2026-12-02': 2}" | **No.** The 2 "refusals" are not seal refusals, and their date is before the cut-over (below). The dispatcher's log (`logs/seldon_dispatch.log`) has 39 `seal:` lines, 0 with `(attempt `, and 0 `NOT sealed`. |
| **Retries on more than one day** | none | none | **No.** |
| **A replay-check disagreement** | the same 106 items (section 2) | 106 items | **No.** Every item is present before the cut-over and traced to the graph, not to the store (section 4). |
| **A sealed line is lost** | none | none | **No.** The ref's root is the cut-over seal `40d0364d`. Its head `35bf06ab` (704 seals) has a blob that begins with the cut-over blob. The store on disk begins with the head's blob. `refs/remotes/origin/seldon/events` = `35bf06ab`. |
| **A reader needs the store at a past commit of main** | none | none turned up in the week's record | **No.** |

**The two new store-related rows.** `data.py` counts any red in `tests/test_dispatch_parallel.py` as "the store's
race or its hooked commits under load". That is a proxy, so each row was read against its gate log in the primary
(`logs/dispatch/`, gitignored):
- **2026-12-04, task `f3515640` (SEL-136), `regate_red`, store line 19533.** The newest gate log of the task
  (`2026-12-04_SEL-136_the_network_header_holds_the_mcp_resource_tools.gate.log`, mtime 2026-12-05 23:47; `data.py`
  reads the newest log, not necessarily the one this block saw) has 155 FAILED lines. The dominant errors are
  `IndexError: list index out of range` (50) and `refused: limit_control_failed: a limit the launch line sets let its
  planted request through (network {"tool_name": "ReadMcpResourceTool" ...})` (28). That is the network limit
  control, the subject of SEL-136 itself. The 10 `E` lines that mention `refs/seldon/events` are the pass's captured
  output. In each one the seal succeeded (`seal: 1 line(s) -> refs/seldon/events 51e9e05230c9`, `push: ...`) before
  the limit refusal. SEL-136's RESULT puts its first drive's red down to a relative `PYTHONPATH` (the hooks under test
  imported main's seldon), which SEL-147 fixed. It does not name the store.
- **2026-12-09, task `9b2e3ae0` (SEL-162), `regate_red`, store line 22611.** One failure:
  `test_a_supervisor_killed_alone_has_its_orphaned_session_terminated`, `assert ('holder_gone' == 'holder_gone' and
  False is True)`. That is the orphan-termination path (`dispatch_worktree._reap_stale`). SEL-162's RESULT says the
  test passed 3 of 3 alone, also failed on SEL-136's gate, and was filed as issue `a639de6e`. It does not name the
  store.
- No `dispatch_stuck dirty_tree` on a journal and no `kept_events_unreconciled` after the cut-over: `data.py` lists
  none.

**The seal "refusals" of 2026-12-02.** `data.py`'s `seal_readings` counts every line containing `refs/seldon/events
NOT sealed` in any `logs/**/*.log`. Both hits are lines 430 and 431 of
`logs/dispatch/2026-12-02_SEL-103_seldons_event_store_cuts_over_to_the_common_directory_and_its_ref.log`, the SEL-103
session's transcript. They are the `tool_use` and `tool_result` that wrote `data.py`'s own `seal_readings` code. The
reader matched its own source. The day is 2026-12-02, before the cut-over (2026-12-03T04:53Z), so they could not be
the common store's seals even if they were real. This session's transcript now holds the same string, so a re-run of
`data.py` will count it too (section 5).

## 4. Each replay-check MISMATCH line: follows the cut-over or not

The cut-over can change a replay only by changing the store's bytes, by losing, reordering or duplicating events
(`trace_output.txt` section 1):
- **Lost:** none. The store is an append to the ref head, and the ref head is an append to the cut-over seal (section 3).
- **Duplicated:** 0 duplicate `event_id`s in the 24008 events, and 0 of the 5746 events after line 18262 reuse an id
  from before.
- **Reordered:** 0 events after line 18262 are stamped before the cut-over. Adjacent timestamp inversions after line
  18262: 47. In the same number of lines before it: 176. Appenders stamp an event before taking the store lock, so
  some inversion is normal, and there is less of it after the cut-over than before.

Each line, with the ids (full output in `replay_check_now_verbose.txt` and `trace_output.txt` section 2):

1. **`artifact relationship count: live 7092, replayed 7008`. Present before.** It is the sum of line 5. Replay
   produces no edge the live graph lacks.
2. **`2 artifact(s) in the live graph that replay does not produce`. Present before, a write outside the event
   path.** These are DesignNote `a3defc3f-aceb-4d8b-a968-f0235c169a07` (`sprint_contracts_for_cc_tasks`) and
   DesignNote `c28689c9-153f-4a0d-9f3f-25221b940d7c` (`hard_threshold_gating_for_mechanical_qc`). Both live nodes
   are `created_at` 2026-04-05T13:28Z. Their store events are `artifact_created` at lines 2842 and 2793 (2026-09-12)
   and `artifact_updated` at lines 7853 and 7809. No event after line 18262 names them.
3. **`2 artifact(s) produced by replay but absent from the live graph`. Present before.** These are ResearchTask
   `b90ebeef-f41a-4e15-a5e6-ea4739047332` and ResearchTask `c8e02c9f-8e0b-4c80-b497-1ebf92e1cd91`. Their only
   events are `artifact_created` at lines 11329 and 11330 (2026-10-15T17:20:51Z, 17:21:00Z). No later event names
   them, and the live graph has no node for either.
4. **`18 artifact(s) whose replayed state differs`. Present before.** Every one was last written live in March to
   April 2026, except `a3e3810b` (`updated_at` 2026-11-29T10:29Z, from its store line 15345). No event after line
   18262 names any of them. The states:
   - AgentRole `6813530a`, `188fc871`, `22e6e45f`, `3d5d178e`, `5d2f0178`, `5e7dec49` and Workflow `0adabae9`,
     `3cf1d01e`, `d40b94e6`: live `active`, replayed `proposed`, all created 2026-03-16T18:08:54Z. For `6813530a`,
     the store's line 1 is an `artifact_state_changed` to `active` with no timestamp, which is before its
     `artifact_created` at line 31. That is a legacy line ordering from the store's first day.
   - ResearchTask `14d2e57a`, `3754fa65`, `38b0698b`, `71bc12e4`, `de84cb6a`, `e5af26f8`: live `completed`, replayed
     `proposed`. Created 2026-04-18 with one event each (e.g. `14d2e57a`, line 635).
   - DesignNote `5d15c856`: live `proposed`, replayed `final`. DesignNote `92f7a5bc` and `a3e3810b`: live
     `proposed`, replayed `active`.
5. **`84 relationship(s) in the live graph that replay does not produce`. Present before, writes outside the event
   path.**
   - 78 are `REMEDIATED_BY` pairs the live graph holds **twice**, where replay gives one copy (live copies: 2 for all
     78). SEL-101 measured exactly 78 repeated `REMEDIATED_BY` pairs on 2026-12-02, before the cut-over
     (`docs/evidence/sel101/duplicate_edges_2026-12-02.txt`). Since SEL-101, `graph.create_link` is a `MERGE`, so a
     replay collapses them. The copies date from 2026-11-24 to 2026-12-01 (`created_at`; the latest is
     2026-12-01T08:58:24Z). Targets: `67146282`, `481d2c09`, `1b747ec7`, `5e3e07ec`, `73ad8c5b`, `32c13a97`,
     `1a74cdad`, `08adff65`, `8315cc7a`, `b0ce4240`, `bf0b7a06`.
   - 5 are `INFORMS` edges from the two live-only DesignNotes of line 2 (`a3defc3f` to `886086a5` and `8fce3818`;
     `c28689c9` to `886086a5`, `9ad12dbc` and `e0857685`), `created_at` 2026-04-05. They go with their nodes.
   - 1 is `481d2c09 -[PRECEDES]-> 3dffb4f2`, `created_at` 2026-11-28T06:02:39Z, held once live. No event after line
     18262 names both ends.

All 106 items: **0 follow the cut-over, 106 present before** (`trace_output.txt` section 3).

## 5. Findings that do not reverse the cut-over (candidate filings, not fixed here)

1. **Seldon's live graph has 106 items the log does not reproduce, all from before the cut-over.**
   - 78 doubled `REMEDIATED_BY` edges. `seldon issue dedupe-links` (SEL-085) is the existing repair, and it writes
     the events.
   - 2 live-only DesignNotes with 5 `INFORMS` edges. Their `artifact_created` events exist, but replay does not
     produce them.
   - 2 replay-only ResearchTasks with no live node.
   - 18 state differences from March and April legacy lines.
   - 1 live-only `PRECEDES` edge.

   That breaks AD-040's and the README's Recoverability claim for seldon, independent of the store's placement.
2. **`data.py`'s seal reader counts its own source text.** `seal_readings` matches `refs/seldon/events NOT sealed`
   in session transcripts under `logs/dispatch/`, not only in the pass's output. It reported 2 refusals that were
   SEL-103's transcript, and this session adds more. It should read only the pass's lines (`seldon_dispatch.log` or
   lines that begin `seal:`).
3. **`data.py`'s store-related `regate_red` rows are a proxy that over-counts.** Any `test_dispatch_parallel.py`
   red counts as the store, and it reads the task's newest gate log, not the one the block saw. Both rows after the
   cut-over were other faults: SEL-136's limit control and the orphan-termination flake `a639de6e`.
