# SEL-231 evidence: saved receipts cited by reference, and the read-none receipt (AD-036 ADDENDUM 30)

## Tests

`python -m pytest tests/test_sel231_receipts_saved.py -q` on this branch:

    23 passed in 34.73s

On the base commit's `seldon` package (985dc4bd) with the same tests: `23 failed` (`red_on_base.txt`). The two
`test_factory_notes_as_committed_parse_as_they_did` cases fail there only on their last assertion, which reads the
new `Receipt.saved` field; every committed receipt line parses on both.

Tests changed because the run now commits one more file, every one an exact list of paths: in
`tests/test_prior_art_caller.py` (two), `tests/test_attr001_union_attribute.py` (two),
`tests/test_sel038_journals_and_held_releases.py` (four, by a `SAVED` constant beside `QUERY_LOG`), and
`tests/test_sel178_a_coordinator_start_prints_the_record_for_its_handoff.py` (its comparison of two print-outs now
masks the saved id, which moves with the commit the receipts name, as it already masked the commit).

## The worked example: factory DN-026 cited by reference

`worked_example.py` (output `worked_example.json`) saves DN-026's receipt lines as committed, as the search would
have saved them had it run after this change: the 11 internal receipts as one internal search, the one graph receipt
as one graph search. It writes a scratch note under /tmp carrying two lines in place of the 12, and verifies it with
factory's own settings (its query log and the store under /tmp; nothing written into factory):

    ### Internal

    - saved receipt: 4836d86497532a2e

    ### External

    - read-none receipt: saved e8f2f05732ca22f8 | graph factory-kg | reader factory coordinator FCT-20 | rows all 27

Verdict `pass`; all 12 receipts `pass`, each the same line DN-026 carries (`same_as_copied: true`). 3,204 characters
copied by hand become 147. The read-none line says what DN-026 said in prose ("The rows below share words with the
query; none states the principle"), in a form verify checks: 27 is the saved graph receipt's row count, and a wrong
count, an unread row or a row the search did not return fails it.

A second example from this task's own search: the shared `library` graph's 54 rows for "reporting literature search
records screened" are about literature-search agents and benchmarks, none about reporting a search. Its read-none
line, as the search printed it with the reader filled in:

    - read-none receipt: saved eb1f1419d249a89e | graph library | reader SEL-231 session | rows all 54

Checked 2026-12-12 in a scratch note beside `- saved receipt: e05c71266a672ec9` (External) and
`- saved receipt: 861c16d6eeb9575d` (Internal), with seldon's settings and this branch's store copied to /tmp:
verdict `pass`, the read-none line's graph receipt re-run on the `library` graph and `pass`.

## Factory's notes as committed

`factory_verify.py` verified DN-026 and DN-027 (factory commits cd535818 and 65f1fbeb; snapshots in
`factory_notes/`, sha256 pinned in the tests) with factory's settings, once on the base commit's code
(`factory_verify_base.json`) and once on this branch's (`factory_verify_change.json`). The two are identical
receipt by receipt:

- DN-026: `pass`, 12 receipts `pass`, unchanged.
- DN-027: `fail`, `missing: no ### External subsection (AD-036-R1)`, unchanged. Its graph receipts were left out
  (the filing's section 1); this change does not edit it, and a note is never edited (AD-036-R7).

## Prior-art read

Factory's Library door, 2026-12-12: `want "PRISMA-S reporting literature searches"` answered NOT IN THE CATALOG
(request row appended to factory's requests.jsonl; zero network). seldon-biblio holds PRISMA-S's metadata row
(`rethlefsen2021prismas#meta`) and the PREMIS Data Dictionary's fixity passage, both cited in the addendum; PRISMA
2020 and git's object model are not held and are marked "requires verification" there.

## Commands

    PYTHONPATH=<checkout> python docs/evidence/sel231/worked_example.py <factory checkout> <out.json>
    PYTHONPATH=<checkout> python docs/evidence/sel231/factory_verify.py <factory checkout> <out.json>
