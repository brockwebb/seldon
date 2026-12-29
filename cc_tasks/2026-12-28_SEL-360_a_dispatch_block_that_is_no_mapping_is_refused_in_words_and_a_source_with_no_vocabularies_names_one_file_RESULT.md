# RESULT: SEL-360, a dispatch block that is no mapping is refused in words, and a source with no vocabularies names one file

**Date:** 2026-12-29. **Outcome:** done, Part A.

- **F-04.** `dispatch: yes`, a number, a word or a list is now refused with one reason: the block must be a mapping, and what it
  is instead. The event-store cut-over says so in one line, in the real command and the dry run, with no change of its own.
- **F-05.** A `shared_ontology.source` with no `vocabularies` now means the default vocabulary of that folder for `seldon ontology
  ingest`, `seldon verify` and `seldon paper glossary` alike.

**No registered repository starts to be checked.** None names a source without `vocabularies`, so nothing changes for them today.

Recall used: seldon:AD-040-R5, seldon:AD-017-R1, seldon:AD-017-R2, seldon:LESSON-003

**Failure class:** none (no class holds seldon/config.py or tests/test_sel103_cut_over.py; seldon/core/event_ref.py returned only a candidate group) | seen before: first | cause: the loader looks for keys before it asks whether the block is a mapping, and the default vocabulary is applied by one of the two readers (record: docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/findings.yaml F-04, F-05) | change: removes the cause | sfv: unclassed

## What changed

- `seldon/core/dispatch.py`, `load_dispatch_config`: the mapping check comes before any key is looked for.
- `seldon/config.py`, `shared_ontology_vocabularies`: the one list of vocabulary files, with the default. The ingest reader, the
  reader behind `verify` and `paper glossary`, and the glossary's footer all take it from there.
- A project that names no source is told what it was told before.

## The registered repositories

Read from each `seldon.yaml` on 2026-12-29:

| repositories | source | `vocabularies` |
|---|---|---|
| aacps-ai-policy, ai-readiness-kg, critical-thinking-ai, factory, hazbrief-mcp, health-sync, icsp_notebook, red-green-button, seldon, slosh-pipe, squiddy | named | listed |
| arnold | none | none |

The other checkouts I found on this Mac are the same: each has both settings or neither.

## Tests

- `tests/test_sel360_two_settings_read_the_same_way_everywhere.py` holds the review's red tests, plus cases for a word, a list, an
  empty list, the glossary command and a project that names no source. Before the fix 12 of its 13 failed; the one that passed is
  the project with no source, which must not change. All 13 pass now.
- With the three files the task names, 41 pass. Another 515 pass, for the dispatcher's configuration, the cut-over, verify's
  glossary check, the ontology commands and the paper commands. The whole suite was not run; the merge gate selects for this change.

## The review's record

F-04 and F-05 are `fixed` in `findings.yaml`, their two Issues are updated, and the table in `review.md` was rewritten by the script.
`red_tests_queued.py` is gone; `review.md` and `red.txt` still mention it by name, as the record of that day.

**Not changed:** a `seldon.yaml` that is itself a list still ends in a traceback. The review left that out on purpose (`review.md`, F-04 and F-05).
