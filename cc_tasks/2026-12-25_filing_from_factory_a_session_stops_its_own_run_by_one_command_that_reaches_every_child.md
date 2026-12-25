# Filing from factory: a session stops its own run by one command that reaches every child

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-25
**Reporter:** Desktop thread FCT-40, from factory `docs/evaluations/2026-12-25_twenty-nine-agent-team-repositories.md`.
**Exclusive:** no
**Touches:** docs/evidence/owned_stop/

## What was read

SEL-302 keeps a session from stopping what it did not start. It does not give a session a sure way to stop what it did start. Two outside accounts, read 2026-12-25, say one group kill is not enough on macOS:

- frankbria/ralph-claude-code, a comment in `ralph_loop.sh`: killing the launcher's process left the agent writing files 6, 11 and 17 seconds later. Its `list_descendants` and `kill_tree` walk the process table, never signal an ancestor, stop the deepest first, list survivors again, and report anything that outlived the last signal.
- coleam00/Archon `packages/paths/src/owned-tree.ts`: a small keeper process stays in the command's process group, so the group's id cannot be reused while it lives; a stop asks the keeper, which signals members from inside until only it is left. If the owner dies, the keeper ends the tree.
- Yeachan-Heo/oh-my-claudecode records each process's start identity and compares it before signalling, against a reused id.

## What factory asks, and when

After FAC-644 reports (it reads Archon's code in full). Then: one command a dispatched session may call to stop its own background runs, and the dispatcher's own stop of a session, both reaching every child. First, from the record: how many sessions since 2026-12-01 left a child running after they ended. If none, close this with the count.
