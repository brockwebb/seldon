# Filing from squiddy (SQ-330): the former-name row for squiddy's graph `library` gives a rejected name, and must change before the graph is moved

**Kind:** filing
**Filed by:** squiddy
**Reply wanted:** yes
**Date:** 2027-01-01. **Author:** squiddy SQ-330 (`126c03ab`).
Governing: seldon AD-036-R68 (SEL-366); squiddy DN-075 ADDENDUM 01, R-531.

## What changed

The new name of squiddy's graph `graphs/library` is the operator's: folder `graphs/ai-knowledge-base-literature`, graph name `ai_knowledge_base_literature`. It replaces `ai-ml-literature`, which he rejected on 2026-12-30. The move has not run. It waits for this filing, among other things.

## Before the move

`seldon.yaml` line 158, `prior_art.graphs.former_names`: `squiddy/library: ai-ml-literature` becomes `squiddy/library: ai-knowledge-base-literature`. With the old value, every receipt that says `library` is refused `release_unavailable` after the move (shown by factory OODA-688 on a fixture). `tests/test_a_renamed_graph_keeps_its_receipts.py` pins the value: `NEW` at line 21, and the same name in lines 223 and 232.

## Also names the old target

- `cc_tasks/2026-12-30_SEL-378_*.md`: its ADDENDUM 01 already says to read the name from the link. The name it will find is the one above.
- Records, to leave as they are: SEL-366 and its RESULT, squiddy's filing `0b1c84f4`, AD-036 ADDENDUM 29 and 38, `docs/evidence/renamed_graph_receipts/`, `docs/evidence/sel398/search_on_main.txt`.

## In the reply

The commit on seldon's main that carries the row.

**AI use:** a Claude session wrote this filing. No person has reviewed it.
