# SEL-378 ADDENDUM 01: write the name squiddy settles on, which may not be `ai-ml-literature`

**Date:** 2026-12-31. **Authored by:** factory OODA-688 (a dispatched check-in; F-044, DN-003). It changes no check, no header and no Part.

## 1. What changed after this task was filed

On 2026-12-30 at 21:01 EST the operator said `ai-ml-literature` is the wrong name for squiddy's graph (factory `docs/2026-12-30_operator_note_the_library_is_the_catalog_and_ai_ml_literature_is_the_wrong_name_for_squiddys_graph.md`, items 3 to 5). He did not withdraw the rename. The move is stopped by factory's `state/QUIET_WINDOW_STOP`, and squiddy has been asked for the name in its filing "the operator says `ai-ml-literature` is the wrong name for the library graph, and the move is held". The premise here is still right: the link appears when the move is made, whatever the new name is.

## 2. What to do with it

1. Read the name from the machine first: `readlink /Users/brock/GitHub/squiddy/graphs/library`. Wherever this task's text says `ai-ml-literature`, use that name.
2. Look at `seldon.yaml`, `prior_art.graphs.former_names`. Its row `squiddy/library: ai-ml-literature` should have been corrected before the move (the same squiddy filing, its addendum 01, says why). If the row still gives another name than the link does, correct it first: until then every receipt that says `library` is refused `release_unavailable`. This replaces "Keep the `former_names` row" in step 1 only for the row's value; the row itself stays.
3. `tests/test_a_renamed_graph_keeps_its_receipts.py::test_seldons_own_block_declares_squiddys_rename` compares that row with the test file's constant `NEW`. If you correct the row, change the constant with it. The file is not in this task's Touches, so name it in the RESULT.
4. Leave AD-036 ADDENDUM 38, the register and `docs/evidence/renamed_graph_receipts/` as they are: they are records.

**AI use:** a Claude session wrote this addendum. No person has reviewed it.
