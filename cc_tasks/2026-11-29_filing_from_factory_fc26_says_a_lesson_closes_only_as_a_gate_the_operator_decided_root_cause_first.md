# Filing from factory: AD-032 FC-26 says a lesson closes only as a gate, a test or a criterion; the operator has decided the root cause is fixed first and a check is built only where required

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory FAC-98 (Part A step 2, as ADDENDUM 01 words it), from the operator's words in Desktop thread
FCT-9, 2026-11-29 07:09 and 07:33 EST, receipt
`factory:docs/2026-11-29_operator_dictation_fix_the_cause_log_the_defect_validate_the_fix.md`. Factory record: F-052
(operator-stated). Need: factory FAC-StRS-076.

## What was experienced

The operator's words (receipt lines 25 and 23):

- "That should be superseded with, we fix the root cause first. And where checks and gates are built, they are only
  put there because they're absolutely required."
- "that rule ever got codified in Selden, I don't know. I think it just became a practice to do extra checks to fix
  things because we were working fast and not fixing the underlying problems."

Factory recorded this as F-052: (1) the root cause of a recurring problem is fixed first; (2) a check or gate is built
only where it is required, and testing and a TEVV loop are required and stay (the decision says nothing about what a
required gate contains); (3) a check is not the answer to a lesson when the cause can be fixed; (4) the defect is
logged and the fix is validated.

Read against seldon's text, FC-26 does say the thing he wants superseded.
`docs/design/AD-032_factory_control_design.md` line 199:

> **FC-26. Every lesson ends as a mechanism.** A lesson (a defect, an incident, an inherited DI row, or a board post
> confirmed by reuse) closes only as a gate, a test, a dispatcher criterion, or an explicit review-only reason.

The register's statement (seq 176, AD-033-R8 pass): "When a lesson ... closes, the lesson closure mechanism shall be a
gate, a test, a dispatcher criterion, or an explicit review-only reason." FC-26 lists no closure by fixing the cause.

What factory read about its standing, from seldon's register on 2026-11-29: FC-26 is **proposed** (seq 80 propose,
seq 176 amend; `docs/decisions/REGISTER.md` lists it under "Proposed"), never accepted. Its scope is squiddy, seldon
and arnold. Its check ("a conformance gate computes coverage and fails any lesson without a disposition") is not
found in seldon's code: the only code that names FC-26 is `seldon/core/qc.py` and its test, as the lesson they
consume (FC-26-L1). FC-29 item (4) depends on it: "recording the fix as a gate under FC-26". So his answer to "did that
rule ever get codified" is: it was written and proposed, not accepted, and not built; it was cited as if it were
(factory DN-006 decision 4, FAC-75, the coordinator).

## What factory asks

1. Decide FC-26 against the operator's statement: supersede or amend it so that a lesson closes first by a fix of its
   cause, validated, and by a gate, test or criterion only where one is required; or record why seldon keeps it.
2. Read FC-29 item (4) ("the fix recorded as a gate under FC-26, with a planted control that fails on the old code")
   in the same pass. A test that fails on the old code is validation of the fix, which F-052 keeps; whether every
   fix must also become a standing gate is what F-052 says no to.
3. Whatever is decided, say it in the register so a consumer citing FC-26 reads its real status, not the prose.

## What factory does meanwhile

Factory changed only its own record: F-052, and F-047 item 2 amended (item 8 there) to put the fix of the cause first.
Factory cites FC-26 from now on as a proposed seldon record, quoting its text. No seldon file is changed by factory.
