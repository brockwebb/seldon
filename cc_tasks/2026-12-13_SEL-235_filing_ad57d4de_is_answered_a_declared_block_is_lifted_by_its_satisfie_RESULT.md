# RESULT: SEL-235, filing ad57d4de is answered. (1) Yes: a declared block is lifted by its satisfied waits only when its reason is the waits themselves, meaning it opens "waits on" and names only waited tasks. (2) To hold a task whose waits are satisfied, block it with a reason in any other words. That hold stays until `seldon task update --state accepted` or `seldon dispatch redrive` lifts it, and to hold until another graph's task lands, record that task with `seldon task wait-on`.

**Date:** 2026-12-13. **Task:** `cc_tasks/2026-12-13_SEL-235_filing_ad57d4de_is_answered_a_declared_block_is_lifted_by_its_satisfie.md`
(task `ee4dcbb7`). Addenda globbed: none exist.
**Recall used:** none
The hits were the task's own citations: AD-038-R2, R7 to R9, SEL-008, SEL-170 and DN-003. The SEL-233 RESULT was used
for the RESULT's format only. None of them changed the approach.
**Spend:** 149,529 tokens at `part_complete` Part A (est. 0.5M), wall 654.3 s.
**Commit:** `e6ccea26` (code, test, evidence, addendum, two pending register records).
**Document line:** none, seldon's design addendum is the document

**Failure class:** waits_on_satisfied | seen before: first | cause: `lift_satisfied_waits` selected every blocked task with cross-project waits and no `dispatcher:` claim. It redrove each one once its waits were met and never read `block_reason`, as AD-038-R9 itself said to. So four holds a coordinator declared were lifted as `waits_on_satisfied`: factory `1a782d07` and `b0a7c133`, and seldon `2c1bbd23` twice, from 2026-12-06 to 2026-12-08. Two of those were placed on the operator's word (record: seldon docs/evidence/declared_hold_lift/before.md; factory event `dispatch_redrive` of `b0a7c133` at 2026-12-08T22:56:54Z) | change: removes the cause | sfv: unclassed

## What was done

1. **The record (`docs/evidence/declared_hold_lift/before.md`).** I read all 22 event stores under the operator's
   GitHub directory, in both placements. **The filing's four rows are confirmed exactly.** The record adds three
   things the filing did not give:
   - each task's waits at its lift;
   - each block was a Desktop block from `proposed` or `accepted`;
   - FAC-326's SEL-170 wait was added after its lift, by OODA-347 at 2026-12-09T11:45Z.

   hazbrief-mcp's and seldon's other text matches are AD-038-R9's own imported text, not lifts. There is no lift
   after 2026-12-08. Today no blocked task with cross-project waits exists in any of six graphs, so this change moves
   no current task when it lands.
2. **The rule.** It is `docs/design/AD-038_ADDENDUM_27_a_declared_block_is_lifted_by_its_waits_only_when_it_is_for_them.md`,
   which adds AD-038-R55 and amends R9's lift case.
   - **It follows the recommendation, except in one place.** `wait-on` writes no block, so it cannot be the writer of
     a "wait block". The only grammar is the reason's opening "waits on".
   - **How a block written before this rule is read (step 2's last question).** The reason is the only record. The
     reading fails closed, so the four rows would all have stayed as holds: three do not open "waits on", and
     FAC-326's does not either and names SEL-170, which was not a wait. A block with no reason is a hold.
   - **How a reason names its tasks.** A waited task's number is the first one in its name and the first one in its
     description. A task can also be named by an artifact id or a prefix of 8 or more hex digits.
   - **Prior art.** It follows Kubernetes `spec.suspend`, Argo `suspend` and Jira "On Hold". The internal precedent
     is the dispatcher's own machine-read `dispatcher: ` reason prefix.
   - **Prior-art verify passed** (governed ledger event `1e5d8c4eb844472585f53a124c7fda3c`).
   - **Register records:**
     - `docs/decisions/register/pending/00001_f249dc50de1abe6f_seldon-ad-038-r55_accept.yaml`
     - `docs/decisions/register/pending/00002_ab671df07d6cd601_seldon-ad-038-r9_amend.yaml`

     Both are `--decided-by cc:ee4dcbb7`, and `seldon decision check` reports `register: clean`. `REGISTER.md` is
     rendered when the merge numbers the pending records, as every recent merge has done (`8fea3999`), so it is not
     edited on this branch.
3. **Test first.** The new test file is `tests/test_a_declared_hold_is_not_lifted_by_its_waits.py`, with 21 tests.
   - 14 unit tests read a reason. They include the four recorded reasons verbatim, and "waits on" forms that name a
     task that is not a wait, name no task, or carry a decision label.
   - 4 Neo4j tests cover the task's cases: (a) the operator's hold stays and is recorded once; FAC-326's shape stays;
     (b) a block written for the wait is still lifted; (c) a dispatcher-claimed block keeps R2's rule and gets no
     record.
   - **Red on main's code:** `docs/evidence/declared_hold_lift/red.txt`. Main lifted both holds. The other 19 tests
     failed only on the new names.
4. **The change, in `seldon/core/redrive.py`.**
   - `block_for_waits` reads a reason against the targets' names and ids.
   - `lift_satisfied_waits` now also reads `block_reason`. It does a second `read_targets` of the met targets only, to
     get their names, and redrives only blocks that `block_for_waits` accepts.
   - For any other block it writes `dispatch_hold_kept` once per block. The record carries the reason, the waits, why
     the hold stays and the command that clears it.
   - The module docstring is updated.
   - **Outside the declared Touches:** the `seldon task wait-on` help text in `seldon/commands/task.py`. It said every
     declared block is lifted, and a coordinator reads that text to learn the sanctioned way to hold a task.

## Acceptance

- `/opt/anaconda3/bin/python -m pytest tests/test_a_declared_hold_is_not_lifted_by_its_waits.py tests/test_sel008_cross_project_waits_and_block_reason.py -q`
  (with `.env` loaded through python-dotenv): **59 passed**.
- `test -s docs/evidence/declared_hold_lift/before.md`: passes.

## For factory

**Title:** seldon answered filing ad57d4de: a declared hold stays until a hand lifts it, and a block that is a wait opens "waits on"
**Spend:** est. 0.1M tokens. Basis: read one design addendum and record one fact; nothing is built.
**Network:** none
**Parts:** A 1.0.

1. Read seldon's `docs/design/AD-038_ADDENDUM_27_a_declared_block_is_lifted_by_its_waits_only_when_it_is_for_them.md`,
   sections 3 and 4 (AD-038-R55). It answers factory's filing `ad57d4de` (OODA-347).
2. Record in factory's coordinator facts, where the coordinator's hold practice is kept (F-026's home), how to write
   each kind of block. A hold for any reason other than a cross-project wait, such as the operator's word or a fault
   under diagnosis, gets a reason that does NOT open "waits on". It stays until `seldon task update <id> --state
   accepted` or `seldon dispatch redrive <id>`. A hold until another graph's task lands gets two things:
   `seldon task wait-on <id> <project>:<prefix>`, and optionally a block "waits on <that task>", which the
   dispatcher lifts when it lands. A hold the dispatcher leaves in place with all its waits met is recorded once as
   `dispatch_hold_kept` in the event store of the repository that holds it.
3. The OODA-347 wait on `b0a7c133` (FAC-326 waits on seldon SEL-170, `6916f159`) is still right and needs no change.
4. Write the RESULT: the fact's path and the commit that recorded it.

## Open

- After the merge, factory's coordinator should know the grammar: a block that is a wait opens "waits on <task>", and
  anything else is a hold. This RESULT is the answer to its filing, and the dispatcher returns it at merge.
- I did not run the full suite, by the standing rule. The merge gate selects the tests for this change.
