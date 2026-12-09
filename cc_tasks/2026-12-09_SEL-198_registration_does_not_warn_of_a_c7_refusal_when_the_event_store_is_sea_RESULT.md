# RESULT: SEL-198, registration no longer warns of a c7 refusal when the event store is sealed outside the tree

Answers filing `6414b62a` (`2026-12-03_filing_from_factory_registration_warns_of_a_c7_refusal_when_the_event_store_is_outside_the_tree_which_is_the_designed_state_since_sel096`).
Built to SEL-152's ruling "Filing 5" (`docs/evidence/filing_rulings_2026_12_05/rulings.md`).

Recall used: none

## What changed

- **`seldon/commands/cc.py`.**
  - A new constant, `SEALED_STORE_LINE = "event lines: in the sealed store (AD-040-R1), nothing to commit"`, sits
    above `_commit_registration_lines` (line 755).
  - The registration reply prints that line when the reason is `store_not_in_tree` (lines 1889 to 1890). It used to
    print "Warning: ... NOT committed (store_not_in_tree); the dispatcher refuses every task on c7 until they are".
- **`seldon/mcp_server.py`.**
  - `seldon_cc_register` prints the same line for the same reason (lines 1736 to 1738), and no longer prints its own
    copy of the c7 warning.
  - `_commit_append`, which every `@_commits_its_append` MCP write tool uses, is now silent on `store_not_in_tree`,
    as it already was on `clean` and `nothing_to_commit` (line 229). Before, it said "the standing dispatcher's next
    pass commits it", which is false because no pass ever commits a sealed line. The ruling did not name this site.
    I fixed it because it is in the same file, has the same cause and gives the same false consequence (Touches
    covers the file).
- **`seldon/core/handoff.py`: unchanged.** Its "NOT COMMITTED ... refuses every task on c7" line is true.
  - `commit_session_files` commits handoff and design markdown through `desktop_commit.commit_governed`, which never
    reads or commits the store.
  - When that commit is refused, tracked-tree files stay dirty, so c7 does refuse.
- **`seldon/core/returns.py`: unchanged**, as the task directs. Its callers are covered in the next section.

## What `returns.py`'s callers do (`docs/evidence/c7_warning_sealed_store/callers.md`)

- `_complete_at_filing` (line 728) prints "its lines left for the next pass (store_not_in_tree)". Two callers echo it:
  - `seldon cc return` (`cc.py` about line 2175);
  - the dispatcher's merged-return step (`dispatch_worktree.py` about line 2953).
- **It is not a c7 warning, but its consequence is false:** no pass will ever commit a sealed line.
- No caller reads the `committed: False` that it returns.
- **The fix, which this task does not make:** treat `store_not_in_tree` as recorded and say so with
  `cc.SEALED_STORE_LINE`. Add a `common_dir`-consumer test like this task's.
  - SEL-197 also touches `returns.py`, but its design does not cover this line.
  - The fix is cosmetic: it prevents no refusal and no lost work. It goes to the next task that touches `returns.py`.
  - It is recorded here and in `callers.md`, not filed as its own task.

## Tests

- **New file:** `tests/test_registration_no_c7_warning_for_sealed_store.py`.
  - It uses DESK-002's real-git and real-Neo4j fixture, switched to `event_store.placement: common_dir`.
  - It checks three things: CLI registration, MCP registration, and `_commit_append`.
  - The registration tests assert three things: no "refuses every task on c7", no "NOT committed", and the sealed line
    is present.
- **Red on the base (before the fix):** 3 failed (`docs/evidence/c7_warning_sealed_store/red_on_base.txt`). Each
  failure is the false line itself.
- **Green on the branch:** `python -m pytest tests/test_registration_no_c7_warning_for_sealed_store.py
  tests/test_desk002_registration_event_lines.py -q -p no:cacheprovider` gave **5 passed in 35.10 s**
  (`green_on_branch.txt`). DESK-002's tests cover the working-tree placement, and they still pass.
- **Not run:** the whole suite, as the task directs. No existing test pins the old wording. A grep of `tests/` for
  `store_not_in_tree` and "next pass commits it" finds only docstrings.
- **Two fixture traps:**
  - A `common_dir` store's first append runs `git log HEAD`, so the fixture makes an empty commit first.
  - The CLI writes `.seldon/current_session.json`, so the fixture gitignores `.seldon/`, as seldon's own repository
    does.

## For factory

Filing `6414b62a` is fixed once the dispatcher merges this branch. In a sealed-store project, `seldon cc register`
(CLI and MCP) now prints `event lines: in the sealed store (AD-040-R1), nothing to commit` and not the c7 warning. MCP
write tools no longer claim that a pass will commit their line. A c7 warning still printed after this merge is a real
one. One cosmetic false line remains: `seldon cc return`'s "left for the next pass (store_not_in_tree)". Its fix is
named above and is not filed.
