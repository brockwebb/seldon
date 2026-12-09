# AD-038 ADDENDUM (SEL-168R): a branch that changes a registered task's spec is refused at its own merge

**Date:** 2026-12-09. **Status:** Accepted. Implemented by SEL-168R
(`cc_tasks/2026-12-09_SEL-168R_filing_7e62621f_is_answered_a_branch_that_changes_a_registered_tasks_spec_is_refused_at_its_own_merge.md`,
task `6a3b2a0e`), which re-files SEL-168 (`40ce083c`) with its Touches narrowed to this file. The operator may override
it afterwards.
**Answers:** factory filing `7e62621f`
(`cc_tasks/2026-12-03_filing_from_factory_a_registered_tasks_exclusive_and_touches_can_be_changed_only_by_editing_its_spec.md`,
with its ADDENDUM 01 and 02), as ruled in `docs/evidence/filing_rulings_2026_12_05/rulings.md`, filing 1 (SEL-152).
**Amends:** AD-038-R48 (ADDENDUM 18: the session's own spec is refused at the tool). ADDENDUM 18 is committed and so
immutable (AD-036-R7); this addendum is named by its task, not numbered, so the file the task writes is the one its
Touches names. **Reads, does not amend:** AD-037 (Exclusive and Touches, the agreed write set); AD-036-R47 (SEL-130:
the `**Prior art:**` line).
**Code:** `seldon/commands/dispatch_worktree.py` (`foreign_spec_block`, `foreign_spec_modified`, `_registered_specs`,
`FOREIGN_SPEC_MODIFIED`, `FOREIGN_SPEC_UNREAD`, the call in `_merge` beside `spec_modified`);
`seldon/core/filing_look.py` (`ADD_LATER`, `says_why_with_addenda`, `unanswered`); `seldon/commands/go.py` (the
Prior-art backlog's task listing).
**Tests:** `tests/test_sel164_foreign_spec_modified.py` (16), red first: 14 failed on the code before the change (the
two that passed are the negative controls).

## 1. Evidence

Eleven merges were refused `spec_modified` on a task file the blocked branch never touched (factory's class lookup,
the filing's ADDENDUM 02). Another branch, or the task's own filer, had changed the spec on main after registration.
The filing records three: DIAG-007, whose headers a coordinator changed; SQ-186, whose body its filer changed, refused
at 6,382 s of work; REVIEW-011-F1, which gained a `**Prior art:**` line its filer added on seldon's own advice
(AD-036-R47's registration text and `seldon go`'s listing), refused at 7,091 s. The editing branch merged each time:
its `dispatch_finished` listed the file in `undeclared_writes`, an audit that refuses nothing.

## 2. Prior art

### Internal

- The merge round already refuses the merging task's own spec edit (`_spec_modified`, the `spec_modified` reason) and a
  coordination lane's write outside its declared set (SEL-054). This ruling applies the first predicate, at the same
  point in the round, to every other registered task file the branch writes.
  - internal receipt: query "spec_modified" | repo seldon@be759b91f9ddf0862f4f6f6c3a30dfeab7f43a5d | hits docs/decisions/register/00433_seldon-ad-038-r48_accept.yaml:1, handoffs/2026-10-30_desktop_sq11_work_order_addendum_01_merge_gate_hand_dispatch_register_race.md:19, docs/design/AD-038_ADDENDUM_18_a_launch_premise_waits_a_sessions_own_spec_is_refused_at_the_tool_and_paths_no_branch_may_change.md:43, docs/design/AD-038_ADDENDUM_18_a_launch_premise_waits_a_sessions_own_spec_is_refused_at_the_tool_and_paths_no_branch_may_change.md:19, docs/design/AD-038_ADDENDUM_18_a_launch_premise_waits_a_sessions_own_spec_is_refused_at_the_tool_and_paths_no_branch_may_change.md:69, docs/decisions/REGISTER.md:9
- Factory's DN-006 counts `merge_blocked:spec_modified` as a recurring failure class, the lookup that found the eleven.
  - internal receipt: query "spec_modified" | repo factory@19853cfcda2ca7e55c570bc988975d0b642cb834 | hits docs/design/2026-11-27_DN-006_the_factory_learns_from_its_own_record_recurring_failures_become_rules_and_estimates_come_from_actuals.md:117, docs/design/2026-11-27_DN-006_the_factory_learns_from_its_own_record_recurring_failures_become_rules_and_estimates_come_from_actuals.md:19, CLAUDE.md:217
- Factory's DN-012 reads `undeclared_writes` as the measured write set its parallel plan is judged against; that is
  why Touches and Exclusive stay inside the agreement (item 2, declined below).
  - internal receipt: query "undeclared_writes" | repo factory@19853cfcda2ca7e55c570bc988975d0b642cb834 | hits docs/design/2026-12-01_DN-012_what_runs_in_parallel_and_what_in_series_is_decided_from_a_dependency_and_blast_radius_graph.md:136
- The protected-path refusal (SEL-066) is the same shape: the branch's own writes (fork to tip) are read before
  anything merges, so a change main made is never charged to it.
  - internal receipt: query "protected_paths" | repo seldon@be759b91f9ddf0862f4f6f6c3a30dfeab7f43a5d | hits docs/decisions/register/00434_seldon-ad-038-r49_accept.yaml:1, docs/design/AD-038_ADDENDUM_18_a_launch_premise_waits_a_sessions_own_spec_is_refused_at_the_tool_and_paths_no_branch_may_change.md:69, docs/decisions/REGISTER.md:9

### External

Cited from memory (this task's Network line is `none`).

- **Server-side protected paths (`githooks(5)`, `pre-receive`; GitLab push rules and protected files):** the
  repository refuses the push that changes a protected path, at that push, naming it, rather than leaving a later
  reader of the path to discover the change. Adopted: the refusal is at the editing branch's own merge, by name.
- **Fail fast** (Shore, "Fail Fast", *IEEE Software* 21(5), 2004): a condition is reported where it is first known.
  The editing branch's merge is the first point where the write set and the registered hashes meet.

## 3. Ruling

AD-038-R48 is amended (record `seldon:AD-038-R48`, an amend event). <a id="AD-038-R48-SEL-168R"></a>Amendment
sel168r.1: the merge round, beside its own-file `spec_modified` check and before any gate evidence is read, reads every
`.md` file under `cc_tasks/` that the branch wrote (fork to tip), other than its own task file, and looks each up by
source file among the registered tasks, once for the round. A file whose spec region at the tip matches none of its
registrations' hashes (a legacy registration: its whole-file hash), and whose spec region differs from main's, blocks
the round as `foreign_spec_modified`, naming each such file and every task registered on it. This covers headers and
body alike, and a task registered on the same branch and edited in a later commit (main has no copy, so the hash
alone decides). A branch that appends below a task's `## Findings` heading, writes its RESULT, adds an ADDENDUM file
for it, or writes a `cc_tasks/` file no registration names, merges as before. A spec edit main already carries is not
charged to a branch whose own change to the file leaves the spec as main has it. A graph that cannot be read blocks
the round as `foreign_spec_unread`, naming the files it could not judge and the driver's error; it never passes.

<a id="AD-038-R48-SEL-168R-2"></a>Amendment sel168r.2: wherever seldon asks for a `**Prior art:**` line (registration's
`Graphs:` block and `seldon go`'s Prior-art backlog listing), it also says how to give it once the task is registered:
in an ADDENDUM file to the task, or by supersede and re-file, never by editing the registered file. The listing reads
the task and its `<stem>_ADDENDUM*.md` files, so the addendum route clears it.

## 4. Declined (filing items 1 and 2), as ruled

- **Item 1, a command that re-records a spec hash.** Declined. The recorded amend path already exists: supersede and
  re-file (`seldon task supersede`), which factory's coordinator procedure already uses. Nothing here re-records or
  changes a registered hash.
- **Item 2, moving Exclusive and Touches outside the hashed region.** Declined. Touches and Exclusive are the agreed
  write set: the merge reads Touches as the declaration that `undeclared_writes` is judged against, so they are part
  of the agreement and are not outside it.
- **What would reopen them:** a measured case where supersede and re-file costs more than the edit it replaces, for
  example a scheduling change needed on a task already `in_progress`.

## 5. What it does not change

- The own-file `spec_modified` check and its tool-time refusal (AD-038-R48 as built by SEL-065).
- A file a branch deletes is not read as a spec edit, as the own-file check does not read one.
- `undeclared_writes` stays an audit for every other file.
