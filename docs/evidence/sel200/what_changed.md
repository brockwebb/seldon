# SEL-200: what changed in `docs/evidence/finished_work_first/decision.md`

Task: `cc_tasks/2026-12-09_SEL-200_filing_4f82a76a_is_answered_the_finished_work_first_decision_quotes_sugimori_1977_in_its_own_words.md`.
Filing answered: `4f82a76a` (`cc_tasks/2026-12-05_filing_from_factory_finished_work_first_decision_md_line_66_quotes_fin.md`).
Ruling: `docs/evidence/filing_rulings_2026_12_09/rulings.md`, filing 1. Source of every new fact: factory
`docs/evidence/srpt_works/verdict.md` (FAC-286, read 2026-12-05 from factory's held copy
`corpus/inbox/sugimori1977tps.pdf` and the OpenAlex and Crossref records), read here read-only.

Only section 3.2 changed. No verdict, no ruling, no other section, no register record and no part of AD-034
ADDENDUM 30 changed.

## 1. The Sugimori item (was lines 66-68)

Old:

```
- **Kanban's "finish before start" pull rule** (Sugimori, Kusunoki, Cho and Uchikawa 1977, "Toyota production system
  and Kanban system", *International Journal of Production Research* 15(6)), held by factory
  (`corpus/admission/fac20_dispositions.yaml` id `sugimori1977tps`), not read for this decision.
```

New:

```
- **Kanban's pull rule, downstream withdrawal** (Sugimori, Kusunoki, Cho and Uchikawa 1977, "Toyota production system
  and Kanban system", *International Journal of Production Research* 15(6), 553-564). In the paper's words, p. 555:
  "Toyota adopted a reverse method of 'the following process withdrawing the parts from the preceding process' instead
  of the 'the preceding process supplying the parts to the following process'." New work starts only to replace what
  downstream has withdrawn: the same direction as this ruling. Held by factory (`corpus/admission/fac20_dispositions.yaml`
  id `sugimori1977tps`; `corpus/inbox/sugimori1977tps.pdf`, FAC-137) and read by factory FAC-286 from that held copy on
  2026-12-05; see factory `docs/evidence/srpt_works/verdict.md`, statement 5.
```

Why: "finish before start" was in quotation marks and read as the paper's words. Factory's text search of the held
copy finds no such wording ("finish" and "start" occur only in "finished goods" and "starting point"). The quotation
is now the paper's own sentence from p. 555, copied from factory's verdict, with the pages (553-564) from the held
copy's cover page. "Not read for this decision" was true of SEL-142's session but no longer describes the state of
the source: factory has read it, so the item now says who read it, from what, and where the reading is.

## 2. New item: factory's verdict on the three closed works

Old: none.

New:

```
- **Factory's verdict on the three closed works** (factory FAC-286, `docs/evidence/srpt_works/verdict.md`): the
  bibliographic details of Schrage 1968, Schrage and Miller 1966 and Smith 1956 hold against both their OpenAlex and
  Crossref records. No open copy of any of them exists, so their statements above stay **not verified against a held
  copy**. Precision note: Schrage and Miller 1966's abstract is the M/G/1 analysis of SRPT (transforms of the waiting
  and time-in-system distributions, compared with other disciplines); the optimality result above rests on Schrage 1968.
```

Why: section 3.2 asked factory or a networked task to verify these citations (its lines 54-56). Factory did; the
section now points at the result. The verdicts on lines 48 and 60 ("not verified against a held copy", "from memory
and unverified") are left as written, because no held copy exists: the records confirm the bibliographic details,
not the statements. The 1966 note is factory's: its abstract does not claim optimality, so the result rests on the
1968 proof. Factory's other precision note (Schrage 1968's journal title carries "Letter to the Editor—") was not
asked for by the task and is not added; the verdict file carries it.

## 3. New item: the erratum mark

Old: none.

New:

```
- *Erratum 2026-12-09 (SEL-200, filing `4f82a76a`):* the Sugimori item above earlier read **Kanban's "finish before
  start" pull rule**, with the phrase in quotation marks as if the paper's, and said the paper was "not read for this
  decision". The phrase is not in the paper; its rule is now quoted from p. 555 with pages 553-564, and the reading is
  factory's. The line on factory's verdict for the three closed works was added. No verdict and no ruling changed.
  Record: `docs/evidence/sel200/what_changed.md`.
```

Why: the task requires the edit marked in place, dated, naming the task and the filing's id8, so a reader of the
decision sees that the text changed after AD-034 ADDENDUM 30 cited it.

## The register

Record 00529 (`seldon:AD-034-R46` amend) lists `docs/evidence/finished_work_first/decision.md` as a receipt by path,
with no content hash, so the edit does not stale it. Its `reason` field ("stated from memory, not verified against a
held copy (decision file section 3.2)") stays true of the three closed works and was not touched.
