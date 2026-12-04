# SEL-130: the prior-art gate acts where a note is written, and a task that cites a note is never held for that note's verdict

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03 20:50 EST. **Authored by:** factory coordinator, Desktop thread FCT-14, from a root cause analysis in the thread (17:22 to 17:40 EST) and his words of 20:41 EST.
**Governing:** seldon:AD-036 (R1: receipts; R4: a note governs a task only with a passing verdict for its bytes; R7: a committed note is immutable; R38: the dispatcher files verdict work; ADDENDUM 22: c14 judges a governing addendum by its family's verdict). This task amends R4, R38 and ADDENDUM 22 by a new addendum. His words below are the ruling's source.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.9M tokens. Basis: SEL-123's own basis (a design addendum that must pass `seldon prior-art verify`, plus a change in one module with planted-case tests).
**Parts:** A 0.25, B 0.75.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/prior_art.py, seldon/core/dispatch.py, seldon/core/criteria.py, tests/test_sel130_a_citing_task_is_not_held_for_a_notes_verdict.py, docs/design/AD-036_ADDENDUM_25_the_gate_acts_where_a_note_is_written.md, docs/evidence/sel130/, state/

**Failure class:** kind:governing_unverified | seen before: 14 verdict tasks filed across five repositories, 10 of them since 2026-12-01 (seldon 7, squiddy 3, factory 2, hazbrief-mcp 2) | cause: the gate that asks "did you look before you designed" is run again at every launch of every task that cites the note, and since AD-036 ADDENDUM 22 (merged 2026-12-02) over every addendum of the note's family, so a defect in a receipt written weeks ago holds work that designs nothing (record: squiddy tasks governed by DN-043 launched from 2026-11-10 to 2026-12-02 and every one filed on 2026-12-03 is held; squiddy/docs/evidence/sq173/receipt_families.md) | change: removes the cause

Glob and read every sibling `*SEL-130*ADDENDUM*.md` first.

## His words

2026-12-03 20:41 EST, Desktop thread FCT-14, dictated ("Selden" is seldon): "I don't fully understand the prior art gate. Whole thing was just intended to make sure that we actually look at what's already been done, just to make sure we aren't doing something stupid or duplicating or relearning something already figured out for us. It was never intended to be a super constraining pinch point."

Same message: "If something from the past is causing us problems now, then it's a chance to rethink, to question, and let us proceed down the best path with our new position of knowledge."

Same message: "I want to fix things properly."

2026-12-02 08:53 EST, thread FCT-13, as FAC-195 quotes it: "there shouldn't be any refusal ... I don't want to create a bunch of brittle processes."

## What was observed (reproduce it in Part A; do not trust it)

- Held at 2026-12-03 21:52Z by c14 `governing_unverified`: squiddy SQ-181, SQ-182, SQ-186 and REVIEW-008-F1 (since 06:19Z to 08:53Z), and seldon SEL-118 (since 10:10Z). Three of the squiddy four answer filings from critical-thinking-ai, so the book waits on them.
- The DN-043 family fails on four receipt lines of its ADDENDUM 03, committed 2026-10-21, whose rows field holds prose. Eight tasks governed by DN-043 launched between 2026-11-10 and 2026-12-02. The lines did not change; the rule did.
- seldon's AD-020 ADDENDUM 01 fails for a different defect (no External and Internal subsections) and holds SEL-118 the same way.
- The dispatcher answers each such hold by filing verdict work at 0.55M a note (SEL-121, squiddy SQ-184). For the DN-043 and DN-042 families that work cannot succeed (squiddy's filing `d14aef34`), and SEL-123 was filed to build an erratum mechanism so it can.
- None of the held tasks designs anything new under the note it cites. Holding them makes nobody look at prior art. The look the gate exists for happens, or fails to happen, when a note is written.

## The ruling, from his words

1. The gate acts where a design is made: a new note or addendum is not committed as other than a draft without its searches and receipts. That stays as it is.
2. A task is never refused registration or launch because a note on its Governing line, or a member of that note's family, lacks a passing verdict. c14 stops being a hold.
3. A note without a passing verdict is recorded once and listed where a session and he can see it (`seldon go` and whatever the pages read). It is corrected when it is next amended, or by ordinary backlog work, one at a time. The dispatcher stops filing verdict work by itself.
4. Recall at registration (the "Recall: N hit(s)" a filing prints) is untouched. It is what puts earlier work in front of whoever files.

## Part A: the cause is confirmed and the ruling is written

1. Read AD-036 with its ADDENDA 20 to 23, and in the code `verify_note`, `judge_family`, criterion c14 and the R38 filing path. Confirm or correct each line of "What was observed" from the record, with the event and commit for the day c14 began to judge families. Write it to `docs/evidence/sel130/cause.md`. If the cause is other than stated, stop after this Part and say so in the RESULT's first line.
2. Run the internal and library arms for: gate at authoring and at use, stale verification, grandfathering, advisory check against blocking check, lab notebook correction. Keep the receipts. Cite only held passages.
3. Write `docs/design/AD-036_ADDENDUM_25_the_gate_acts_where_a_note_is_written.md` with the four rulings, numbered on from AD-036's last R, his words as their source, and what each amends (R4, R38, ADDENDUM 22). Verify it until it passes; AD-036's family must still pass. Commit it with the verdict ledger in one commit.

Acceptance:
- `check: test -f docs/evidence/sel130/cause.md` passes.
- `check: python -m seldon prior-art verify --no-record docs/design/AD-036_ADDENDUM_25_the_gate_acts_where_a_note_is_written.md` passes.

## Part B: a citing task launches, and the missing verdict is listed

1. Test first, seen red, in `tests/test_sel130_a_citing_task_is_not_held_for_a_notes_verdict.py`: a task whose governing note's family carries a malformed receipt registers and is a launch candidate; the note appears in the list of notes without a passing verdict; a new note with no receipts is still committed only as a draft; no verdict task is filed by the pass.
2. Make the change at the seam the tests show. Remove nothing from the verifier: `seldon prior-art verify` reports as before.
3. Run the full suite. Then, read-only, show in `docs/evidence/sel130/held_before_after.md` that squiddy's four tasks and SEL-118 are candidates under this branch's code.
4. In the RESULT, under `## For squiddy` and `## For factory`: that the four held tasks launch once this is promoted, that SQ-184 and SEL-121 are withdrawn as no longer needed, and that SEL-123 (the erratum) stays as backlog for correcting the old receipt lines without holding anything.

Acceptance:
- `check: python -m pytest tests/test_sel130_a_citing_task_is_not_held_for_a_notes_verdict.py -q -p no:cacheprovider` passes.
- `check: test -f docs/evidence/sel130/held_before_after.md` passes.

## What not to do

- Do not edit any committed note, and do not weaken the commit-time requirement on a new note.
- Do not withdraw SEL-123, SEL-121 or SQ-184 here; say what should happen to each.
- A check only reads.
