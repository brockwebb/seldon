# RESULT: SEL-299, a governed sync counts a citation it cannot retire and goes on

- **Done: Part A.** A citation that left its document no longer stops `seldon governed sync`. It is left as it is and counted, and everything sorted after it is still retired.
- **Seldon already knew.** Open Issue `9b5aed05` has described this defect since 2026-10-22, with this cause. It waited until arnold's job failed on it. Its other half, (a), is not fixed here, so it stays open.
- **Other callers:** none catches only `ValueError`. One does fail on a refused move, `seldon paper sync --auto-stale` on a section in `review`. It is already Issue `87fb68d2`, so nothing new was filed.
- **For arnold, exit 0 alone does not prove it.** Its job also exits 0 on a night with nothing new, without running the sync. The line to look for is below.
- **Not seen yet:** a sync on arnold's own graph. The task leaves that to arnold's job.
- **Needs him:** nothing.

---

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-299_filing_8a235ae6_is_answered_a_governed_sync_passes_a_citation_it_canno.md`. No addendum exists.
**Failure class:** none (no class holds seldon/core/governed.py) | seen before: 1 (Issue seldon:9b5aed05, 2026-10-22, from SEL-007; the task says first) | cause: `retire_absent_children` caught `ValueError`, and `InvalidStateTransition` is a plain `Exception` (record: seldon/core/state.py:8) | change: removes the cause | sfv: unclassed

Recall used: seldon:issue-9b5aed05

## What changed

- `seldon/core/governed.py`, `retire_absent_children`: it catches `InvalidStateTransition` as well as `ValueError`. Commit `9f453c27` on this branch; the merge may give it another hash.
- `ValueError` stays because `validate_transition` raises it for a type with no state machine, or a state the machine does not know.
- **One case the filing did not name** (`9b5aed05` does). A `Ruling` in state `superseded` stopped the sync the same way: `Ruling` has a `retired` state, but `superseded` allows no move. Counting it as "no retired state" would be false, so it reads `Ruling (superseded, cannot be retired)`.
- `Citation` was given no `retired` state.

## The other callers of `transition_state`

| Where | Reading |
|---|---|
| `seldon/core/governed.py`, `write_node` | No catch. If a new document's ledger state cannot be reached, the sync stops after the document is written, and the next run takes it as unchanged. This is part (a) of `9b5aed05`, open. |
| `seldon/core/staleness.py` | Catches both. |
| `seldon/paper/sync.py` | **Fails on a refused move.** `--auto-stale` moves a `review` section to `stale`, which the state machine does not allow. The new hash is already written, so a re-run sees no change. I reproduced the refusal with a throwaway test. Open Issue `87fb68d2`. |
| `seldon/paper/audit_ingest.py` (three) | Two make fixed moves on new artifacts. The third catches `Exception` and records the failure. Its open Issue, `5fc33ac7`, is about something else: a half-written run. |
| `seldon/commands/ontology.py` | No catch; its docstring says it raises. |
| `seldon/commands/dispatch_worktree.py` (two) | Both run inside a step that catches `Exception` and records it as unreconciled. |
| `seldon/core/decisions.py` (not in the task's list) | No catch. The merge round, which calls it, catches `Exception` and reports it. `seldon decision project` catches only `RegisterError`: open Issue `5e599e25`. |

These four Issues came from SEL-007 and share one remedy it names: plan a unit's writes, then commit them together. That is a larger change than this task's. `9b5aed05` now carries a note that (b) is fixed on this branch and (a) stands.

## Tests

- `docs/evidence/governed_sync_citation/red.txt`: the two new tests, both failing on `InvalidStateTransition` before the change.
- `docs/evidence/governed_sync_citation/green.txt`: `tests/test_governed.py` after it, 197 passed. This is the acceptance check.
- The two other test files that name the governed sync: 5 passed. The whole suite was not run.

**Files outside Touches:** none.

## For arnold

**Nothing to build:** the change is in seldon, and arnold's nightly job runs seldon's main checkout, so it has the change once this task is merged.

**What changed.** `seldon governed sync` used to stop at a citation that had left its document. Now it leaves the citation in place, counts it, and retires everything else that left. The seldon commit is titled `fix(SEL-299): governed sync counts a citation it cannot retire and goes on`; it was `9f453c27` before the merge.

**How arnold sees that it worked.** On the next night with new, edited or removed documents, `com.arnold.governed-catalog` ends with exit 0, and its log has a line beginning `Nodes retired (no longer in the ledger):` that includes `Citation (no retired state)` and a count. `make check` then no longer shows its FAILED line.

**Two things to know.**
- On a night with nothing new the job exits 0 without running the sync, so exit 0 alone does not show it.
- The children left over from 2026-12-25 are retired by the next full sync. Until then they still stand in arnold's graph. To clear them sooner, run `seldon governed sync` in arnold's main checkout.

The same citation is counted again at every full sync. That is expected and is not a failure.
