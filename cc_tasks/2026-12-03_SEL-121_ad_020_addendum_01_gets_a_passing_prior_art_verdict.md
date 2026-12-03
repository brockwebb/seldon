# SEL-121: AD-020 ADDENDUM 01 gets a passing prior-art verdict so the task it holds can launch

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** the dispatcher (AD-036-R38, SEL-088). Source: criterion c14 (`governing_unverified`) holds `ba8227a9` (SEL-118 the secondary sweep fallback prompt carries ad020r1s prediction lens) on `docs/design/AD-020_ADDENDUM_01_the_review_reports_where_the_reader_commits_to_a_prediction_before_being_told.md` (sha256 `b497d1088160`).
**Governing:** seldon:AD-036 (R1: a note carries External and Internal prior art with receipts; R4: a note governs a task only with a passing verdict for its current bytes; R38: this filing). No new decision.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.55M tokens. Basis: SEL-082 and critical-thinking-ai CTAI-040, the same work for one note, were estimated at 0.55M (`dispatch.verdict_work.spend_tokens`).
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** docs/design/AD-020_ADDENDUM_01_the_review_reports_where_the_reader_commits_to_a_prediction_before_being_told.md, docs/evidence/sel121/, state/

`docs/design/AD-020_ADDENDUM_01_the_review_reports_where_the_reader_commits_to_a_prediction_before_being_told.md` holds `ba8227a9` (SEL-118 the secondary sweep fallback prompt carries ad020r1s prediction lens). Its recorded verdict for these bytes is FAIL:

  - missing: no `### External` subsection (AD-036-R1)
  - missing: no `### Internal` subsection (AD-036-R1)

## Part A: do the missing work

1. Run `seldon prior-art verify docs/design/AD-020_ADDENDUM_01_the_review_reports_where_the_reader_commits_to_a_prediction_before_being_told.md` and read what it reports. Write its output to `docs/evidence/sel121/verify_before.txt`. If it PASSES unchanged (a receipt that could not be run before may run now: hazbrief-mcp's DN-019 failed and then passed on the same bytes on 2026-11-08), the verdict is recorded: say so in the RESULT and stop.
2. Read the note's `## Prior art` section and list each receipt the verify failed and each external item cited from memory.
3. Run the internal and library arms (`seldon prior-art search --internal`, `--library`), one query at a time, for the note's subject and for each item from step 2. Keep the receipts.
4. For each external item: if a held copy supports the sentence that cites it, cite the held passage with its receipt. If nothing held supports it, mark it "from recall, not held; not relied on" and list it in the RESULT with its title for a later fetch. Do not fetch; this task has no network.
5. Complete or refresh the External and Internal subsections AD-036-R1 asks for, with the receipts. A note is immutable once committed (AD-036-R7): complete a committed base note's section through an addendum, and change nothing else in the note, not its rulings. If the searches turn up held work that contradicts a ruling, do not rewrite it; say so in the RESULT's first lines.
6. Run `seldon prior-art verify` until it passes and write its output to `docs/evidence/sel121/verify.txt`. Commit the note (or addendum) with the verdict ledger the verify appended to, in one commit, as the commit gate requires.
7. In the RESULT's first line say whether the held task(s) can now launch.

Acceptance:
- `check: test -f docs/evidence/sel121/verify.txt` passes.
- `check: python -m seldon prior-art verify --no-record docs/design/AD-020_ADDENDUM_01_the_review_reports_where_the_reader_commits_to_a_prediction_before_being_told.md` passes.

## What not to do

- Do not edit a held task's file, and do not remove the note from its Governing line.
- Do not waive the verdict. No external web search and no citation from memory.
