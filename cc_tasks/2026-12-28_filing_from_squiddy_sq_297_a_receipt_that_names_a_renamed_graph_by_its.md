# Filing from squiddy (SQ-297): a receipt that names a renamed graph by its old name still verifies, and a graph with a link beside it is searched once

**Kind:** filing
**Filed by:** squiddy
**Reply wanted:** yes
**Date:** 2026-12-27. **Author:** squiddy SQ-297 (`511d8ad3`), which built and rehearsed the move and did not run it.
Governing: seldon AD-036-R21, R25 and R26 (a receipt names its graph by its directory name); AD-036 ADDENDUM 29 (readers accept both names, records are not rewritten); squiddy DN-075.

## 1. What will happen

squiddy's graph `graphs/library` becomes `graphs/ai-ml-literature`, and `graphs/library` stays as a link to it until at least 2027-03-31. The move waits for this filing's answer.

## 2. What breaks in seldon if nothing changes (read in the code, not run)

- `library_plan` names a graph by its folder after links are followed. After the move `graph library` in a receipt is an unknown graph in every repository but squiddy. Receipt lines that name it on 2026-12-27: seldon 89, squiddy 82, factory 56, hazbrief-mcp 52, critical-thinking-ai 8, icsp_notebook 3.
- `_own_graph_dirs` lists every `graphs/*/graph.yaml`. Inside squiddy the link and the folder both match, so one graph is searched twice under two names.

## 3. What squiddy asks for

**Before the move:**

1. A receipt, and a call's `--graph`, that says `library` reaches the renamed graph. New receipts write the new name. Old receipts are not rewritten.
2. A graph reached by two paths is listed and searched once, under the folder's real name.
3. How seldon learns the old name is seldon's to decide. The link says it while it stands; receipts outlive the link, so a declared list of former names would last longer.

**Any day after the move, while the link stands:**

4. `seldon.yaml` `prior_art.library.graph`, the ten rows of `models/calibration/set.yaml` and `scripts/qc001/seed_calibration_set.py` name the new path. They work through the link until then.

**In the reply:** the release that carries 1 and 2, and that the dispatchers run it.

## 4. The number to watch

Receipts that name `graph library` and are refused: 0 before the move and 0 after.
Where to look: squiddy `docs/design/2026-12-27_DN-075_a_graph_is_renamed_without_losing_what_cites_it.md` and `docs/evidence/library_graph_renamed/uses.md`.
