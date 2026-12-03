# SEL-123: an erratum can correct one receipt line of a committed note, and the verifier judges the correction in its place

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-227 (the coordinator's check-in), on squiddy's four tasks refused `governing_unverified` for 6.3 h and more.
**Answers:** seldon:2026-12-02_filing_from_squiddy_seven_design_notes_cannot_get_a_passing_prior_art
**Filing answered:** `d14aef34`, `cc_tasks/2026-12-02_filing_from_squiddy_seven_design_notes_cannot_get_a_passing_prior_art.md`.
**Governing:** seldon:AD-036 (R1: the receipt grammar; R4: a note governs only with a passing verdict for its bytes; R7: a committed note is immutable; R40 and ADDENDUM 22: an addendum or erratum is judged by its family's verdict; ADDENDUM 06 section 4: "clearing it needs a ruling, either an erratum mechanism or an exception", recorded 2026-10-20 and never ruled). The ruling, made here by the coordinator under F-028 item 1 and F-054 item 1, is the filing's recommendation 1: **a receipt erratum the verifier honours.** Recommendation 2 (read a non-id rows word as `none`) is declined: it reads intent from prose, which R1's grammar exists to prevent. Prior art the ruling follows: a journal correction notice, which is linked to the article it corrects and leaves the article's text unchanged (COPE and ICMJE correction practice; Crossmark records the update on the original); PROV-DM 5.2.2, a revision as a derivation of an entity that is kept. Both are to be cited from held copies in Part A, not from this line.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.9M tokens. Basis: SEL-111 (two Parts in two modules, each with a planted-case test) was estimated at 0.6M against the build reference class's 80th percentile of 351k; this adds a design addendum that must itself pass `seldon prior-art verify` (SEL-121's basis for that work, 0.55M, is for a whole note; here the arms are run for one subject, about a third of it).
**Parts:** A 0.35, B 0.65.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/prior_art.py, tests/test_sel123_receipt_erratum.py, docs/design/AD-036_ADDENDUM_24_an_erratum_corrects_a_named_receipt_line_and_is_judged_in_its_place.md, docs/evidence/sel123/, state/

Four squiddy tasks wait refused by c14 on one cause: SQ-181 (`6e356612`), SQ-182 (`db5acefe`), SQ-186 (`64ac0cf1`) and
REVIEW-008-F1 (`260a2f72`). Each names squiddy DN-043 on its Governing line, and the DN-043 family fails because
DN-043 ADDENDUM 03 lines 30 to 33 carry prose in a library receipt's rows field (`rows off-topic ...`). The addendum is
committed, so it cannot be edited (R7), and an erratum today is a member whose own receipts are judged but which cannot
replace a sibling's line. The same holds three DN-042 notes (DN-042 ADDENDUM 04 lines 48 and 49). Squiddy's evidence:
`../squiddy/docs/evidence/sq173/receipt_families.md`. Read the filing in full before starting.

## Part A: the ruling as an addendum with a passing verdict

1. Read AD-036, its ADDENDUM 06 section 4, ADDENDUM 22 and ADDENDUM 23, and `FAMILY_MARKERS`, `family_members`,
   `verify_note` and `judge_family` in `seldon/core/prior_art.py`.
2. Run the internal and library arms (`seldon prior-art search --internal`, `--library`) for: correction notice,
   erratum, retraction and correction linked to the original, Crossmark update, PROV revision and invalidation,
   append-only log compensating entry. Keep the receipts. Cite only held passages; an item not held is marked "from
   recall, not held; not relied on" and listed in the RESULT for a later fetch.
3. Write `docs/design/AD-036_ADDENDUM_24_an_erratum_corrects_a_named_receipt_line_and_is_judged_in_its_place.md`
   with `## Prior art` (`### External`, `### Internal`) and these rulings, numbered on from AD-036's last R:
   - An erratum of a note's family may carry one or more `receipt correction:` lines. Each names the corrected line
     as `<member path>:<line>` and that member's sha256 at the time, gives the corrected receipt in R1's grammar, and
     a reason.
   - The verifier judges the corrected receipt in place of the named line, and only when the named member's bytes
     still have that sha256. A correction naming a line that is not a receipt, or a sha256 that is not the member's,
     fails the family with its own reason.
   - The verdict reports every substitution (member, line, erratum path), so the original line stays visible.
   - Nothing committed is edited (R7 holds). A correction never names a line of the erratum that carries it.
4. Run `seldon prior-art verify` on the addendum until it passes and write the output to
   `docs/evidence/sel123/verify_addendum.txt`. AD-036's family must still pass: the addendum joins it, and a failing
   member would refuse every task AD-036 governs. Commit the addendum with the verdict ledger in one commit.

Acceptance:
- `check: test -f docs/evidence/sel123/verify_addendum.txt` passes.
- `check: python -m seldon prior-art verify --no-record docs/design/AD-036_ADDENDUM_24_an_erratum_corrects_a_named_receipt_line_and_is_judged_in_its_place.md` passes.

## Part B: the verifier honours a receipt correction

1. Write the test first, in `tests/test_sel123_receipt_erratum.py`; it fails on main. Fixture: a base note whose
   committed addendum carries one malformed library receipt (`rows off-topic (prose)`), as squiddy's do. Assert:
   - the family fails without an erratum (today's behaviour, kept);
   - with an erratum carrying a `receipt correction:` for that line (`rows none`) and the addendum's sha256, the family
     passes and the verdict names the substitution;
   - a correction whose sha256 is not the member's, or whose line is not a receipt, fails the family with that reason;
   - a correction of a line in the erratum itself fails.
2. Implement it in `seldon/core/prior_art.py`, through the existing family read (`family_members`, `verify_note`);
   no second parser for receipts.
3. Run `python -m pytest tests/ -v` (it runs long; detach it and poll to its exit line) and write the tail to
   `docs/evidence/sel123/pytest.txt`.
4. File the return to the filing (`seldon cc return`), saying squiddy may now write its six corrections as one erratum
   per family (DN-043, DN-042) and re-verify the seven notes, which clears c14 for the four tasks above.

Acceptance:
- `check: python -m pytest tests/test_sel123_receipt_erratum.py -q` passes.
- `check: test -f docs/evidence/sel123/pytest.txt` passes.

## What not to do

- Do not edit any committed note, in seldon or squiddy, and do not write squiddy's errata here: that is squiddy's task
  after the return.
- Do not read a prose rows word as `none`, and do not waive a verdict.
- Do not edit the four held squiddy tasks or remove DN-043 from their Governing lines.
- No web fetch and no citation from memory.
