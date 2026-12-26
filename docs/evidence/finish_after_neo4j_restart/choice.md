# SEL-316: which change, and why

**Chosen:** `liveness_check_timeout` on the one driver `get_neo4j_driver` makes, at 10 seconds. No managed read in `_state_of`.

## The cause, reproduced

`red.txt`, on the code before the change: a relay cuts the driver's connection and accepts new ones. The next `_state_of` raises `ServiceUnavailable`, and a whole pass (a stub session that ends green) records
`database_unavailable` instead of `merged`. That run has a third failure, the older-driver test, which only says that the setting did not exist yet.

The installed driver (6.0.3) agrees. `_sync/io/_pool.py`, `_acquire`: a pooled connection is refused if it is known to be closed, defunct or stale, and is tested only when `liveness_check_timeout` is set. The default is
`None` (`_sync/config.py`). "Stale" means older than `max_connection_lifetime`, 3,600 s. So a finish more than an hour after its
connection was made already got a new one. The connection that failed was 51 minutes old.

## The two published ways

| | `liveness_check_timeout` on the driver | managed read in `_state_of` |
|---|---|---|
| What it covers | every use of every driver `get_neo4j_driver` makes: the finish's reads and writes, the MCP server | that one read |
| Writes | safe: the test comes before the query is sent, so nothing is sent twice | a retried write must be safe to repeat, and each would need checking |
| Server down | one refused connection, then the error, as before | the driver retries for up to 30 s by default (`max_transaction_retry_time`), the wait the task rules out |

Both together would add the second one's wait and cover nothing more.

## The value: 10 seconds

- A connection needs the test only if Neo4j restarted since its last use. In `docs/evidence/diag015/neo4j_lifecycle.txt` the shortest of four starts took 10.8 s ("Starting..." to "Started.", 2026-12-11), and the stop before
  it took longer. So a connection used within the last 10 s is not from before a restart.
- Reads that follow one another are not tested.
- It is a named constant, `NEO4J_LIVENESS_CHECK_IDLE_S` in `seldon/config.py`, not a config key: it follows from how long Neo4j takes to start, and no project has a reason to differ. A Neo4j that starts faster than this would be the reason to lower it.

## What it costs (`measure.py`, `measure.txt`)

200 `_state_of` reads through one driver, 10 interleaved rounds, on a loaded machine (load average 30):

| | median | min to max |
|---|---|---|
| before (`None`) | 0.453 s | 0.418 to 0.547 |
| after (10 s) | 0.452 s | 0.416 to 0.538 |
| every read tested (0), for comparison | 0.511 s | 0.372 to 0.556 |

No measurable cost. A test on every read would add about 0.3 ms to each by the medians, which is inside the spread.

## With the shipped value, waited out (`real_limit.py`, `real_limit.txt`)

| | before | after |
|---|---|---|
| read 11 s after a restart | `ServiceUnavailable` | reads, 0.007 s |
| read 11 s after the server went down | `ServiceUnavailable`, 0.001 s | `ServiceUnavailable`, 0.002 s |
| read at once after the connection is cut | `ServiceUnavailable` | `ServiceUnavailable` |

The last row is the limit of the change: a connection cut within 10 s of its last use still fails. No restart on record is that fast. A read already under way when Neo4j stops also fails, as it should.

## Older drivers

`pyproject.toml` allows `neo4j>=5.7`. A driver that does not know the setting raises `ConfigurationError` naming the key; `get_neo4j_driver` then makes the driver without it. This was tested with a stand-in that raises that
error, not with an old driver installed. Any other `ConfigurationError` is raised.

## What would show it

The number to watch: `dispatch_finished` events with outcome `database_unavailable` at a time when Neo4j's own log shows it up. One in seldon's event store, of any cause (2026-12-25, event `361f45ae`). Predicted from here: none.
