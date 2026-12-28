# SEL-357: a governed document whose file is gone is retired by the sync, and verify stops reporting it

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-27. **Authored by:** factory OODA-635 (the coordinator's check-in; F-044), read in seldon's code on main.
**Governing:** AD-030-R1 and AD-030-R24 (retired nodes keep their nodes and edges and bind nothing; retire, never delete); the tdd and fixing-a-fault skills.
**Prior art:** internal: `retire_absent_children` already does this for a governed document's sections, rulings and passages. This gives the document itself the same treatment, so no outside search was made.
**Failure class:** none (no class holds seldon/core/governed.py) | seen before: first | cause: `retire_absent_children` leaves `Document` out, and the `Document` state machine has no `retired` state (record: seldon/core/governed.py `retire_absent_children`; seldon/domain/research.yaml, state machine `Document`) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the governed graph).
**Model:** primary
**Spend:** est. 0.35M tokens. A reading, not a stop. Basis: judgment: one state added, one function extended, and the readers of `Document` checked, with tests.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/governed.py, seldon/commands/governed.py, seldon/commands/verify.py, seldon/domain/research.yaml, tests/test_a_document_whose_file_is_gone_is_retired.py, tests/test_governed.py, tests/test_verify_names_the_command_for_each_kind_of_file.py, docs/evidence/document_retired/
**Premises:**
- premise: the sync still leaves the document out | check: grep -qF 'if cls != "Document"' seldon/core/governed.py

Glob and read every sibling ADDENDUM of this file's own stem first. A file outside Touches that the work needs is named in the RESULT.

## Why, in plain words

When a governed document is deleted or moved, the governed ledger drops it, and `seldon governed sync` retires its sections and rulings. The document itself stays `admitted` in the graph, so `seldon verify` reports its file as missing for good. No command clears it.

arnold moved 20 files out of `docs/design/DN-004/` on 2026-12-25 (its commit `83ca5a4`), and its `seldon verify` still fails on them. SEL-338 found the cause and filed it as Issue `12fba09a`. No task held that Issue until this one. The counts by graph are in `docs/evidence/verify_advice_by_kind/kinds.md`.

## Part A: the document is retired with its children

1. **Red first,** in `tests/test_a_document_whose_file_is_gone_is_retired.py`, with the real command: sync a document, remove its file and drop it from the ledger, then sync again. The document should be `retired`, its node and edges should still be there, and "File hashes" should not name it. Today it stays `admitted` and is named.
2. **Add the state.** `Document` gets `retired` in `seldon/domain/research.yaml`, reachable from every state a document in the graph can be in. Find what else reads that state machine before changing it.
3. **Retire it** in a full sync only, as the children are. A `--only` run and a dry run retire nothing.
4. **Guard against a bad ledger.** `read_ledger` returns an empty view when the ledger file is absent, and an empty view would now retire every document. Refuse that case with a clear message, and test it.
5. **Decide what happens when the document comes back** (a file restored under the same governed id). A retired child is reported and not revived. A restored document is an ordinary event, so say which way you chose, why, and test it. It must not be left silently out of the graph.
6. **Decide what happens when the ledger dropped the id and the file is still there.** Retiring it would hide a file that is no longer governed. Say what the sync prints for it, and test it.
7. **Check every reader of `Document` nodes** (search, `seldon go`, verify, the link and constraint code) and say for each whether a retired document should appear. Write the list to `docs/evidence/document_retired/readers.md`.
8. **Correct the advice.** "File hashes" says that no command clears a missing file. For a governed document the ledger has dropped, name `seldon governed sync`. Keep the present words for the kinds that still have none.
9. **Replay it on arnold's case, read-only on its real graph.** Use a test database or a dry reading to show that all 20 would be retired and no other document would. Write what you saw to `docs/evidence/document_retired/arnold.md`.
10. **Close Issue `12fba09a`** with this task as its fix, by seldon's usual command for an Issue.

Acceptance:
- `check: python -m pytest tests/test_a_document_whose_file_is_gone_is_retired.py tests/test_governed.py tests/test_verify_names_the_command_for_each_kind_of_file.py -q -p no:cacheprovider` passes.
- `check: test -s docs/evidence/document_retired/readers.md` passes.
- `check: test -s docs/evidence/document_retired/arnold.md` passes.

## What not to do

- Do not delete a node or an edge.
- Do not write to arnold's graph, ledger or files. arnold's own nightly sync clears its 20 once it runs a release that has this.
- Edit no other repository and do not run the whole suite.

## The RESULT

- First lines: what now happens to a governed document whose file is gone, in one sentence, and what clears arnold's 20.
- State the choices of items 5 and 6 in one line each.
- `Recall used:` as the dispatcher requires.
