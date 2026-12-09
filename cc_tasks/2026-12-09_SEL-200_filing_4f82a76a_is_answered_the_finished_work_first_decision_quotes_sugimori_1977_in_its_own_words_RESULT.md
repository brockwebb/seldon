# RESULT: SEL-200, filing 4f82a76a is answered: the finished-work-first decision quotes Sugimori et al. 1977 in its own words and points at factory's verdict on the three closed works

Answers filing `4f82a76a` (`2026-12-05_filing_from_factory_finished_work_first_decision_md_line_66_quotes_fin`).
Built to SEL-199's ruling, filing 1 (`docs/evidence/filing_rulings_2026_12_09/rulings.md`). No addenda existed.

Recall used: none

## What changed (commit `e0688f7c`)

- **`docs/evidence/finished_work_first/decision.md`, section 3.2 only.**
  - The Sugimori item no longer puts "finish before start" in quotation marks. It names the rule as downstream
    withdrawal and quotes the paper's sentence from p. 555, copied from factory's `docs/evidence/srpt_works/verdict.md`
    (statement 5). The citation now carries pages 553-564.
  - "Not read for this decision" is replaced by: read by factory FAC-286 from the held copy
    (`corpus/inbox/sugimori1977tps.pdf`, FAC-137) on 2026-12-05, with the pointer to factory's verdict file.
  - A new item points at factory's verdict for Schrage 1968, Schrage and Miller 1966 and Smith 1956. Their bibliographic
    details hold against OpenAlex and Crossref. Their statements stay **not verified against a held copy**, because no
    open copy exists. It adds factory's precision note: the 1966 abstract is the M/G/1 analysis of SRPT, and the
    optimality result rests on Schrage 1968.
  - An erratum item, dated 2026-12-09, names SEL-200 and filing `4f82a76a` and quotes the old wording.
- **`docs/evidence/sel200/what_changed.md`** (new): the old and new text of each changed item, and why.

No verdict, ruling or other section changed. AD-034 ADDENDUM 30 and the register were not changed. No factory file
was edited. No `for_operator` item was written.

## Checks

- `grep -q "the following process withdrawing the parts from the preceding process" docs/evidence/finished_work_first/decision.md`: passes.
- `grep -q "srpt_works/verdict.md" docs/evidence/finished_work_first/decision.md`: passes.
- `test -f docs/evidence/sel200/what_changed.md`: passes.
- No test reads the decision's text. `tests/test_finished_work_lands_first.py` names the file only in its docstring,
  so no test was run or needed.
- Register record 00529 (`seldon:AD-034-R46` amend) lists the decision as a receipt by path, with no content hash,
  so the edit does not stale it. Its `reason` ("stated from memory, not verified against a held copy") still holds
  for the three closed works.

## Judgment calls

- Factory's second precision note says Schrage 1968's journal title carries the label "Letter to the Editor—". The
  task did not ask for it, so it was not added. The verdict file the decision now points at carries it.

## Spend

Part A `part_complete`: 60,323 tokens so far, wall 147.7 s. The estimate was 0.1M.

## For factory

Nothing is asked. Filing `4f82a76a` is answered by this change once it merges.
