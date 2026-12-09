# SEL-198: who prints a false consequence for `store_not_in_tree`

Read on main at `3fcf1b2f` (2026-12-09), for SEL-152's ruling "Filing 5" (filing `6414b62a`). `store_not_in_tree` is
the designed reason under `event_store.placement: common_dir` (SEL-096, AD-040-R1): the store is in git's common
directory, no line of it is in the tree, so it can never dirty the tree and c7 has nothing to refuse.

## Every producer of the reason

| Producer | Line |
|---|---|
| `cc._commit_registration_lines` | `seldon/commands/cc.py` ~787 (was 780) |
| `dispatch.commit_journal_append` | `seldon/core/dispatch.py` 2325 |
| `returns._complete_at_filing` | `seldon/core/returns.py` 728 |
| `cc.py` 1501 (`{"ok": False, "reason": "store_not_in_tree"}`) | an internal result, not printed as a warning |

## Every consumer, and what it said

| Consumer | Said before SEL-198 | False? | Done here |
|---|---|---|---|
| `cc.py` registration reply (~1882) | "Warning: ... NOT committed (store_not_in_tree); the dispatcher refuses every task on c7 until they are" | yes | fixed: prints `event lines: in the sealed store (AD-040-R1), nothing to commit` |
| `mcp_server.seldon_cc_register` (~1735) | "event lines NOT committed (store_not_in_tree); the dispatcher refuses every task on c7 until they are" | yes | fixed: the same line (`cc.SEALED_STORE_LINE`) |
| `mcp_server._commit_append` (~227), every `@_commits_its_append` write tool | "event store NOT committed (store_not_in_tree); the standing dispatcher's next pass commits it" | yes: no pass ever commits a sealed line | fixed: silent, as for `clean` and `nothing_to_commit` (same file, same cause; found while reading) |
| `mcp_server.seldon_ooda_record` (~873), `seldon_dispatch_redrive` (~909) | "(event store not committed: store_not_in_tree)" | no consequence claimed; true as stated | unchanged |
| `cc._retry_record` via `commit_journal_append` (~1366) | result not printed | n/a | unchanged |
| `commands/dispatch.py` redrive (~1368) | reads `committed` only | n/a | unchanged |
| `handoff.commit_session_files` (~1216) | "NOT COMMITTED ...: The dispatcher refuses every task on c7 until these are committed or removed." | **no**: it commits handoff and design markdown through `desktop_commit.commit_governed`, which never reads or commits the store (no `store` reference in `seldon/core/desktop_commit.py`). A refusal there leaves tracked-tree files uncommitted, so c7 is true. | unchanged |
| `returns._complete_at_filing` (~737), echoed by `seldon cc return` (`cc.py` ~2175, `emit` = `click.echo`) and by the dispatcher's merged-return step (`dispatch_worktree.py` ~2953, `emit=click.echo`) | "return <id8> completed at filing: nothing to build (...); its lines left for the next pass (store_not_in_tree)" | **yes, but not a c7 warning**: no next pass touches a sealed line. Its return value `committed: False` is stored in `write_return`'s `completed_at_filing` and read by no caller. | **not changed here** (the task assigns `returns.py` to SEL-197, whose Touches name it; SEL-197's design does not cover this line) |

## The fix named for `returns.py`

In `_complete_at_filing`, when `appended is None` (the store is not in the tree), say the lines are recorded in the
sealed store, not left for a pass: e.g. `"its lines " + ("recorded" if done.get("committed") or
done.get("reason") == "store_not_in_tree" else f"left for the next pass ({done.get('reason')})")`, or reuse
`cc.SEALED_STORE_LINE`. One line, with a test like `tests/test_registration_no_c7_warning_for_sealed_store.py` on a
`common_dir` consumer. It is cosmetic (no refusal or lost work follows from it), so it waits for whichever task next
touches `returns.py` after SEL-197.
