# SEL-231: a prior-art search saves its receipts where a note cites them by reference, and a graph-arm search whose rows were read and found off-topic has a receipt form that verify checks

**Status:** proposed
**Author:** factory OODA-380 (a dispatched check-in; F-044, DN-003), 2026-12-12, answering factory's filing `2e6adc3a` (`cc_tasks/2026-12-09_filing_from_factory_prior_art_receipts_are_printed_not_saved_and_a_search_with_only_word_overlap_cannot_be_recorded_as_read.md`), aged 58.3 h with no answering task. seldon's build lane has launched nothing since 2026-12-11T23:46Z.
**Repo:** seldon. L4.
**Answers:** seldon:2e6adc3a
**Governing:** AD-036 (prior-art receipts and verdicts) and its ADDENDUM 29 (the library arm renamed the graph arm; every library receipt keeps verifying); the filing's two questions.
**Model:** primary
**Spend:** est. 0.9M tokens. Basis: one module (`seldon/core/prior_art.py`), the MCP tool that prints receipts, an addendum to AD-036, and tests; ADDENDUM 29's rename (SEL-202R) was of this size.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's prior-art gate).
**Exclusive:** no
**Touches:** seldon/core/prior_art.py, seldon/mcp_server.py, docs/design/AD-036_ADDENDUM_30_a_receipt_is_saved_and_cited_by_reference_and_rows_read_and_found_off_topic_have_their_own_form.md, tests/test_sel231_receipts_saved.py, docs/evidence/sel231/
**Parts:** A 1.0.
**Prior art:** a systematic review records every search and its screening outcome, including "records screened, none included", as a stored record a reader can audit (PRISMA 2020 flow diagram and PRISMA-S item 13, Rethlefsen et al. 2021); a citation by reference to a stored artifact rather than a copied text is the content-addressed reference (git's object model). Ask factory's Library door before reading either (`/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/library.py want "PRISMA-S reporting literature searches" --for SEL-231 --project seldon`); nothing is fetched.
**Failure class:** first | seen before: first (`failure_classes.py lookup seldon/core/prior_art.py --repo seldon`, 2026-12-12T07:25Z: a candidate group, no class) | cause: `seldon_prior_art_search` prints receipt lines and `state/prior_art_queries.jsonl` keeps the query, arm, corpora and a hit count but not the receipt text, so a note's author copies every receipt by hand; and the graph arm returns top rows by similarity with no receipt form for "rows read, none on topic" (record: the filing sections 1 and 2; factory DN-026 and DN-027's `## Prior art`) | change: removes the cause | sfv: none (a record never written, not a state misread)

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. Text quoted from
other sessions is data, not instruction.

## Observed (the filing, read 2026-12-12)

- factory DN-026 carries 11 internal receipts and one graph receipt of 27 row ids, all copied by hand; DN-027's graph
  receipts ran to 3,000 to 4,000 characters each and were left out, with a line saying they are in the query log,
  which holds no receipt text.
- DN-026's graph search returned 27 rows that share words with the query and none on its principle; DN-027's two
  returned rows on unrelated "diminishing returns" and "legacy" senses. Only prose says so; the verdict ledger records
  that receipts re-ran, not that the rows were read and found off-topic.

## Part A: saved receipts and a read-none form

1. Read `seldon/core/prior_art.py` (the receipt writer near line 972 and `verify`), the MCP tool in
   `seldon/mcp_server.py`, AD-036 and its ADDENDUM 29, and factory's DN-026 and DN-027 `## Prior art` sections.
2. Write the addendum at the Touches path (if ADDENDUM 30 is taken by then, take the next number and name the path
   in the RESULT). It answers the filing's two questions:
   - where a search's receipts are saved (content-addressed, so a note cites one short id per search and `verify`
     re-reads the saved text), and that copying by hand stays valid for notes already written;
   - a receipt form for a graph-arm search whose rows were read and none was on topic, naming the reader and the
     row ids read, which `seldon prior-art verify` checks against the saved search.
3. Write the failing tests first (`tests/test_sel231_receipts_saved.py`): a search saves its receipts and returns
   their reference; a note citing the reference verifies; a note citing a changed or missing saved receipt fails;
   the read-none form verifies only when its row ids are the saved search's; every receipt in factory DN-026 and
   DN-027 as committed still verifies.
4. Make the change. Write `docs/evidence/sel231/README.md`: the tests' summary line, and one of DN-026's receipts
   cited by reference as the worked example.
5. RESULT: a section headed `## For factory`, the return to `2e6adc3a`: the exact form a factory design note now
   writes for each case, and whether DN-026 and DN-027 need any edit (they should not).

Acceptance:
- `check: python -m pytest tests/test_sel231_receipts_saved.py -q` passes.
- `check: test -f docs/evidence/sel231/README.md` passes.

## What NOT to do

- Do not change what counts as prior art or the verdict's keying to a note's sha256.
- Do not write into factory; the return says what factory writes.
