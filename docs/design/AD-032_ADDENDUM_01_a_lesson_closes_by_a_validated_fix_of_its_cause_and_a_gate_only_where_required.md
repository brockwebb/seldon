# AD-032 ADDENDUM 01: a lesson closes by a validated fix of its cause, and a gate only where one is required

**Date:** 2026-11-30. **Status:** Accepted, operator-stated. Recorded by SEL-074
(`cc_tasks/2026-11-29_SEL-074_five_open_filings_are_answered_a_return_that_answers_two_the_held_ring_the_dashboards_other_protected_paths_and_fc26.md`, Part B).
**Answers:** factory `993778c4` (FC-26 says a lesson closes only as a gate; the operator decided root cause first).
**Supersedes:** AD-032 FC-26 (proposed since 2026-10-03, register seq 80 and 176; never accepted, never built).
**Amends:** AD-032 FC-29 item (4) and its closing clause, which recorded the fix "as a gate under FC-26".
**New:** AD-032-R1. **Code:** none changed for the ruling; `seldon/core/qc.py` and
`tests/test_qc_calibrate_judge.py` name the lesson they consume as FC-26-L1, which stays an accepted record.

## 1. Evidence

The operator, Desktop thread FCT-9, 2026-11-29 07:33 EST, word for word in factory
`docs/2026-11-29_operator_dictation_fix_the_cause_log_the_defect_validate_the_fix.md`, lines 23 and 25:

- "that rule ever got codified in Selden, I don't know. I think it just became a practice to do extra checks to fix
  things because we were working fast and not fixing the underlying problems."
- "That should be superseded with, we fix the root cause first. And where checks and gates are built, they are only put
  there because they're absolutely required."

factory records it as F-052 (operator-stated, register seq 79): (1) the root cause of a recurring problem is fixed
first; (2) a check or gate is built only where it is required, and testing and a TEVV loop are required and stay;
(3) a check is not the answer to a lesson when the cause can be fixed; (4) the defect is logged and the fix validated.

What FC-26 was, read from this register: proposed (seq 80, amended seq 176), scope squiddy, seldon and arnold. Its
check ("a conformance gate computes coverage and fails any lesson without a disposition") is not in seldon's code. The
only code naming it is `seldon/core/qc.py` and its test, as the source of the lesson they consume (FC-26-L1). It was
cited as if it were in force (factory DN-006 decision 4, FAC-75). So the answer to "did that rule ever get codified" is:
written and proposed, never accepted, never built.

## 2. Prior art

### Internal

- factory F-052, the operator's decision this records, and its need FAC-StRS-076:
  - internal receipt: query "lesson closes fix root cause gate only where required" | repo factory@94787fb4d5f6e169b4cf9d35beac6ba8f2cdb99c | hits docs/decisions/register/00079_factory-f-052_accept.yaml:1, docs/se/strs.md:84, docs/decisions/REGISTER.md:9
  - internal receipt: query "lesson closes fix root cause gate only where required" | repo seldon@3fd1ec08afcd420c61edd3181a622249c3df5f92 | hits none

### External

Cited from memory (this task's Network line is `none`).

- **Corrective and preventive action (ISO 9001:2015 clause 10.2; 21 CFR 820.100):** a nonconformity is answered by
  eliminating its cause, and the action's effectiveness is verified. The fix of the cause and its verification are the
  closure; an added inspection is one possible action, not the required form.
- **Deming, *Out of the Crisis* (1986), point 3:** "cease dependence on inspection to achieve quality". Inspection added
  in place of a fixed process is what F-052 ends.
- **A regression test written before the fix** (FC-29's planted control; this repository's CLAUDE.md section 5): the
  validation F-052 keeps. It is a test of the fix, not a standing gate added beside it.

## 3. Rulings

- **AD-032-R1. A lesson (a defect, an incident, an inherited DI row, or a board post confirmed by reuse) closes first by a fix of its cause, logged and validated by a test that fails on the code before the fix; a gate, a check or a dispatcher criterion is added only where one is required because the cause cannot be fixed or a required test, evaluation, verification and validation loop needs it, and the record of the lesson says which; this ruling says nothing about what a required gate contains. It supersedes AD-032 FC-26, and FC-29 item (4) reads "the fix validated by a planted control that fails on the old code, and a gate only where AD-032-R1 requires one".**
  FC-26's coverage report (lessons with a mechanism over all lessons) is not carried over: a lesson closed by a fix of
  its cause has no mechanism beside its test, and a coverage figure that counted only gates would count the band-aids
  F-052 ends. FC-29's closing clause ("shall not permit an incident to close without a linked gate id and its control
  run") reads "without the fix's validation and its run".
