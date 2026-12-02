# SEL-095: c14 judges a governing addendum by its family's verdict, base note and sibling addenda together, as AD-036-R7 has it

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** factory OODA-166 (the coordinator), on SEL-089's RESULT section "What is left open", item "For the decision owner".
**Governing:** AD-036 (R7: a committed note's prior-art section is completed by its addenda, never edited; R4; R37; R38). The repository's own record is the prior art: `seldon/core/prior_art.py::addenda_of` and `verify_note` already verify a base note together with its addenda; SEL-084's RESULT says "an addendum is meant to be verified as part of its base note"; SEL-088's RESULT lines 128-129 say a base note's verdict changes when an addendum joins, which is correct for R7.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.2M tokens. Basis: SEL-084 and SEL-088, each a change to the prior-art gate's code with tests, at about 1M; plus a zero-token re-verify of the 42 notes.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/, tests/, scripts/, docs/design/, docs/evidence/sel095/, state/, governed/

## Why

SEL-089 recorded a verdict for every unverified note: 52 FAIL. 42 of the 52 fail only because the file has no
`## Prior art` section, or no External or Internal subsection: all 22 in hazbrief-mcp, all 13 in ai-readiness-kg, 2
in squiddy, 2 seldon errata and factory DN-010 (a base note, not an addendum). The cause is in code, not in the notes:
c14 judges an addendum named on a Governing line by its own path, and verify reads an addendum with its sibling addenda
but not with its base note, so the base's section never counts for it. That contradicts R7 and `verify_note`'s own
reading of a base note (base plus addenda). The five verdict tasks SEL-089 filed (SEL-094, SQ-169, HB-262, AR-003,
FAC-168, about 28.6M together) work around it by writing a new addendum per family. A fix of the cause comes before a
workaround (F-047 item 8's order, applied here for the same reason).

Decided by the coordinator (F-028 item 1): this is a defect against R7, not a change of rule. If the session finds
that R7 and the code do not support that reading, it says so in the RESULT, writes the AD-036 addendum that makes
the ruling with its reasoning, and proceeds; it does not ask.

## Part A: an addendum's verdict is its family's

1. Read `seldon/core/prior_art.py` (`addenda_of`, `verify_note`, `registration_holds`), `seldon/core/dispatch.py`
   criterion c14, and `seldon/core/governing_commit.py` (near line 243, "an addendum named on a Governing line is
   verified as itself"). Write the test first: an addendum with no `## Prior art` section, whose base note carries a
   passing section, is not held by c14; an addendum whose family does not pass is still held; and a bad receipt in any
   family member still fails the family (unchanged).
2. Make c14, registration's holds and the verdict lookup resolve an addendum to its base note, and judge the family's
   verdict (`verify_note(base)`, which already includes every addendum) for the family's current bytes. A note with no
   resolvable base is judged as itself, as now. Decide whether an erratum (`<stem>_erratum_NN_*.md`) is a family member
   the same way, and record the decision with its reason.
3. Re-verify, with zero model calls, the families of the 42 structural FAILs SEL-089 listed in
   `docs/evidence/sel089/verdicts.md`, recording each verdict in its own repository's ledger as SEL-089 did (reuse
   `scripts/sel089/verify_all.py` under its checkpoint plan). Write `docs/evidence/sel095/family_reverify.md`: per
   note, the old FAIL event, the new family verdict and event, and the problems of any family still failing.
4. For each of SEL-094, SQ-169, HB-262, AR-003 and FAC-168 that is still proposed, file an addendum in its repository
   with `seldon cc file` naming the notes step 3 cleared, so that task does no work on them. A task left with no note
   is withdrawn (`seldon task withdraw`, its reason this task). OODA-166 put a wait on HB-262 and AR-003 for this task
   (`seldon task wait-on <id> seldon:SEL-095`); it is satisfied when this task completes, so do not lift it by hand.
5. Write the AD-036 addendum that records the change (what c14 now reads, the family rule, the erratum decision), with
   its `## Prior art` section, External and Internal, each with receipts.

Not to do: no note's text is edited (R7); no verdict is waived; no receipt problem other than the missing section is
cleared by this change (SQ-169's 11 bad receipts stay its work).

Acceptance:
- `check: python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel095"` passes.
- `check: test -f docs/evidence/sel095/family_reverify.md` passes.
