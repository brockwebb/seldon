# SEL-168R: filing 7e62621f is answered: a branch that changes any registered task's spec is refused at its own merge, by name, and the Prior art advice never invites the edit

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-09. **Authored by:** factory coordinator, check-in OODA-344, re-filing SEL-168 (`40ce083c`, authored 2026-12-06 by SEL-152, seldon's rulings on ten waiting filings, ruling on filing `7e62621f` with its ADDENDUM 01 and 02) with its Touches narrowed from the whole directory `docs/design/` to the one addendum file it writes. The registered header cannot be edited (AD-038-R48; factory OODA-217, FAC-215), so the work is re-filed and SEL-168 is superseded by this task. Nothing else in the work is changed.
**Answers:** seldon:2026-12-03_filing_from_factory_a_registered_tasks_exclusive_and_touches_can_be_changed_only_by_editing_its_spec
**Filing answered:** `7e62621f`, `cc_tasks/2026-12-03_filing_from_factory_a_registered_tasks_exclusive_and_touches_can_be_changed_only_by_editing_its_spec.md` (and ADDENDUM 01, ADDENDUM 02).
**Governing:** AD-038-R48 (the merge refuses `spec_modified`); AD-037 (Exclusive and Touches); AD-036-R47 (SEL-130: the `**Prior art:**` line). The ruling is in `docs/evidence/filing_rulings_2026_12_05/rulings.md`, filing 1. It adopts the filing's item 3, widened by ADDENDUM 01 and 02 to every registered task's spec region, body and headers, the registering branch included. It declines items 1 and 2: Touches and Exclusive are the agreed write set that `undeclared_writes` is judged against, and supersede and re-file is the recorded amend path.
**Prior art:** the merge round already refuses a branch's own spec edit (`_spec_modified`, `seldon/commands/dispatch_worktree.py:2049`) and a lane's write outside its declared set (`MERGE_LANE_WROTE_OUTSIDE`, SEL-054). This task applies the same refusal at the same point to every registered file the branch writes. Version control's protected-path pre-receive checks are the general form: refuse the push that changes a protected path, not a later reader of it.
**Failure class:** kind:merge_blocked:spec_modified | seen before: 11 (factory class lookup, ADDENDUM 02; seldon DIAG-007, squiddy SQ-186, squiddy REVIEW-011-F1 recorded in the filing) | cause: an edit to a registered task's spec region on any branch merges unrefused, and only that task's own merge, hours later and after its session has spent, compares the hash (record: seldon/commands/dispatch_worktree.py:2236) | change: removes the cause
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.35M tokens. Basis: fourteen SEL RESULTs of 2026-12-04 and 05 (SEL-130 to SEL-158) record 75k to 306k actual at their last Part boundary; the build reference class (377 tasks) has median 226k and 80th percentile 351k. This is one merge-round check beside an existing one, one listing text, and a test planted in temporary repositories.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/go.py, seldon/core/filing_look.py, tests/test_sel164_foreign_spec_modified.py, docs/design/AD-038_ADDENDUM_sel168r_a_branch_that_changes_a_registered_tasks_spec_is_refused_at_its_own_merge.md

## Why

Eleven merges were refused `spec_modified` on a task file the blocked branch never touched. Another lane, or the
task's own filer, had edited the spec on main after registration. Three of them are recorded in the filing:
- DIAG-007, whose headers were changed by a coordinator;
- SQ-186, whose body was changed by its filer, at 6,382 s of work;
- REVIEW-011-F1, which gained a `**Prior art:**` line its filer added on seldon's own advice, at 7,091 s.

Nothing refused the editing branch. Its `dispatch_finished` lists the file in `undeclared_writes` and merges.

## Part A: the editing branch is refused, and the advice says how to add a Prior art line

1. Write the test first (`tests/test_sel164_foreign_spec_modified.py`) and see it fail.
   - Plant a temporary project with two registered tasks, X and Y. Plant a branch for X that changes Y's spec region.
     Cover three edits: one to a header (`**Touches:**`), one to a body step, and one that adds a `**Prior art:**`
     line. Assert that X's merge round is blocked `foreign_spec_modified` and that the block names Y's file and Y's
     task id.
   - Plant a branch that registers task Z and then edits Z's spec in a later commit. Assert the same block.
   - Plant the cases that must still merge:
     - a branch that appends below Y's `## Findings` heading;
     - a branch that writes Y's RESULT;
     - a branch that adds an ADDENDUM file for Y;
     - a branch that writes a `cc_tasks/` file no registration names;
     - a legacy whole-file-hash registration whose file is unchanged.
2. In `_merge`, beside the own-file `_spec_modified` check, run the same predicate for every `cc_tasks/*.md` in the
   branch's write set whose registered artifact is found by its source file. Return `blocked("foreign_spec_modified",
   [files], tasks=[ids])`.
   - Read the registrations once per round.
   - A graph that cannot be read blocks with its reason. It does not pass.
3. `seldon go`'s Prior-art backlog line (`seldon/commands/go.py`, the "filed against library hits" line) and
   `filing_look`'s module text say how to give the reason without breaking the merge: in an ADDENDUM file to the task,
   or by supersede and re-file, never by editing the registered file.
   - Make `filing_look`'s reader of the `**Prior art:**` line also read the task's addenda, so the addendum route
     clears the listing. Test both.
4. Record the rule as an amendment anchored at AD-038-R48 in the new addendum `docs/design/AD-038_ADDENDUM_sel168r_a_branch_that_changes_a_registered_tasks_spec_is_refused_at_its_own_merge.md` (named by its task, as SEL-204's `docs/design/AD-037_ADDENDUM_sel204_the_part_reading.md` is, so the file written is the one Touches names). It names this filing and
   the two declined items with their reasons, copied from the ruling. Verify it with `seldon prior-art verify` before
   it is committed.

Acceptance:
- `check: pytest tests/test_sel164_foreign_spec_modified.py -q` passes.
- `check: grep -q foreign_spec_modified seldon/commands/dispatch_worktree.py` passes.

## What NOT to do

- Do not re-record or change any registered spec hash, and do not add a command that does (item 1 is declined).
- Do not move `Exclusive`, `Touches` or `Prior art` outside the hashed region (item 2 is declined).
- Do not edit any registered task file's spec region in this branch. The new check will refuse it.
- Write no `for_operator` item.
