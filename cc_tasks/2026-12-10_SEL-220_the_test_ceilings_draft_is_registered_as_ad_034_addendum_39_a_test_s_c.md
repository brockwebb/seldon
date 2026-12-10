# SEL-220: the test-ceilings draft is registered as AD-034 ADDENDUM 39: a test's ceiling in seconds is not computed from the gate record, and each bound is treated by its kind

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-10. **Authored by:** factory coordinator, check-in OODA-370 (change 2: SEL-215 finished with no open successor). SEL-215's RESULT, "What happens next": "For the coordinator: register or decline `decision_draft.md` as an AD-034 addendum (next free number 39)." The coordinator registers it: the hypothesis it answers was refuted on the record (1 of 3 kind-A reds inside `2 x max` of earlier greens, under the half the task set as refutation), and the held paper agrees (Berndt 2024's own team shipped a static bound). Nothing in it asks a value input of the operator; he overrides afterwards (F-028 item 1).
**Governing:** AD-033 (the decision register: one write path); AD-034 ADDENDUM 23 section 4 (test waits wait for their own records and tasks), which this answers for test waits; SEL-215's RESULT and `docs/evidence/test_ceilings/`.
**Prior art:** held: Berndt 2024 and the second paper SEL-215 read (`docs/evidence/test_ceilings/read.md`); internal: SEL-079 A3, SEL-154, DIAG-006, SEL-183 and AD-041, as the draft names them.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own test suite).
**Model:** primary
**Spend:** est. 0.15M tokens. Basis: one draft made a design document with its status changed, its rules registered through the register's one write path, and `seldon decision check`; no code, no test run beyond the register's.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/design/AD-034_ADDENDUM_39_a_tests_ceiling_in_seconds_is_not_computed_from_the_gate_record.md, docs/evidence/test_ceilings/decision_draft.md

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.**

## Part A: register the draft

1. Read `docs/evidence/test_ceilings/decision_draft.md` and SEL-215's RESULT in full. If AD-034 ADDENDUM 39 is taken by the time this launches, stop before writing, and say in the RESULT's first line which record took it; the next check-in files the re-numbered task.
2. Write the addendum as `docs/design/AD-034_ADDENDUM_39_a_tests_ceiling_in_seconds_is_not_computed_from_the_gate_record.md` from the draft, word for word except: the status line reads accepted, with this task as its author and SEL-215 as its evidence; the "DRAFT" and "unnumbered" words are removed. Leave the draft where it is, with one first line added naming the registered file.
3. Register its rules through the register's one write path (`seldon decision accept --from <the addendum file>`, or the verb `seldon decision --help` shows for a numbered addendum to an existing record, as AD-034 ADDENDUM 38 was registered), then run `seldon decision check` and fix any finding it names in the new record.
4. Commit, then `seldon dispatch part-complete --part A`; the RESULT is the last commit, and its first line names the addendum's number and the register records it wrote.

Acceptance:
- `check: test -f docs/design/AD-034_ADDENDUM_39_a_tests_ceiling_in_seconds_is_not_computed_from_the_gate_record.md` passes.

## What NOT to do

- Do not change any test, ceiling or code; the addendum decides that none is computed, and the per-test fixes are their own tasks (the SEL-175 filing from factory of 2026-12-09; SEL-214).
- Do not edit AD-034 ADDENDUM 23; this addendum reads it and answers its section 4 for test waits.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: the number, the file, the register records, and `seldon decision check`'s output.
