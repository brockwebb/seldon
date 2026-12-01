# SEL-094: the design notes and addenda whose recorded prior-art verdict is FAIL (3) get a passing one

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** seldon SEL-089 (a dispatched session), Part A step 4: every note on seldon's main with no passing verdict was verified and recorded; these failed. Source: seldon `docs/evidence/sel089/verdicts.md` and `verify_checkpoint.jsonl` (each row names the ledger event).
**Governing:** AD-036 (R1: a note carries External and Internal prior art with receipts; R4: a note governs a task only with a passing verdict for its current bytes; R37: a note with no verdict is verified and the verdict recorded). No new decision.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.65M tokens. Basis: 3 note(s) at 0.55M each, the estimate of SEL-082 and critical-thinking-ai CTAI-040 for the same work on one note (`dispatch.verdict_work.spend_tokens`).
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** docs/design/, docs/evidence/sel094/, state/, governed/

Each is listed because a task that names one in its Governing line is refused by criterion c14 until it passes. 2 of the 3 fail because the file has no `## Prior art` section: c14 judges an addendum by its own path, and verify reads an addendum with its sibling addenda, not its base note, so the base's section does not count for it. Before starting a note, check that the dispatcher has not already filed verdict work for it (`prior_art_work_filed` events, AD-036-R38); skip one it has.

## Part A: AD-032 ADDENDUM 01, cc5_sleep_function_architecture_erratum_01_misattributed_authors, seldon_architectural_decisions_erratum_01_saga_doi

- `docs/design/AD-032_ADDENDUM_01_a_lesson_closes_by_a_validated_fix_of_its_cause_and_a_gate_only_where_required.md` (sha256 `75485a3dccbc`, FAIL event `64599d404b6045f485a8392e7577fa79`):
  - empty: `### External` carries no receipt (AD-036-R1)
- `docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors.md` (sha256 `35bfaa6db2e7`, FAIL event `408a00aae19f41609b67a2640a1f1500`):
  - missing: no `## Prior art` section (AD-036-R1)
- `docs/design/seldon_architectural_decisions_erratum_01_saga_doi.md` (sha256 `4e14fdfc71bc`, FAIL event `567eb39911a1477f8f06be88e515e6a3`):
  - missing: no `## Prior art` section (AD-036-R1)

For each note of this part:

1. Run `seldon prior-art verify <note>` and write its output to `docs/evidence/sel094/<label>_verify_before.txt`. If it PASSES unchanged (a receipt that could not run before may run now), the verdict is recorded: say so in the RESULT and go to the next note.
2. Read the note's `## Prior art` section (if any) and list each receipt the verify failed and each external item cited from memory.
3. Run the internal and library arms (`seldon prior-art search --internal`, `--library`), one query at a time, for the note's subject and for each item from step 2. Keep the receipts.
4. For each external item: if a held copy supports the sentence that cites it, cite the held passage with its receipt. If nothing held supports it, mark it "from recall, not held; not relied on" and list it in the RESULT with its title for a later fetch. Do not fetch; this task has no network.
5. Complete or refresh the External and Internal subsections AD-036-R1 asks for (`### External` and `### Internal` under `## Prior art`), with the receipts. A committed note or addendum is immutable (AD-036-R7): complete its section through a NEW addendum that the verify reads with it (`prior_art.addenda_of`: every `*_ADDENDUM_*` file with the same AD-/DN- id, or `<stem>_ADDENDUM_*` for a file with no id). The verify of an addendum reads its sibling addenda, so one new addendum per family whose section covers every listed member's subject completes them all; verify each member to show it. Internal receipts that cite only the note's own family read as self-citations (AD-036-R14): cite at least one item outside it. Change no ruling. If the searches turn up held work that contradicts a ruling, do not rewrite it; say so in the RESULT's first lines.
6. Run `seldon prior-art verify <note>` until it passes and write its output to `docs/evidence/sel094/<label>_verify.txt`. Commit the new addendum with the verdict ledger the verify appended to, in one commit, as the commit gate requires.

Acceptance:
- `check: test -d docs/evidence/sel094` passes.
- `check: python -m seldon prior-art verify --no-record docs/design/AD-032_ADDENDUM_01_a_lesson_closes_by_a_validated_fix_of_its_cause_and_a_gate_only_where_required.md` passes.
- `check: python -m seldon prior-art verify --no-record docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors.md` passes.
- `check: python -m seldon prior-art verify --no-record docs/design/seldon_architectural_decisions_erratum_01_saga_doi.md` passes.

## What not to do

- Do not waive a verdict. No external web search and no citation from memory.
- Do not edit a committed note or addendum, change a ruling, or delete a note; the prior art is completed through new addenda.

