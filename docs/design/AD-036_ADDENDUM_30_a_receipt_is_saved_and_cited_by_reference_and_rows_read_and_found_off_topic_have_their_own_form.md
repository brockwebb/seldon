# AD-036 ADDENDUM 30: a search saves its receipts and a note cites them by reference, and a graph search whose rows were read and found off-topic has a receipt of its own

**Date:** 2026-12-12. **Status:** Accepted. Decided by SEL-231
(`cc_tasks/2026-12-12_SEL-231_a_prior_art_search_saves_its_receipts_and_rows_read_and_found_off_topic_have_their_own_form.md`),
answering factory filing `2e6adc3a`
(`cc_tasks/2026-12-09_filing_from_factory_prior_art_receipts_are_printed_not_saved_and_a_search_with_only_word_overlap_cannot_be_recorded_as_read.md`).
**New:** AD-036-R62, AD-036-R63.
**Amends:** AD-036-R1, once (amendment 30.1 below). It adds two lines that stand for receipts and changes nothing
about what a receipt is or what counts as prior art.
**Code:** `seldon/core/prior_art.py` (`SAVED_STORE_NAME`, `SAVED_ID_HEX`, `save_search`, `saved_search`,
`resolve_saved`, `_read_none`, `_parse_reference`, `Receipt.saved`, `Receipt.reader`, `prior_art_paths`,
`commit_leftovers`), `seldon/commands/prior_art.py` (`run_search`, `saved_lines`), `seldon/mcp_server.py`
(`seldon_prior_art_search`), `seldon/core/hooks.py` (`append_only_paths`), `seldon/core/reconcile.py`
(`governed_paths`), `seldon/core/toil.py` (`machine_path`), `.gitattributes`.
**Tests:** `tests/test_sel231_receipts_saved.py` (23 tests; red on the base commit,
`docs/evidence/sel231/red_on_base.txt`).
**Evidence:** `docs/evidence/sel231/README.md`.

## 1. Why

Factory's filing reports two frictions, both met in its own notes.

1. `seldon prior-art search` printed receipts and said each goes verbatim under the note's `## Prior art`. The query
   log kept the query, the arm, the corpora and a hit count, never the receipt text. So a note's author copied every
   line by hand: factory DN-026 carries 11 internal receipts and a graph receipt of 27 row ids; DN-027's four graph
   receipts ran to 3,000 to 4,000 characters each, were left out, and the note says they are "in the query log",
   which holds none of their text. DN-027 therefore has no `### External` and fails verify today (measured below).
2. A graph search returns the top rows by similarity, so it nearly always returns rows. When every row shares a word
   with the query and none is on the topic, there was no receipt form that said so; DN-026 and DN-027 said it in prose
   beside a receipt that reads, to a later reader or check, as 27 or 31 hits.

## 2. Prior art

A systematic review reports every search it ran and what screening found, including "records screened, none
included", as a record a reader can audit: the PRISMA 2020 flow diagram, and its extension for reporting literature
searches, PRISMA-S (Rethlefsen et al. 2021). The graph holds PRISMA-S's metadata row only; the item text this
addendum follows (each search recorded in full and reproducibly, with the count of records it returned) is cited from
the work's description and **requires verification** against a held copy (factory's Library door was asked,
2026-12-12, and does not hold it). Section 3's read-none receipt is that flow diagram's "screened, excluded" box for
one graph search: the rows it returned, who screened them, and that none was included.

A citation by reference to a stored artifact, rather than a copied text, is the content-addressed reference of git's
object model: an object is named by the digest of its bytes, so the name cannot be kept while the bytes change (not
held; requires verification). Archival practice names the same property fixity: "the information needed to verify
fixity (that an object is unchanged since some earlier point in time)" is a digest recorded beside the object (PREMIS
Data Dictionary 3.0, the row cited below). A saved receipt is therefore named by the sha256 of its text, and verify
recomputes it before using the text.

### External

- graph receipt: query "reporting literature search records screened" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows rethlefsen2021prismas#meta
- graph receipt: query "fixity digest identifier object" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_premis_3_0_1#b795:366817-367760

The first query was also run on squiddy's shared `library` graph; its 54 rows are about literature-search agents and
benchmarks, not about reporting a search, and are not cited (saved as `eb1f1419d249a89e` in
`state/prior_art_receipts.jsonl`; `docs/evidence/sel231/README.md` writes them as the read-none example).

### Internal

- internal receipt: query "receipts printed copied hand" | tier record | repo seldon@985dc4bdaa2a1e6f083851e41019f48834856f77 | hits cc_tasks/2026-12-09_filing_from_factory_prior_art_receipts_are_printed_not_saved_and_a_search_with_only_word_overlap_cannot_be_recorded_as_read.md:14
- internal receipt: query "query log receipt text" | repo factory@919d623acc80597882e806b7c14b71410a220b95 | hits docs/design/2026-12-09_DN-027_what_fct21_decided_the_dispatcher_seams_stop_at_six.md:8
- internal receipt: query "receipt saved content addressed" | repo seldon@985dc4bdaa2a1e6f083851e41019f48834856f77 | hits none

The first is the filing's section 1; the second is DN-027's decision table, whose decision 4 sent the filing. The
third found nothing in seldon on saving receipts by content address.

## 3. Rulings

- **AD-036-R62. A prior-art search saves its receipts, content-addressed, in the calling project's saved-receipt store beside its query log (`prior_art_receipts.jsonl`), and prints the one line a note may cite in their place, `- saved receipt: <id>`; verify reads the saved receipts back, refuses them when they no longer hash to the id, and re-runs each exactly as the copied line; copying receipts by hand stays valid, for notes written and to be written.**
  Why: the filing's first question, "where does a receipt live so a note can cite it without its text being copied
  by hand". The id is the first 16 hex of the sha256 of the receipt lines, each ended by a newline, in printed order
  (`saved_digest`): one search, one id; a search that returns the same receipts again appends nothing. A note may
  cite 16 to 64 hex; a prefix two saved searches share is refused, not guessed between. A reference the store does
  not hold, or holds changed, is `release_unavailable` naming it, as a receipt whose release is gone is (AD-036-R2):
  the reference names evidence that cannot be re-run. Verify does not trust the store (R2, "verified by re-running
  them, not by trusting a log"): the store supplies only the text, and the text is re-run. The store is one fsynced
  JSON line per saved search, stamped `prior-art/` as the log's lines are, so the run's commit, the dispatcher's sweep
  and the reconciler's prior-art journal class commit it as they commit the log (AD-036-R11, AD-034-R19), and it
  merges by union as the log does (AD-034 ADDENDUM 05; the dispatcher declares the line each pass). The store has no
  configuration key of its own: it sits beside `prior_art.log`, so a project's block needs no change, and a release
  that cannot read a new key is never asked to (SEL-114). The record tier's receipts are saved under their own id.

- **AD-036-R63. A graph search whose rows were read and none was on the topic is recorded as `- read-none receipt: saved <id> | [graph <name> | ]reader <who> | rows <row id>, ...` or `... | rows all <n>`; verify passes it only when the saved search holds one graph receipt for the graph it names, its rows are exactly that receipt's rows (or `all <n>` is that receipt's row count), and that receipt re-runs; it is a search that found nothing on the topic, so a "no prior art" sentence may stand beside it.**
  Why: the filing's second question. The form is the systematic review's screening record (section 2): which search,
  which records were screened, by whom, and that none was included. Naming the saved search, not copying its rows,
  keeps the claim checkable: a row the reader names that the search did not return, or a returned row the reader did
  not name, fails the line (`id_not_returned`), so "read, none on topic" cannot be said of rows nobody looked at.
  `rows all <n>` says the same of every row and costs one line where DN-027's rows ran to thousands of characters;
  the count must be the saved receipt's. The reader is free text and is not checked: the claim is the reader's, and
  the line records whose it is, as an author's name on a note is not verified either. A saved search with more than
  one graph receipt (the graph arm searches the project's own graphs and the shared list) needs `graph <name>`; one
  with no graph receipt, or whose graph receipt returned no rows, is refused as `malformed`, since `rows none` already
  records a search that found nothing.

## 4. Amendments

- Amendment 30.1 to AD-036-R1, its clause "each entry is a receipt": a `saved receipt:` line stands for the receipts
  of the saved search it names, and a `read-none receipt:` line for that search's one graph receipt, each judged in
  the section it stands in as the copied lines would be (AD-036-R62, R63).

## 5. The hypothesis, and what would refute it

What the change will do, measured on factory DN-026 (`docs/evidence/sel231/worked_example.json`): its 12 receipts,
3,204 characters copied by hand, become 2 lines of 147 characters, and the note verifies against factory's own
corpora and graph with every receipt `pass`. For DN-027, the four graph receipts left out (about 14,000 characters)
would be four lines of about 110 characters each. Bounds: a saved reference is about 33 characters and a read-none
line about 110 to 140; a note's prior-art section no longer grows with a search's row count.

What would refute it: a saved reference that a later verify, in another session or after a rebase, cannot resolve
(`release_unavailable ... not in state/prior_art_receipts.jsonl`) although the search that printed it committed. That
is the store not travelling with the log; the union declaration and the shared commit path are what prevent it, and
`tests/test_sel231_receipts_saved.py::test_the_store_is_an_append_only_journal_merged_by_union` pins them.

The sensor: the verdict ledger already records each receipt's status, `saved` id and `reader` (`Verdict.as_payload`).
The number that shows the fix worked is the share of graph receipts in factory's verdicts written as `saved` or
`read-none` after the release carrying this is promoted, against zero before; a `release_unavailable` whose detail
names the saved store is the refutation, counted from the same ledger. No hold, stop or alert is added.

## 6. What this does not decide

- What counts as prior art, and the verdict's keying to a note's sha256 (AD-036-R4), are unchanged.
- No committed note is edited. DN-026 verifies as it did; DN-027 fails as it did, for its missing `### External`
  (`docs/evidence/sel231/factory_verify_*.json`, identical under the base commit's code and this change's). Whether
  factory completes DN-027 with an addendum is factory's.
- A seldon release that predates this one reads a `saved receipt:` or `read-none receipt:` line as an unknown receipt
  and fails the note. So a note uses the new forms only once the release its repository runs carries this change
  (`python -m seldon release status`); this addendum itself carries copied receipts for that reason.
