# RESULT: SEL-357, a governed document whose file is gone is retired by the sync

- **Done: Part A.** When the governed ledger has dropped a document and its file is gone, a full `seldon governed sync` marks the document `retired`, keeps its node and edges, and `seldon verify` stops naming it.
- **What clears arnold's 20:** its own nightly `seldon governed sync`, the first time it runs on a release with this change. A read-only reading of its real graph shows exactly those 20 would be retired and no other document.
- **If the document comes back** (item 5): the same node is restored to the state the ledger gives it, and the sync says so. A restored file, or a sync run from a branch without it, is an ordinary event.
- **If the ledger dropped it and the file is still there** (item 6): it is not retired. Every full sync names it and says how to govern it again or let it go.
- **Needs him:** nothing.

---

**Date:** 2026-12-28. **Task:** `cc_tasks/2026-12-27_SEL-357_a_governed_document_whose_file_is_gone_is_retired_by_the_sync_and_verify_stops_reporting_it.md`. No addendum exists.
**Failure class:** none (no class holds seldon/core/governed.py) | seen before: first | cause: `retire_absent_children` leaves `Document` out, and the `Document` state machine had no `retired` state (record: seldon/core/governed.py `retire_absent_children`; seldon/domain/research.yaml, state machine `Document`) | change: removes the cause | sfv: unclassed

Recall used: seldon:AD-030-R24, SEL-338, SEL-299

## How each point came out

- **The state (item 2):** `retired` is reachable from all five other states, and leads back to the four a ledger can give. No state of a `Document` is terminal now.
- **When it retires (item 3):** only in a full sync. A `--only` run retires nothing. A dry run retires nothing and lists what a real one would.
- **A bad ledger (item 4):** if the ledger is missing or has no lines while the graph holds live governed documents, the sync stops before writing anything. A ledger that withdrew its last document still has lines, so it is accepted.
- **Readers (item 7):** `docs/evidence/document_retired/readers.md`. One needed more than the task named: a document that moves leaves a retired node with the same name, so a lookup by name would have been ambiguous. Name lookups now skip `retired`, as they already skip `superseded` and `withdrawn`.
- **The advice (item 8):** a missing document the ledger has dropped now reads ``run `seldon governed sync` ``. Every other missing file keeps the old words, including a document the ledger still holds.
- **arnold (item 9):** `docs/evidence/document_retired/arnold.md`. seldon and squiddy would retire none. The 82 documents made by hand in squiddy's graph are never considered.
- **The Issue (item 10):** `12fba09a` is resolved, with this task as its fix and the first new test as its proof.

## Tests

- New: `tests/test_a_document_whose_file_is_gone_is_retired.py`, 23 tests through the real command. 20 failed before the change (`docs/evidence/document_retired/red.txt`).
- The three files the task names: 232 pass.
- The other test files that reach the changed code (name lookups, Issues, papers, verify, the state machines): all pass.
- Not run: `tests/test_dispatch.py`, `tests/test_finish_rule.py` and three other dispatcher files that matched the search only on state names. The merge gate selects for them.
- One of my commands started the whole suite by mistake, through a file pattern that matched nothing. It was cut off at five minutes and nothing from it is used here.

## Found on the way

1. **A restored document's sections and rulings stay retired.** `retired` is final for them, so a restored document's rulings bind no task. This was so before, and the sync prints how many. Filed as Issue `6b0b60c8`, low.

**The number to watch:** documents retired in arnold's first full sync on this release. Expected 20.

**Files outside Touches:** `seldon/core/graph.py`, one word added to `RETIRED_STATES`, for the name lookup above.
