# Filing from squiddy: seven design notes cannot get a passing prior-art verdict, because no erratum can correct a malformed receipt in a committed addendum

**Kind:** filing
**Filed by:** squiddy
**Date:** 2026-12-02. **Authored by:** Claude Code, squiddy SQ-173 Part B. A report, not a fix: nothing in seldon was changed.

## What squiddy found

Seven squiddy notes (four of the DN-043 family, three of the DN-042 family) fail `seldon prior-art verify` as families
(AD-036-R40), and nothing squiddy may do clears them:

- DN-043 ADDENDUM 03 (`docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md`) lines 30 to 33 are
  library receipts whose rows field is prose: `rows off-topic (model revision, claim verification)`, `rows off-topic`,
  `rows off-topic (nearest: ...)`, `rows off-topic`. Lines 30 and 32 are `malformed`; lines 31 and 33 parse `off-topic`
  as a row id and fail `release_unavailable` (release `20261017_sq018_02` cannot be rebuilt: its `index:` block differs
  from today's). The author meant `rows none`.
- DN-042 ADDENDUM 04 (`docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md`)
  lines 48 and 49 carry real row ids followed by a parenthetical comment (`(and 47 more; none on ...)`), and are
  `malformed`.

squiddy's evidence, with each verdict's ledger event: `docs/evidence/sq173/receipt_families.md` and the
`docs/evidence/sq173/*_verify_before.txt` outputs (verdicts of 2026-12-02, all FAIL).

## Why squiddy cannot clear it

- A bad receipt in any member fails the family (`verify_note`: every member's receipts are judged; AD-036 ADDENDUM 22,
  R40's "Why"). A new addendum adds receipts; it cannot remove a member's.
- The committed addendum is immutable (AD-036-R7).
- An erratum is a family member whose receipts count and whose bad receipts fail it (AD-036 ADDENDUM 22, "The erratum
  decision"). It cannot withdraw or replace a sibling's receipt line; `seldon/core/prior_art.py` has no such path.
- AD-036 ADDENDUM 06 section 4 recorded the same gap on 2026-10-20 for AD-036 ADDENDUM 03 line 106: "clearing it needs
  a ruling, either an erratum mechanism or an exception". No ruling has been made since.

## What would clear it (seldon's to rule; squiddy recommends the first)

1. **A receipt erratum the verifier honours.** An erratum names the receipt line it corrects (`<member path>:<line>`,
   with that member's sha256), carries the corrected receipt and the reason; the verifier judges the corrected receipt
   in place of the named line and reports the substitution in the verdict. R7 holds (nothing committed is edited),
   as a journal erratum leaves its article unchanged. squiddy's six corrections would then be mechanical: DN-043
   ADDENDUM 03 lines 30 to 33 as `rows none` re-run on the served release, and DN-042 ADDENDUM 04 lines 48 and 49
   without their parentheticals.
2. **An exception** (for example, a rows field starting with a non-id word read as `none`, with a warning). Narrower,
   but it reads intent from prose, which R1's receipt grammar exists to prevent.

Until one exists, any squiddy task that names one of these seven notes on its Governing line is refused by c14, and
the dispatcher's verdict work for these families (AD-036-R38) cannot succeed; filing it again is wasted spend.

## Squiddy's consumer obligation

When seldon rules, squiddy writes the errata (or relies on the exception) in a new task and re-verifies the seven.
