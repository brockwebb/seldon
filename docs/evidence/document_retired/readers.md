# What reads a `Document` node, and whether a retired one appears

**Task:** SEL-357. **Read:** 2026-12-28, by searching `seldon/` for the type's name, for every Cypher query that matches any `Artifact`, and for every reader of the state machines.

## Changed so that a retired document does not appear

| Reader | Should it appear? | What was done |
|---|---|---|
| `verify`, "File hashes" (`check_file_hashes`) | No. Its file is gone, and that is already recorded | the query leaves it out |
| `verify`, "Governed docs" (`governed.out_of_date`) | Only when the ledger holds it again: then it is out of date | a retired document in the ledger counts as not synced, so `--fix` restores it |
| The sync's name lookup for new `mentions` edges (`governed.resolvable_targets`) | No. A document that moved left its name to the one at the new path | the query leaves it out. The old edges stay |
| `seldon link create --from-name / --to-name`, and any lookup by name (`graph.find_any_artifact_by_name`, `find_artifact_by_property`, `live_namesakes`) | Not beside a live one of the same name: the lookup would refuse as ambiguous | `retired` joins `graph.RETIRED_STATES`. An id still finds it |
| `seldon paper impact`, `seldon issue create --affects`, paper references (`graph.resolve_any_artifact_by_name`) | Yes, when nothing live holds the name, with its state said | follows from the line above |
| `seldon governed status` | Counted apart | prints `N Document artifact(s), and M retired` |

`RETIRED_STATES` is shared, so a retired `Section`, `Ruling`, `Passage` or `ExternalReference` is now skipped by name too, for the same reason.

## Left as they are, with the reason

| Reader | Does it appear? | Why that is right |
|---|---|---|
| `seldon governed search` (`governed.search`) | No | the index covers `Section`, `Ruling`, `Passage` and `Citation`, never `Document`. It does return the retired sections of a gone document, as it did before |
| Rulings that constrain a task (`read_rulings`, `match_rulings`, `binding_ruling_ids`, `non_binding_constraints`) | No | they read `Ruling` nodes by their own state, and a gone document's rulings are already retired |
| `constrained_by` on a decision not in force (`decisions.py`, through `open_states`) | No | a `Document` cannot be the source of that edge |
| `seldon artifact create`'s duplicate-name check (`_name_holder`) | No | it goes through `live_namesakes`, above |
| `seldon handoff`'s design-note check (`handoff.design_notes_in_graph`) | Yes, if its file is there and was touched in the session | the same check already counts that file from the disk, so the answer cannot change |
| `governed.existing_documents` | Yes, with its state | the sync has to see a retired document to restore the same node |
| `governed.graph_counts`, `seldon status`, `seldon go`'s totals, `seldon artifact list` | Yes | they count or list every node with its state. Retired sections and rulings are in them already |
| `seldon docs check`, and the documentation figure in `seldon go` | Yes | a `Document` has no authored properties, so it adds no gap |
| Provenance and dependents (`graph.get_provenance_chain`, `get_dependents`), the replay check | Yes | they are the record, and the edges are kept (AD-030-R24) |
| `seldon req import`, `seldon req trace` | No | a governed `Document` is never a target there |
| Paper build's reference map | No | `Document` is not a reference type |
| `seldon go`, recall and prior art | No | they read files and the decision register, not `Document` nodes |

## What else reads the `Document` state machine

- `validate_transition` refuses a move it does not list. This is the reader the change is for.
- `get_initial_state` takes the first state, still `cataloged`.
- `terminal_states` and `open_states` are asked about `Document` in one place, the duplicate-name check. No state of a document is terminal now, so a **declined** document holds its name against a new hand-made `Document`, where before it did not. Its file is still there under that name. No graph has a declined one.
- `make -C governed` and squiddy keep their own list of manifest states and never read this one.
