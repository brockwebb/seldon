# AD-020 ADDENDUM 01: the review reports where the reader commits to an answer or a prediction before being told

**Date:** 2026-12-03. **Status:** Accepted. Written by SEL-109
(`cc_tasks/2026-12-02_SEL-109_the_april_feynman_pedagogy_note_is_closed_by_its_answer_and_ad020_gains_the_one_reported_lens_question_that_answers_it.md`),
from factory F-066 item 6 and factory DN-018 section 6
(`factory/docs/design/2026-12-02_DN-018_one_author_in_his_voice_expertise_from_held_knowledge_critics_that_report_and_rules_in_their_own_graph.md`).
**Amends:** AD-020 section 2.1 (Tier 3, Secondary Lens Sweep): one lens added. **Answers:**
`docs/2026-04-03_feynman_pedagogy_gate_gap.md`. **Reads, does not amend:** AD-037-R4.

## 1. Evidence

The April note (`docs/2026-04-03_feynman_pedagogy_gate_gap.md`) found a class of failure the pipeline detects only
by its symptom: a section that tells the reader what to think instead of letting the reader derive it ("Can the
reader derive the insight, not just receive it?"). The Bloom check flags the section as stopping at Apply but cannot
say why; calibration 002 (Ch 4) found that the Bloom check "rarely produces actionable findings on its own". The note
listed four options and deferred. It stayed open from 2026-04-03 until factory's age watch raised it (FAC-186).

Factory DN-018 section 6 answered it: the gap is closed by the chapter plan's activities (factory DN-003 carries
every chapter on a problem attempted before explanation, and its pilot measures whether readers do the activity),
"with one reporting lens, not by a blocking gate". That lens is the one question this addendum adds.

## 2. Prior art

- Brod 2021, held in factory's graph and quoted by DN-018 section 6: "predicting boosts surprise about unexpected
  answers, which leads to enhanced attention to the correct answer". Committing to a prediction before the answer is
  the mechanism the April note's "derive the insight, not just receive it" asks for, stated as something a reviewer
  can look for on the page.
- No primary source of Feynman's own method is held (DN-018 section 6); DN-003 already declines the "Feynman
  technique" label, so the lens is named for what it checks, not for him.
- AD-037-R4: a same-model judgment is one correlated instrument, so it is not a check. A gate that blocks a section
  on a model's reading of its pedagogy would be exactly that, which is why the lens reports and never stops.

## 3. Ruling

- **AD-020-R1. The Tier 3 Secondary Lens Sweep shall also ask "Where does the reader commit to an answer or a prediction before being told?", reported like the other secondary lenses in the same blended pass and synthesis, with its findings tagged `[prediction]`, and it shall never block a section or add a gate or tier.**

What the lens reports: for each major section, where the reader is asked to commit (a prediction, an attempted
problem, a guess at a tradeoff) before the text gives the answer, and the sections that state a conclusion the
reader was never asked to reach first. Its findings cluster with the others under AD-020 section 2.2; when it
converges with `[bloom]` on one section, the cluster says why that section stopped at Apply, which is the
distinction the April note asked for between a consolidation section and a lecture.

**Code not yet carrying it.** The Tier 3 sweep runs by hand (AD-020 Phase 1) and through the built-in
`secondary_sweep` prompt in `seldon/commands/audit_dispatch.py` (`_system_prompt_for`), which still names only the
four earlier lenses. SEL-109 was declared to touch docs only, so the prompt is left as it was and the gap is Issue
8adc41a5 ("AD-020-R1 prediction lens absent from the secondary_sweep fallback prompt"); the register record carries
`review_only: none` (no consumer yet, AD-033-R6) until that Issue's fix names the prompt as its consumer.

**What would change it** (DN-018 section 6): the DN-003 pilot's measures showing readers skip the activities the
plan carries. The lens then becomes a check on the activity's placement, still reported.
