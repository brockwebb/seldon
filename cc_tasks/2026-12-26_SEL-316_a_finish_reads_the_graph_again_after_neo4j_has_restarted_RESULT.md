# RESULT: SEL-316, a finish reads the graph again after Neo4j has restarted

- **What failed.** A session's supervisor keeps one connection to Neo4j from before the session starts. If Neo4j restarted meanwhile, that connection was dead, and nobody tested it. The finish's first read failed on it, and finished work was blocked `database_unavailable`, though Neo4j was up again.
- **What was changed.** Seldon's driver now tests a connection that has been unused for more than 10 seconds, and opens a new one if it is dead. The Neo4j driver has a setting for this. It is off by default, and seldon had not set it.
- **What a finish does now.** After a restart it reads the task's state over a new connection and merges the work. No second session is launched.
- **If Neo4j is really down**, nothing changes: `database_unavailable`, as fast as before.
- **Cost:** none that could be measured.
- **Not seen yet:** a real restart. Neo4j was not touched; a relay that cuts connections stood in for it.
- **Needs him:** nothing.

---

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-26_SEL-316_a_finish_reads_the_graph_again_after_neo4j_has_restarted.md`. No addendum exists. **Part:** A, done.

**Failure class:** finish:database_unavailable | seen before: first | cause: the supervisor's driver keeps a pooled connection from before the session, Neo4j restarted while the session ran, and the finish's first read is handed that dead connection untested (record: seldon event 361f45ae-a240-4f6c-b003-881ad4b42f7d; seldon logs/seldon_dispatch.log, the pass of 2026-12-25T10:01:52Z) | change: removes the cause | sfv: unclassed

Recall used: seldon:2026-12-25_DIAG-015_why_the_failure_class_kind_refused_database_unavailable_recurs_diagnosed_read_only_RESULT

- Its log of Neo4j's stops and starts is where the 10 seconds comes from.

## The hypothesis

It held. The reproduction failed on the old code, so the cause is right. The change does not make a finish wait, or pass, while the server is down.

| | before | after |
|---|---|---|
| read 11 s after a restart | `ServiceUnavailable` | reads, 0.007 s |
| read 11 s after the server went down | `ServiceUnavailable`, 0.001 s | `ServiceUnavailable`, 0.002 s |
| a whole pass, Neo4j restarted before the finish's read | `database_unavailable` | `merged` |
| 200 reads through one driver, median | 0.453 s | 0.452 s |

## The change

- `seldon/config.py`: `get_neo4j_driver` sets `liveness_check_timeout` to `NEO4J_LIVENESS_CHECK_IDLE_S`, 10 seconds.
- **Why 10:** the fastest Neo4j start in its log took 10.8 s, so a connection used more recently than 10 s ago is not from before a restart.
- **Why not a retried read in `_state_of`:** it covers one read, and by default it keeps retrying for up to 30 s when the server is down. The full comparison is in `choice.md`.
- An older driver that does not know the setting still gets a driver. I tested that with a stand-in, not with an old driver installed.
- Every command that uses `get_neo4j_driver` gets the test, and so does the MCP server. `seldon init` and the ontology commands make their own driver, which I left alone: each lives for one command.

## What it does not cover

- A connection cut less than 10 s after its last use still fails. No restart on record is that fast.
- A read already under way when Neo4j stops still fails, as it should.

## What the next real restart during a session should show

If Neo4j is back before the session ends, the finish line reads `graph=in_progress` and the task goes on to its merge. There is no `dispatch_finished` with outcome `database_unavailable` and no redrive.

**The number to watch** is `database_unavailable` finishes at a time when Neo4j's own log shows it up. Seldon's store holds one, from 2026-12-25. I expect no more. If one comes, this fix missed something.

The change reaches a dispatcher only once its pinned seldon release holds this commit. A supervisor started before that still has the old behaviour.

## Tests

- New file, before the change: 3 failed, 4 passed (`red.txt`). Two failures are the fault. The third says only that the setting did not exist yet.
- After it: 7 passed.
- The 22 files that name `get_neo4j_driver` or the dispatcher's `_state_of`, the new one included: 425 passed. The whole suite was not run; the merge gate selects the rest.
- The simulated failure was a failed read, `No data`. The real one was a failed write, `BrokenPipeError`. In the driver both end as `ServiceUnavailable`, and the new test of the connection catches both.

**Evidence:** `docs/evidence/finish_after_neo4j_restart/`, `choice.md` first. **Files outside Touches:** none. `seldon/commands/dispatch.py` was in Touches and did not need a change.
