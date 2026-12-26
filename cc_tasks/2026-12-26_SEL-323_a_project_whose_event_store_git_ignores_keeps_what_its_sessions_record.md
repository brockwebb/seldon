# SEL-323: a project whose event store git ignores keeps what its dispatched sessions record

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-26. **Authored by:** factory OODA-608 (the coordinator's check-in), from factory FAC-668's RESULT, "Found, not fixed here".
**Governing:** AD-040-R1, R4 and R5 (the store in git's common directory; no line is dropped; the cut-over); AD-038-R25 (a kept session's lines reach main's store).
**Prior art:** AD-040 already answers where the store should be, and its cut-over is the route. Internal: squiddy's filing of 2026-11-04 (a merged worktree's removal discards gitignored outputs the primary does not hold); SEL-307 (a kept session's registered task). No new mechanism is proposed.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.4M tokens. A reading, not a stop. Basis: judgment: one path of the cut-over, one step of a merged finish and one repair, in code that has tests already.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/event_ref.py, seldon/core/kept_events.py, seldon/commands/events.py, seldon/commands/dispatch_worktree.py, tests/test_an_ignored_event_store_keeps_its_sessions_lines.py, docs/evidence/ignored_event_store/
**Failure class:** none (no class holds .gitignore or seldon/core/event_ref.py) | seen before: first | cause: arnold's `.gitignore` line `*.jsonl` ignores `seldon_events.jsonl`, so a session in a worktree writes to a store of its own that no merge carries and the worktree's removal deletes (record: arnold seldon_events.jsonl event 1d2db271-caf3-4863-8e5b-6194c480164b, `merge.discarded_ignored`) | change: removes the cause | sfv: unclassed
**Parts:** A 1.0
**Premises:**
- premise: the cut-over still refuses a store git does not track | check: grep -q "there is no tracked store to cut over" seldon/core/event_ref.py | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. A file outside Touches that the work needs is named in the RESULT.

## What was read on 2026-12-26, about 13:40 UTC

- arnold launched 65 tasks. 29 have no `artifact_created` event in its store. The same count over slosh-pipe, seldon, icsp_notebook, squiddy, critical-thinking-ai, factory and hazbrief-mcp found none missing.
- arnold is the only one of the nine repositories with a working-tree store where git ignores the store. The other eight track it.
- 27 of the 29 task files say another piece of arnold's work filed them, and their `register:` commits are on main without their event lines. Tasks a desktop thread or a check-in registered in the primary have their events.
- 62 of arnold's `dispatch_finished` records list discarded ignored files, and 24 of those lists name `seldon_events.jsonl`, the first at 2026-12-25T03:22:04Z.
- The graph still holds the one such task that was looked up (`594489bc`). A graph rebuilt from the log would lose them.
- `seldon events cut-over` refuses arnold: "is not a tracked file at HEAD".

That the lines were in the deleted stores is inferred from these. No deleted store was read. Step 1 tests it.

## Part A: the lines are kept, and the project has a way to the common store

1. Reproduce it in a temporary repository whose `.gitignore` holds `*.jsonl`: a session in a worktree registers a task, its branch merges, the worktree is removed. Show whether the creation event reaches main's store. If it does, the cause above is wrong: say so, find the real one, and fix that.
2. Red tests first, in `tests/test_an_ignored_event_store_keeps_its_sessions_lines.py`.
3. Before a merged worktree is removed, the lines its ignored store holds and main's store lacks reach main's store, by the reading `kept_events` already makes for a kept branch (`worktree_lines`, `missing_from_main`). A tracked store behaves as it does now. If the lines cannot be carried, the worktree is kept and the finish says why.
4. `seldon events cut-over` accepts a store that exists and that git ignores: the same seal, copy, placement and push, with nothing to remove from the index. Every other refusal stays. `--dry-run` says which case it is.
5. A repair for lines already lost: a command that lists, for a project, the launched tasks with no creation event, and with an explicit flag appends one for each, built from the graph and the `register:` commit and marked as reconstructed. Nothing is invented: a field neither source holds is left out and named. Dry-run is the default. Run it as a dry run on arnold and put the output in `docs/evidence/ignored_event_store/`.
6. The RESULT gives the exact commands arnold needs, in order, once its release holds this change: the repair, then the cut-over, which needs a time with no session in flight. It also says what the cut-over would push to arnold's remote that is not there today.
7. Run the test files for the cut-over, the store placement and the kept events, and those of any other code you change. Not the whole suite.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_an_ignored_event_store_keeps_its_sessions_lines.py tests/test_sel103_cut_over.py tests/test_cut_over_accepts_its_own_dirty_store.py -q -p no:cacheprovider` passes.
- `check: test -d docs/evidence/ignored_event_store` passes.

**This task may not:** write to arnold's store, graph, `.gitignore` or `seldon.yaml`, or cut any repository over.
