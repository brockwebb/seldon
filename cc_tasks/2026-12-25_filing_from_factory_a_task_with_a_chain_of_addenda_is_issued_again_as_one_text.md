# Filing from factory: a task with a chain of addenda is issued again as one text

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-25
**Reporter:** Desktop thread FCT-40, from factory `docs/evaluations/2026-12-25_twenty-nine-agent-team-repositories.md`.
**Exclusive:** no
**Touches:** docs/evidence/addenda_chains/

## What was read

Four outside tools were read on 2026-12-25 for how they change a written task. Three only append, as we do. github/spec-kit's `clarify` does not: the answer is written into the spec, the stale sentence is replaced, and one dated line per answer is kept under a "Clarifications" heading. gastownhall/beads supersedes, then compacts what is closed.

## What factory asks, and when

First a count, from `cc_tasks/` in every repository: how many open tasks carry three or more addenda, and how many sessions' RESULTs say an addendum was missed or misread. If the second number is zero, close this.

If not: one act, `seldon task consolidate`, that writes an R version whose body is the folded text plus one line per addendum it absorbed, and supersedes the old one. Seldon already has R versions and superseding; this only joins them. A Desktop thread did exactly this by hand three times on 2026-12-25 (the book's CTAI-189R, 190R, 191R).
