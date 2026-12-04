# SEL-138: filing 2af9ceb5 is answered: a second open task naming the same kept branch or the same superseded task is refused by name at registration

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-267 (the coordinator's check-in), answering filing `2af9ceb5`, which had waited 48.2 h with no answering task.
**Answers:** seldon:2026-12-02_filing_from_factory_one_piece_of_work_is_filed_twice_because_filing_does_not_look_for_an_open_task_naming_the_same_branch
**Filing answered:** `2af9ceb5`, `cc_tasks/2026-12-02_filing_from_factory_one_piece_of_work_is_filed_twice_because_filing_does_not_look_for_an_open_task_naming_the_same_branch.md`. Its other half (a number held twice) is a separate filing and is not touched here. SEL-133 (`plan_item_taken`) refuses a second task for one plan item; this task is the same refusal keyed on a kept branch and a superseded task, which carry no plan header (SEL-090 and SEL-091 had none).
**Governing:** AD-038-R13 (`number_taken`, the model for a refusal by name at registration); AD-038-R48 (a registered header is not edited in place); AD-036-R16 and R17 (an answer files its own return).
**Prior art:** idempotency keys (one request key, one effect: Stripe's API and the IETF httpapi draft `Idempotency-Key` header; Airflow's task instance key and Spark's task attempt id), as the filing names; factory's own after-the-fact detector of the same pair, `duplicate_replay` in factory `scripts/silent_intervals.py` (FAC-163: two open tasks naming one kept branch, neither of which is the branch's own task), which this moves from detection to refusal at the point of filing.
**Failure class:** 2af9ceb5 | seen before: first (no class holds it; factory's `duplicate_replay` count is the occurrence record: SEL-090 + SEL-091, HB-261 + HB-262, FAC-180 + FAC-181) | cause: registration keys a task by number and file only, so nothing compares the kept branch or superseded task a new file names with the open tasks that already name it (record: cc_tasks/2026-12-02_filing_from_factory_one_piece_of_work_is_filed_twice_because_filing_does_not_look_for_an_open_task_naming_the_same_branch.md, "What factory saw") | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: one registration check with its test beside `number_taken` (the SEL-126 build class: actual median 226k, 80th percentile 351k) plus a short decision paragraph and the full seldon suite.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/filing.py, tests/test_one_piece_of_work_filed_once.py, docs/evidence/one_piece_of_work/

Read first: the filing in full; `seldon/core/filing.py` (where `number_taken` is refused at registration, and
SEL-133's check beside it if SEL-133 has merged: build this one the same way and share its holder rule); factory's
`scripts/silent_intervals.py` `repo_file_kinds` (the `duplicate_replay` block and its `BRANCH_RE`), read in factory's
primary checkout. Glob and read every sibling `*SEL-138*ADDENDUM*.md`. Name the file that holds the check if it is
not `filing.py`, and say so in the RESULT.

## Part A: a second task for one kept branch or one superseded task is refused by name

1. Write the test first (`tests/test_one_piece_of_work_filed_once.py`) and see it fail: registering a task whose text
   names a kept branch (`worktree-<name>`) of another task, when an open (not completed, superseded or withdrawn)
   registered task in the same repository other than the branch's own task already names that branch, is refused
   with a code `work_taken` naming the other task's number and id and the branch; the same for a task that declares
   it supersedes or replays a task id that another open task already declares; a task naming a branch only its own
   task holds registers; a holder that is superseded, withdrawn or completed does not refuse; an addendum or a RESULT
   is never read as a holder; a task naming no kept branch and superseding nothing is unchanged.
2. Build the check beside `number_taken`. Where the new task's text names the earlier holder by its number or id (an
   intended second step, such as SEL-091 ADDENDUM 01's narrowing), it registers, so a deliberate split stays
   possible by naming the other task.
3. The filing's second question (a supersede by the same session in the same run withdraws the first): decide it in
   `docs/evidence/one_piece_of_work/decision.md`, one paragraph: built here if it is the `supersede` path's few lines,
   else planned with a task id or declined with a reason. Its third question is answered by the prior art above;
   say so in the same file.

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/test_one_piece_of_work_filed_once.py tests/test_numbering.py -q -p no:cacheprovider` passes.
- `check: test -f docs/evidence/one_piece_of_work/decision.md` passes.

## For factory

The RESULT has a `## For factory` section with a body (an answering session cannot stop without it, SEL-124): what
code `work_taken` refuses, so factory's check-in and `duplicate_replay` count read it, and whether factory's age watch
keeps `duplicate_replay` as a backstop. If nothing, its first line is `**Nothing to build:** <reason>`.

## What NOT to do

- Do not edit any registered task's header in place (its merge blocks `spec_modified`, AD-038-R48).
- Do not write any factory file; factory's side is the return.
- Do not touch the numbers-held-twice half; it is another filing's.
- Nothing is asked of the operator; write no `for_operator` item.
