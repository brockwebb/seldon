# SEL-109: the April Feynman pedagogy note is closed by its answer, and AD-020 gains the one reported lens question that answers it

**Status:** proposed
**Author:** factory coordinator, check-in OODA-201, 2026-12-02, on the `note_open_question` episode the factory's age watch raised (factory FAC-186): `docs/2026-04-03_feynman_pedagogy_gate_gap.md` has said "Open question — not a decision yet" for 5,851 hours, and no task or decision of seldon names it.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Governing:** factory F-066 item 6 and factory DN-018 section 6 (`factory/docs/design/2026-12-02_DN-018_one_author_in_his_voice_expertise_from_held_knowledge_critics_that_report_and_rules_in_their_own_graph.md`), which answer this note: the gap is closed "by the chapter plan's activities, with one reporting lens, not by a blocking gate", and "AD-020 gains one lens question, reported like the others: 'Where does the reader commit to an answer or a prediction before being told?'" (basis Brod 2021, held there). seldon AD-020 (`docs/design/AD-020_iterative_content_review_pipeline.md`); seldon AD-037-R4 (a same-model judgment is not a check, so no blocking gate).
**Model:** primary
**Spend:** est. 0.25M tokens. Basis: one note's status line and closing paragraph, one lens question added to AD-020 by seldon's own amendment convention, `seldon verify` and the test suite run once.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (seldon's authoring pipeline record).
**Exclusive:** no
**Touches:** docs/2026-04-03_feynman_pedagogy_gate_gap.md, docs/design/
**Parts:** A 1.0.

Glob and read every sibling `*SEL-109*ADDENDUM*.md` before starting.

## Part A: the note is answered where it lives

1. Read the note, AD-020, the AD-020 calibrations (001 to 003 and `docs/design/2026-04-05_ad020_calibration_consolidated.md`)
   and factory DN-018 section 6 and its "seldon" entries in the prior-art list.
2. Add AD-020's lens question as DN-018 section 6 words it, reported like the other lenses and never blocking, by
   seldon's convention for amending an AD (an addendum or an R-entry, whichever AD-020's neighbours use), citing
   factory F-066 item 6 and DN-018 section 6.
3. Change the note's status line from "Open question" to a closed status that names the answer (for example
   `**Status:** Closed 2026-12-02 by factory F-066 item 6 / DN-018 section 6 and seldon SEL-109: a reported lens
   question in AD-020, no new gate`), and add one closing paragraph saying which of its options was taken (option C's
   spirit, as a reported question) and why a gate was not (AD-037-R4). Leave the rest of the note as written.
4. Run `seldon verify` and `python -m pytest tests/ -v`.

Acceptance:
- `check: /opt/anaconda3/bin/python -c "import re,sys; h=open('docs/2026-04-03_feynman_pedagogy_gate_gap.md').read().splitlines()[:30]; sys.exit(int(any(re.search(r'^\s*\**status\**\s*:\s*\**\s*open question', l, re.I) for l in h)))"` passes.
- `check: grep -rq "SEL-109" docs/design` passes.

## What NOT to do

- Add no blocking gate and no new tier: a model's judgment of pedagogy is not a stop (AD-037-R4).
- Do not edit the glossary ontology note or any other open note.
- Write no `for_operator` item: the answer is already recorded (factory F-066, decided by the coordinator).

RESULT's first lines: the note's new status and where AD-020's lens question was added.
