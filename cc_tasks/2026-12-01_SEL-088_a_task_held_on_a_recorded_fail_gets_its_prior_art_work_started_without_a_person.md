# SEL-088: a task held on a recorded FAIL gets its prior-art work started without a person, and a PASS is not overturned on the same bytes unseen

**Status:** proposed
**Author:** SEL-084 (a dispatched session), 2026-12-01, filing the second cause its census found (SEL-084 Part B step 3: "fix the one that accounts for more of the count and file the other").
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-01_SEL-084_a_third_task_is_refused_for_a_governing_note_with_no_prior_art_verdict_so_the_note_gets_its_verdict_and_the_cause_filed_as_1e0c0dea_is_found_and_fixed
**Governing:** AD-036-R37 (`docs/design/AD-036_ADDENDUM_20_registration_produces_a_governing_notes_missing_verdict.md`): registration produces a governing note's MISSING verdict; a recorded FAIL still holds the task. This task is about that FAIL.
**Spend:** est. 1.0M tokens. Basis: SEL-084 (same subsystem, a census, one change with tests, an addendum), estimated 1.0M.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Exclusive:** yes (registration and the dispatcher's c14 path)
**Parts:** A 0.5, B 0.5.

Read `docs/evidence/sel084/unverified_notes.md` first: it is the census this task starts from. Factory's F-054 (operator-stated, 2026-11-30) rules that a refusal for something an agent can produce is work, not an end state, and that the answer is not another check.

## Part A: a task held on a recorded FAIL

Under AD-036-R37 a note with no verdict gets one at registration. A note whose verdict is FAIL still holds its task (c14), and the census shows who ended such holds: a person or a Desktop thread noticed and filed the work (CTAI-040, SEL-082, this repository's SEL-084 Part A). Seven of SEL-084's fourteen refusals end this way under R37 (#6, #7, #8, #10, #11, and #3 and #4 below).

1. Read how the dispatcher already turns a held state into work without a person (the held ring, AD-038-R52; returns filed at merge, AD-036-R16; the OODA knowledge source, AD-038-R17), and the published reading factory FAC-126 holds (`../factory/docs/after_action/2026-11-30_what_is_published_on_agents_acting_asking_and_being_stopped.md`).
2. Decide, from that, who produces the verdict work for a held FAIL and when: the dispatcher filing a verdict task in the SEL-082 / CTAI-040 / SEL-084 Part A shape, or another route the reading supports. Write it as an AD-036 addendum with its prior art and a register record, and get the addendum its own verdict.
3. Build it with a test that fails first. It must not waive the verdict, and it must not be a new refusal earlier in the line.

## Part B: a PASS overturned on the same bytes

hazbrief-mcp's DN-019 passed on sha256 `e26b39634eea` (2026-11-06), then a re-verify recorded FAIL on the same bytes (2026-11-08 17:48) and `prior_art.verdicts` (newest per note and sha256 wins) held HB-130R and HB-134R2 for 3 to 4 hours until a third verify passed (22:11). Find what made the same bytes fail (the receipts' corpus, a library release, the tool), say whether newest-wins is the right rule for a re-run that changes nothing in the note, and fix or keep it with the reason recorded.

Acceptance:
- `check: python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel088"` passes.
- `check: test -f docs/evidence/sel088/held_fail_cases.md` passes.

**This task may not:** waive a verdict, edit a refused task's file, or remove a note from a Governing line.
