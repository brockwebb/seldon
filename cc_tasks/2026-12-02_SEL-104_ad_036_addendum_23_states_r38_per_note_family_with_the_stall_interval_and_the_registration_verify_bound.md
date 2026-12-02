# SEL-104: AD-036 ADDENDUM 23 states R38 per note family, with the stall interval and the registration verify bound SEL-100 built

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** factory OODA-196 (the coordinator), on SEL-100's RESULT section "Not done, and for later", first item.
**After:** 2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write
**Governing:** AD-036 (R7: a committed note is completed by addenda, never edited; R37: registration produces a missing verdict; R38: the dispatcher files verdict work, bounded per note; R40: a member is judged by its family's verdict). The repository's own record is the prior art: SEL-100's RESULT (its "Prior art" section: transactional outbox / idempotency key, DSPy Assertions' bounded retry, Python `threading` timeouts) and AD-036 ADDENDUM 21 and 22.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.55M tokens. Basis: a design-note addendum with receipts and a passing verify is the same work as SEL-099 and CTAI-040, estimated at 0.55M (`dispatch.verdict_work.spend_tokens`); no code changes.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** docs/design/AD-036_ADDENDUM_23_verdict_work_is_per_note_family_a_stalled_filing_counts_and_registrations_verify_is_bounded.md, docs/evidence/sel104/, state/

## Why

SEL-100 (finished 2026-12-02) changed what AD-036-R38 does in code, and its RESULT says the ruling text was not
amended: R38 says "one verdict task for each note c14 holds" and "while a verdict task it filed for that note has not
ended". The code now reads "note" as the note family (R40), keyed by `family_sha256`, and "has not ended" as excluding
a filing left `proposed` or `blocked` past `dispatch.verdict_work.stalled_after_s` (default 86,400 s). It also bounds
R37's registration verify by `dispatch.verdict_work.registration_verify_timeout_s` (default 600 s), records the filing
on the filed task's own `artifact_created` (`verdict_work_for`, `verdict_work_sha256`), and names the governing note
as `seldon:AD-036` in the filed task. A ruling the code has overtaken is a decision silently overridden (engineering
standards section 3: "Decisions are never silently overridden. Changes are explicit patches with justification").

Decided by the coordinator (F-028 item 1): this records SEL-100's built behaviour as ruling text. It does not change
the code. If the session finds the code and the readings above disagree, it says so in the RESULT's first lines and
writes the addendum to what the code does, naming the disagreement for a later task.

## Part A: write the addendum

1. Read SEL-100's task file and RESULT, AD-036 ADDENDUM 20, 21 and 22, and the code SEL-100 changed:
   `seldon/core/verdict_work.py` (`held_notes`, `plan`, `STALL_STATES`, `filings_in_graph`, `VW.GOVERNING_REF`),
   `seldon/core/governing_commit.py` (`verify_missing`, `_bounded`), `seldon/core/prior_art.py` (`governing_notes`),
   `seldon/commands/cc.py` (the comment SEL-100 corrected for F-06), and `seldon/core/dispatch.py`
   (`load_dispatch_config`'s two new keys).
2. Write `docs/design/AD-036_ADDENDUM_23_verdict_work_is_per_note_family_a_stalled_filing_counts_and_registrations_verify_is_bounded.md`
   in the form of ADDENDUM 21 and 22 (`## 1. Evidence`, `## 2. Prior art` with `### External` and `### Internal`,
   `## 3. Decisions`, `## 4. What is left open`). It amends R38 and R37 with amendments numbered on their face, and
   states each with the code that implements it and the test that holds it:
   - R38's "note" is the family (R40): one filing per family, keyed by the family head and `family_sha256`; a filing
     naming any member counts for the family.
   - R38's "has not ended" excludes a stall: a filing still `proposed` or `blocked` past `stalled_after_s` spends one
     try of the bound, so `prior_art_work_exhausted` can fire. State the basis SEL-100 gave, and that there is no
     measured basis for how long a verdict task legitimately stays proposed.
   - The filing is recorded in the write that registers it (the outbox pattern); the event is the audit line.
   - R37's registration verify is bounded by `registration_verify_timeout_s`; past the bound nothing is recorded, the
     hold stands and R38 files the work. State SEL-089's measured basis (median 55 s, p95 211 s, max 326 s).
   - The filed task's Governing line names `seldon:AD-036`, and `governing_notes` resolves a `<repository>:` id only in
     the repository of that name.
3. Prior art: cite held passages with receipts from `seldon prior-art search --internal` and `--library`, one query at
   a time (outbox / idempotency key; bounded retry; thread timeouts). An external item nothing held supports is marked
   "from recall, not held; not relied on" and listed in the RESULT. Do not fetch; this task has no network.
4. Run `seldon prior-art verify` on the addendum until the family passes, and write its output to
   `docs/evidence/sel104/verify.txt`. Commit the addendum with the verdict ledger the verify appended to, in one
   commit, as the commit gate requires.

Acceptance:
- `check: test -f docs/design/AD-036_ADDENDUM_23_verdict_work_is_per_note_family_a_stalled_filing_counts_and_registrations_verify_is_bounded.md` passes.
- `check: test -f docs/evidence/sel104/verify.txt` passes.
- `check: python -m seldon prior-art verify --no-record docs/design/AD-036_ADDENDUM_23_verdict_work_is_per_note_family_a_stalled_filing_counts_and_registrations_verify_is_bounded.md` passes.

## What not to do

- Do not edit AD-036 or any earlier addendum (R7). Do not change code or tests; a disagreement found is named, not fixed.
- Do not touch F-02 or F-08 of REVIEW-008; they are SEL-101's.
- No external web search and no citation from memory.
