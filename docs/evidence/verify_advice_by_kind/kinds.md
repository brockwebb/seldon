# Which command updates the recorded hash of each kind of file

**Task:** SEL-338. **Read:** 2026-12-27, read-only, with `kinds.py` in this folder. The check is `check_file_hashes` in `seldon/commands/verify.py`.

The check compares every artifact that has a `content_hash` and a `path` or `file_path`.

## By kind, from seldon's code

| Kind | What writes its hash again | When it changed, verify says |
|---|---|---|
| `PaperSection` that `seldon paper sync` pairs with a file | `seldon paper sync` (`seldon/paper/sync.py`, `sync_section`) | run it; offered to `--fix` |
| `PaperSection` it does not pair: outside the sections folder, or its name is not the file's stem and its `file_path` is relative | **nothing** | no command |
| `Document` (governed), edited since the governed ledger read it | `make -C governed admit ID=<id>`, then `seldon governed sync` | run both; not offered to `--fix` |
| `Document`, ledger up to date and the graph behind it | `seldon governed sync` | left to "Governed docs", which reports and fixes it |
| `Document` whose id the ledger does not hold, file present | `make -C governed catalog && make -C governed sweep`, then `seldon governed sync` | run them |
| `DataFile`, `Script`, `GeneratedFile`, or any other kind given a `content_hash` when it was created | **nothing** reads the file again. `seldon artifact update` stores whatever value it is handed | no command |

`OntologyTerm`, `Section`, `Ruling`, `Citation` and `Passage` have a hash of their text and no file path, so this check does not read them.

## How many, in the four graphs

| Graph | Compared | Same | Changed | Missing | Has a hash, no path |
|---|---|---|---|---|---|
| seldon | 179 `Document` | 176 | 3 | 0 | 2,744 |
| arnold | 580 `Document` | 560 | 0 | 20 | 6,279 |
| critical-thinking-ai | 0 | | | | 109 |
| factory | 0 | | | | 109 |

Every compared file in the four graphs is a governed document. `seldon paper sync` could not have cleared a single one.

## Findings

1. **No command clears a missing file, of any kind.** `seldon paper sync` lists the files that are in the folder, so it never sees one that is gone.
2. **A governed document that was deleted or moved stays red for good.** `seldon governed sync` retires the sections and rulings the ledger dropped, but not the `Document` itself (`retire_absent_children`, `seldon/core/governed.py`, leaves `Document` out). arnold's 20 are this case: its ledger dropped all 20, and the graph still holds them as `admitted`.
3. **`DataFile`, `Script` and `GeneratedFile` have no command.** None of the four graphs has one with a hash today.
4. **A `PaperSection` can sit in the sections folder and still be missed by `seldon paper sync`.** The command looks for the file's stem, then its full path. A section with another name and a relative path matches neither.
