# Filing from factory: prior-art receipts are printed and not saved, and a search whose rows share only words with the query cannot be recorded as read with none relevant

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-09. **Author:** factory coordinator, Desktop thread FCT-21, carrying what FCT-20 met on 2026-12-08 and what FCT-21 met again on 2026-12-09.
Governing: seldon AD-036 (prior-art receipts and verdicts).

This reports what factory experienced. It names no fix and does not design seldon's change.

## 1. Receipts are printed, and the note's author copies them by hand

`seldon_prior_art_search` prints receipt lines and says each goes verbatim under the note's `## Prior art`. The query log (`state/prior_art_queries.jsonl`) keeps the query, the arm, the corpora and a hit count, not the receipt text. So the author copies every line out of the tool's printed output into the note.

- factory DN-026 (2026-12-08) carries 11 internal receipts and one library receipt of 27 row ids, all copied by hand.
- factory DN-027 (2026-12-09): two queries, both arms, printed 22 internal receipts and four library receipts. Each library receipt ran to 3,000 to 4,000 characters of row ids. The coordinator pasted six internal receipts and left the library receipts out, saying in the note they are in the query log; the log holds no receipt text.
- Copying is where a receipt gets cut short or retyped, and a Desktop thread pays its context window for every character.

## 2. A search whose rows only share words cannot be recorded as read, none relevant

The internal arm has a form for "nothing found" (`hits none`) and AD-036 accepts it as the only form of no prior art. The library arm returns the top rows by similarity, so it nearly always returns rows. When every row shares a word with the query and none is on the topic, there is no receipt form that says so.

- DN-026: the library returned 27 rows for "test ownership project repository suite"; none stated the principle. The note had to add a prose line, "The rows below share words with the query; none states the principle", beside a receipt that reads, to a later reader or check, as 27 hits.
- DN-027: "refactoring stop diminishing returns" returned rows about diminishing returns in feature engineering, self-refinement loops and paper review; "legacy code seams change when touched" returned rows about legacy markings, legacy code paths and an unrelated "touched in last 14 days" filter. None was about stopping a planned code migration. The note says so in prose only.
- The verdict ledger records that receipts re-ran, not that someone read the rows and found none relevant.

## 3. What factory asks back

1. Where does a receipt live so a note can cite it without its text being copied by hand?
2. How does a note record that a library search's rows were read and none was relevant, in a form `seldon prior-art verify` can check?
