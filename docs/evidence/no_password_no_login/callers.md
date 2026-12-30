# Who goes on when the graph cannot be read (SEL-371, Part A step 2)

Full list, one line a call and one line a handler: `callers.txt`, printed by `callers.py`. It follows calls by function
name, so a row is a place to read, not proof.

**What an unreachable Neo4j does today.** `get_neo4j_driver` returns, because the driver connects lazily. The first read
raises `ServiceUnavailable`. A missing password now does the same, with the same class, and its message names
`NEO4J_PASSWORD or NEO4J_PASS`.

**Why not raise inside `get_neo4j_driver`.** `dispatch once` opens its driver before the `try` that handles an outage
(`seldon/commands/dispatch.py`, `_dispatch_once`). Raised there, a missing password would be a traceback every pass.
Raised at the first read, it is the handled refusal `database_unavailable`, exit 0, with one alarm.

| Caller | Goes on how | By which exception |
|---|---|---|
| Stop hook (`core/stations.py`, `answers_section_reading`) | records the section check `unrunnable`; it never holds the session | `Exception` |
| `dispatch once` | refuses the pass, exit 0, one alarm | `DATABASE_UNAVAILABLE` (`DatabaseUnavailable`, `ServiceUnavailable`) |
| a finish, and the read before the fast-forward (`dispatch_worktree.py`) | outcome `database_unavailable`, worktree kept | the same pair |
| the merge round's `foreign_spec_block` | blocks, `foreign_spec_unread` | `Neo4jError`, `DriverError` |
| `project new`, projections | step refused, nothing written | `DriverError`, `Neo4jError`, `OSError` |
| `seldon go`: project state, the moving line | say the graph is unavailable | `Exception` |
| `seldon go`: agent roles, handoff reconciliation | leave their section out, saying nothing (as today) | `Exception` |
| `paper build` units check, portfolio rows | say so in their report, go on | `Exception` |
| cross-project waits (`cross_project.py`) | the wait is not ready | `Exception`, per target |
| `desktop_commit` (delete, register) | refuses the deletion; lists the file unregistered | `Exception` |
| `completion_gate.return_owed` | refuses the completion | `Exception` |
| `gate main`, `events replay-check`, MCP `seldon_handoff`, `seldon_audit`, `seldon_audit_ingest` | their handler is around the opening only, so a first read that fails gets past it, today and now | `Exception` |
| every other command | ends with the error | none |

**What changes for them.** Before, a missing password reached these as `AuthError` (a `ClientError`). Every handler above
that caught it also catches `ServiceUnavailable`. The two that name `DATABASE_UNAVAILABLE` did not catch `AuthError`; they
now handle a missing password as an outage. No handler in `seldon/` names `AuthError` or `ClientError`.

**How it is raised.** The driver's documented `resolver` option, called before a socket is opened. An `AuthManager` was
tried first and dropped: the driver asks it for the login only after the handshake, so with Neo4j down the message did
not name the password.

**A `neo4j://` (routing) address** raises the same error unwrapped (tried once by hand against `neo4j://127.0.0.1:1`).

**Does a recorded decision want the default?** None found: `docs/`, `cc_tasks/` and `handoffs/` were searched, and commit
887dc768 (2026-03-15), which carried it forward with the fallback names, gives no reason. One test asserted it.

**The same default elsewhere, not changed (outside Touches, and neither calls `get_neo4j_driver`):**
`seldon/commands/ontology.py:117` and `seldon/commands/init.py:275`.
