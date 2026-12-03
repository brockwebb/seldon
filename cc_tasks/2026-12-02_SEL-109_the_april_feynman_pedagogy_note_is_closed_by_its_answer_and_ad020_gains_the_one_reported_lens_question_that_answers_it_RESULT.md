# RESULT: SEL-109, the April Feynman pedagogy note is closed by its answer, and AD-020 gains the one reported lens question that answers it

**Note's new status:** `**Status:** Closed 2026-12-02 by factory F-066 item 6 / DN-018 section 6 and seldon SEL-109: a reported lens question in AD-020 (AD-020-R1, ...), no new gate` (`docs/2026-04-03_feynman_pedagogy_gate_gap.md` line 5), with a closing section `## Closed (2026-12-02)` at the end.
**Lens question added in:** `docs/design/AD-020_ADDENDUM_01_the_review_reports_where_the_reader_commits_to_a_prediction_before_being_told.md`, ruling AD-020-R1 (Tier 3 Secondary Lens Sweep, tagged `[prediction]`, reported, never blocking), registered as a pending accept record `docs/decisions/register/pending/00001_6721fc9325a8d3b6_seldon-ad-020-r1_accept.yaml` (numbered at merge).

**Task:** SEL-109 (task `9daddfdf`). **Branch:** `worktree-iterative-rolling-eclipse`. **Commits:** `d24d8613` (Part A) and this RESULT.
**Addenda:** none (`ls cc_tasks/ | grep SEL-109` lists the base task only).

Recall used: seldon:AD-020, seldon:AD-037-R4

- AD-020 (its register record and section 2.1) placed the question in the Tier 3 blended sweep with a lens tag, so it
  is "reported like the others" in the existing synthesis rather than a new gate or tier.
- AD-037-R4 is the stated reason a gate was not taken, in the addendum's prior art and the note's closing paragraph.
- The other hits (QC-001 RESULT, AD-029, AD-038-R17, AD-013-R1, AD-029-A, AD-033-R1) did not change the approach.

## What was done

1. Read the note, AD-020, calibrations 001 to 003 and the consolidated calibration, and factory DN-018 section 6 and
   its seldon prior-art entries (which already record the note as "answered by section 6 (its option C's spirit, as a
   reported lens question; no new gate)").
2. Amendment form: AD-020 had no R-entries or addenda. seldon's current convention for amending an AD is
   `AD-NNN_ADDENDUM_NN_<slug>.md` carrying a labelled ruling with a register record (AD-033, AD-034, AD-037 families),
   so AD-020 ADDENDUM 01 carries AD-020-R1. AD-020's base note is left untouched so its registered source lines hold.
3. The note's status line now names the answer; a closing section says option C's spirit was taken as a reported
   question, the practice itself lives in factory DN-003's chapter activities, and option A or any blocking form was
   not taken because of AD-037-R4. The rest of the note is as written.
4. The ruling cites Brod 2021 as held in factory and quoted in DN-018 section 6; no new search was run (Network: none),
   and the addendum says no primary source of Feynman's method is held.

## A gap found, recorded, not fixed (out of declared touches)

The Tier 3 sweep's only machine carrier is the built-in `secondary_sweep` prompt in
`seldon/commands/audit_dispatch.py` `_system_prompt_for` (used by the `seldon_audit` MCP tool and `audit-dispatch`).
It still lists only narrative, clarity, visual and motivation; `.claude/agents/auditor.md` defines no Tier 3 sweep.
This task's Touches were docs only, so the prompt was not changed. Filed as Issue `8adc41a5-61d8-424e-a567-c98898b1df2c`
("AD-020-R1 prediction lens absent from the secondary_sweep fallback prompt", missing_content, target code), and the
register record carries `review_only: none` (AD-033-R6: no consumer yet) instead of naming a consumer that does not
read it. The fix is a one-line prompt change plus a test in `tests/test_mcp_audit.py`.

## Checks

- `check: /opt/anaconda3/bin/python -c "...open question..."` on the note: exit 0 (passes).
- `check: grep -rq "SEL-109" docs/design`: exit 0 (passes).
- `seldon verify`: Decision register passes ("1 pending record(s), numbered at merge: seldon:AD-020-R1 accept");
  Prior art passes. Two failures, neither in a file this task touched: File hashes (3 modified:
  `seldon_architectural_decisions.md`, `2026-09-15_standing_dispatcher.md`, `AD-036_ADDENDUM_01_self_test.md`) and
  Governed docs (516 never cataloged). One warning: Requirements (3 unverified).
- `python -m pytest tests/` (via dotenv, `-n 6 -p no:randomly`, PYTHONPATH=worktree): **4919 passed, 8 skipped in
  1544 s, EXIT 0.**

## Not done, by the task's own bounds

No gate, no tier, no edit to the glossary ontology note or any other open note, no `for_operator` item.

Spend: 108,082 tokens at Part A's boundary (`seldon dispatch part-complete --part A`, wall 1,965 s), against the 0.25M estimate.
