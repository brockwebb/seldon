# RESULT: SEL-338, `seldon verify` names the command that works for each kind of file that changed

- **Done: Part A.** The "File hashes" line lists changed files in groups, each beside the command that updates that kind of file, or says that no command does.
- **`--fix` takes only what it can fix.** It is offered for a paper section that `seldon paper sync` would write, and it prints that file's name. In the four graphs read, no file is one.
- **arnold's two files are already up to date.** Its nightly job read them again on 2026-12-25 and 2026-12-26.
- **arnold is still red, for another reason.** 20 governed documents were moved out of its design folder on 2026-12-25, and no command clears a missing file. The advice no longer claims one does. The gap is seldon's, and is filed as an Issue.
- **Needs him:** nothing.

---

**Date:** 2026-12-27. **Task:** `cc_tasks/2026-12-27_SEL-338_filing_eeccf165_is_answered_seldon_verify_names_the_command_that_works.md`. No addendum exists.
**Failure class:** none (no class holds seldon/commands/verify.py) | seen before: first | cause: `check_file_hashes` gave the `seldon paper sync` advice for every file (record: seldon/commands/verify.py:923 before this change) | change: removes the cause | sfv: none

Recall used: seldon:AD-030-R3, seldon:AD-027, seldon:LESSON-004

## What verify prints for arnold

**Its two files, as they stood when the filing was written.** Replayed from arnold's commit `b4b50969a0` (2026-12-24) with `docs/evidence/verify_advice_by_kind/replay_arnold.py 2026-12-24T12:00:00`. The files and the ledger are arnold's own from git; the graph's hashes are taken from that ledger.

    ✗ File hashes  2 modified: 2026-09-23_amend-workout-block-insertion.md (ID=cc_tasks_2026_09_23_amend_workout_block_insertion),
      intensity-constructs.md (ID=docs_ontology_intensity_constructs) — run `make -C governed admit ID=<the id shown>` for each,
      then `seldon governed sync`

It is not offered to `--fix`.

**Today, read-only on arnold's real graph.** Neither file is named. The line reads `20 missing: digital_twin.md, inventory.md, ... — no command clears a missing file`.

**seldon's own graph** shows three changed governed documents with the `admit` advice. Before, they were told to run `seldon paper sync`.

## How each point of the task came out

- **Kinds (item 1):** `docs/evidence/verify_advice_by_kind/kinds.md`. All 759 files the check compares in the four graphs are governed documents.
- **`--fix` (item 3):** a paper section is offered only when `seldon paper sync` would pair it with that same file. The test runs the real command and reads the graph afterwards.
- **Missing files (item 4):** `paper sync` lists the files that are in the folder, so it does nothing for one that is gone. The advice is removed.
- **Two checks, one document (item 5):** each drift is reported once.
  - "Governed docs" speaks when the ledger has read the new text and the graph has not. It compares those two, and `seldon governed sync` fixes it.
  - "File hashes" speaks when the document was edited and the ledger has not read it. Only this check sees that.
  - In the first case "File hashes" still compares the file and says `1 changed governed document reported by Governed docs`. Its own line passes, while verify as a whole stays red, also under `--strict`.

## Tests

- New: `tests/test_verify_names_the_command_for_each_kind_of_file.py`, 12 tests. 11 failed before the change (`red.txt` in the evidence folder). The twelfth, on the configured sections folder, holds what already worked.
- Three older tests expected the wrong behaviour and were corrected. Two in `tests/test_verify_snapshot.py` wanted `paper sync` offered for a `DataFile`. One in `tests/test_verify.py` used a section name `paper sync` would not find.
- 983 tests pass: the 33 test files that import `seldon.commands.verify`, which include the three the task names.
- The whole suite was not run; the merge gate selects for this change.

## Found on the way

1. **`seldon governed sync` never retires a `Document` whose file is gone.** `retire_absent_children` in `seldon/core/governed.py` leaves `Document` out, so arnold's 20 stay red until that changes. Filed as Issue `12fba09a`.
2. **`seldon paper sync` misses a section whose name is not its file's stem when its path is relative.** verify now says so instead of offering the fix. No such section exists in the four graphs, so nothing was filed.

**The number to watch:** changed files offered to `--fix` that are still reported after it runs. Expected zero.

**Files outside Touches:** none changed.

## For factory

**Nothing to build:** the advice factory asked for is in seldon, and factory's own graph holds no file this check compares.

- verify now names the command for each kind of changed file. arnold gets it with its next seldon release.
- arnold's `seldon_verify` stays red for the 20 missing documents. That is seldon's defect and is on seldon's list, not arnold's work.
