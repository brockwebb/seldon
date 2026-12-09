# AD-036 ADDENDUM 29: the prior-art "library" arm is renamed the graph arm, and every library receipt keeps verifying

**Date:** 2026-12-09. **Status:** Accepted. Decided by SEL-201
(`cc_tasks/2026-12-09_SEL-201_filing_f8637fd8_is_answered_seldons_prior_art_library_arm_is_renamed_the_graph_arm.md`),
answering factory filing `f8637fd8`
(`cc_tasks/2026-12-05_filing_from_factory_the_operator_wants_one_thing_called_library_factor.md`), on SEL-199's
ruling (`docs/evidence/filing_rulings_2026_12_09/rulings.md`, filing 6).
**New:** AD-036-R59, AD-036-R60, AD-036-R61.
**Amends:** AD-036-R1, AD-036-R2, AD-036-R3, AD-036-R19 and AD-036-R21, one amendment each, numbered 29.1 to 29.5
below. Each changes the arm's name in the ruling's words and nothing the ruling decides.
**Code:** `seldon/core/prior_art.py` (`GRAPH_KIND`, `LEGACY_GRAPH_KIND`, `GRAPHS_ARM`, `GRAPHS_FLAG`,
`LIBRARY_FLAG_REFUSED`, `GRAPHS_KEY`, `LEGACY_GRAPHS_KEY`, `graphs_block`, `_RECEIPT_START_RE`, `_CORRECTION_RE`,
`_parse_receipt`, `Library.receipt`), `seldon/commands/prior_art.py` (`search_command`, `run_search`),
`seldon/core/filing_look.py` (`render`), `seldon/commands/go.py`, `seldon/commands/verify.py`,
`seldon/core/verdict_work.py`, `seldon/mcp_server.py` (`seldon_prior_art_search`), `seldon/commands/cc.py`
(`graphs_look`).
**Tests:** `tests/test_sel201_the_graph_arm_is_not_called_library.py` (23 tests; 22 red on the base commit,
`docs/evidence/sel201/red_on_base.txt`).
**Evidence:** `docs/evidence/sel201/uses.md` (every use of the word in `seldon/`, classified).

## 1. Why

The operator ruled on 2026-12-05, 13:25 EST: "Library is supposed to be the ONE thing. Anything else is merged into it
or renamed." (factory `docs/2026-12-05_operator_dictation_library_is_the_one_name_usage_is_not_reaching_him_and_stop_the_line_for_root_cause.md`
line 14). The one thing is factory's Library (factory DN-021). Seldon's prior-art arm that searches built graph indexes
(squiddy's graphs and `seldon-biblio`) was called the "library arm": `seldon prior-art search --library`, the
`prior_art.library` block in `seldon.yaml`, the `library receipt:` line, and the "Library:" look registration prints
(AD-036-R47). A session told to "search the library" had two meanings to choose from.

Factory's survey of every other thing called library on the machine proposed, in its row 5, that this arm be renamed
for what it searches: the graph arm, `--graphs`, `prior_art.graphs` and `graph receipt:` (factory
`docs/evidence/fac293/other_libraries.md` row 5). It cannot be merged: the Library owns no search index to merge it
into (factory DN-021 section 1). This addendum adopts that proposal and its names.

The arm's name is in about 440 committed files as a `library receipt:` line (SEL-199's scan of 2026-12-09: 438 files
under `docs/` and `cc_tasks/` across 11 checkouts). Those are history.

## 2. Prior art

The form adopted is the ordinary deprecation of a public name: new writers use the new name, readers accept both,
and records are not rewritten. A project under semantic versioning keeps old forms working within a major version and
names what it deprecates (OpenFastTrace's lifecycle page); a standard that renames a term says so in its change log
and keeps its old documents valid (W3C PROV-O's "fixed naming mismatch"); an algorithm that must be deprecated in a
live, append-only log does not rewrite the log's past entries (RFC 9162); and an architecture decision record is
superseded by a new record, never edited (Nygard 2011). The case for removing the collision rather than living with it
is the traceability literature's: different terms for one concept across artifacts break the links between them
(Fuchß et al. 2025, LiSSA).

### External

- graph receipt: query "deprecation backward compatibility rename" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_sw_openfasttrace_ug_product_lifecycle_product_lifecycle#b6:580-765, doc_rfc9162_1#b520:90647-90984, nygard2011adr#b44:3998-4255
- graph receipt: query "naming collision same name two things" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_w3c_prov_o_1#b2527:181071-181153, fuchss2025lissa#b32:8885-9306

The two queries were also run on squiddy's shared `library` graph (`library_graph_20261203_sq178_relocate`); its rows
were about other things (variable renames in code-generation papers, collision avoidance) and are not cited. Both
runs are in `state/prior_art_queries.jsonl` (commits `0c3acd97`, `81940f86`).

### Internal

- internal receipt: query "library one thing merged renamed" | repo factory@3924831255074eefb2b764a1a0fe80909310e8e0 | hits docs/2026-12-05_operator_dictation_library_is_the_one_name_usage_is_not_reaching_him_and_stop_the_line_for_root_cause.md:14, docs/design/2026-12-05_DN-021_the_library_is_a_unit_operation_of_the_factory.md:3
- internal receipt: query "library receipt release rows grammar" | repo seldon@29364a666d3283c7b3661f3b56539abed044737e | hits docs/design/AD-036_ADDENDUM_14_the_library_arm_searches_the_projects_own_graphs_first_and_a_referenced_projects_bibliography_is_not_inherited.md:106

The first is the operator's words and factory's design of the Library; the second is the grammar this addendum renames
(ADDENDUM 14, the graph list's own-graphs-first rule).

## 3. Rulings

- **AD-036-R59. The prior-art arm that searches built graph indexes is the graph arm: `seldon prior-art search --graphs`, the MCP tool's `arm: graphs`, and the query log's `arm: graphs`; `--library` (and the arm name `library`) is refused in one line naming `--graphs` and this ruling, and every line seldon prints for the arm names it the graph arm or "Graphs:", never "Library".**
  Why: the operator's ruling that "Library" names one thing, factory's Library. A refused old flag, rather than a
  silent alias, is what moves a session's habit and every script that calls it (factory `fac75_library_search.py`)
  onto the new name; it names the new flag, so the move costs one read. `--graph NAME` (pick one graph) is unchanged.

- **AD-036-R60. A graph receipt is written `- graph receipt: query "<q>" | [graph <name> | ]release <export file> sha256:<64 hex> | rows <row id>, ...`; a `library receipt:` line in the same grammar is the same receipt in its old words and verifies, for all time, exactly as a `graph receipt:` line does; the search writes only `graph receipt:`, and no committed `library receipt:` line is rewritten.**
  Why: about 440 committed files carry the old words, in five repositories, and a receipt is evidence a verdict rests
  on. Rewriting them would change the bytes every recorded verdict names (AD-036-R4) and every decision record that
  hashes a note (AD-033-R3). One reader holds both words; the verdict's ledger payload names the kind `graph` for
  either, and keeps the line's own words in `raw`. A receipt correction (AD-036-R41) carries either word.

- **AD-036-R61. The graph arm's block is `prior_art.graphs`; a block naming both `graphs` and `library` is refused at load, naming both; a block naming only `library` is read as `graphs` until `seldon.yaml` is switched by SEL-202, which waits until both the current and the previous seldon release read `graphs`.**
  Why: every consumer takes seldon's block by `ref`, and the release promoted on 2026-12-08 (`7b04458e`) requires
  `library` (`_REQUIRED` in `prior_art.py`), so switching the key in this commit would make that release refuse every
  consumer's prior-art block until promotion, and again on a rollback. Reading either word first and writing the new
  one later is the deprecation order of section 2. A block naming both is refused because the two would be one block
  under two names, and which one governs would be a guess.

## 4. Amendments

- Amendment 29.1 to AD-036-R1, its clause "A library receipt names the query string, the index release and its
  sha256, and one or more returned row ids", and "at least one library query": the receipt is the graph receipt,
  written `graph receipt:` and read in either word (AD-036-R60); a section of web receipts only must carry at least one
  graph query.
- Amendment 29.2 to AD-036-R2, its clause "re-runs each library query against the named release": each graph receipt,
  in either word, is re-run against the release it names, as before.
- Amendment 29.3 to AD-036-R3, its clause "`seldon prior-art search --library "<query>"` wraps squiddy-library
  `search` in-process": the command is `seldon prior-art search --graphs "<query>"`, and `--library` is refused naming
  it (AD-036-R59).
- Amendment 29.4 to AD-036-R19, its clause "A library receipt whose named release cannot be rebuilt": a graph receipt,
  in either word; "a release the library still carries" is a release the receipt's graph still carries.
- Amendment 29.5 to AD-036-R21, its clause "The library arm searches every graph `prior_art.library.graph` lists": the
  graph arm searches every graph `prior_art.graphs.graph` lists (`prior_art.library.graph` until SEL-202,
  AD-036-R61), and a graph receipt names the graph its rows came from.

## 5. What this does not decide

- Squiddy's `library` graph keeps its name and path here. Factory's row 1 proposes renaming it (`ai-ml-literature`);
  that rename is squiddy's, and on seldon's side it changes only the path value under `prior_art.graphs.graph` and the
  graph name an unnamed receipt resolves to (the first graph listed, AD-036-R21).
- Internal identifiers (`Library`, `Libraries`, `library_plan`, `Settings.library_*`) keep their names: no person or
  session types or reads them, and the suite stands in for the arm by replacing them (`docs/evidence/sel201/uses.md`).
- Factory's `scripts/fac75_library_search.py` calls `--library` and is renamed by factory after this lands (factory
  DN-021 section 10, step R6); SEL-201's RESULT says so to factory.
