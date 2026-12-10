# RESULT: SEL-168R, filing 7e62621f is answered: a branch that changes another registered task's spec is refused `foreign_spec_modified` at its own merge, and the Prior art advice names the addendum route

**Task:** SEL-168R (`6a3b2a0e`), re-filing SEL-168 (`40ce083c`). **Branch:** `worktree-breezy-baking-orbit`.
**Commits:** `1a0f1e5f` (code and tests), `ea50ed00` (prior-art verify record), `22ee2f19` (the AD-038 addendum),
`aa34117d` (the pending `seldon:AD-038-R48` amend record), then this RESULT.
**Addenda:** ADDENDUM 01 (the source-reading test replaced; see Resumed below). The first launch had none.

Recall used: seldon:AD-038-R48

- AD-038-R48 names the spec region the tool gate and the merge both hash. The new check uses the same predicate
  (`_split_spec`, with the legacy whole-file fallback), and the amendment is anchored there.
- SEL-152's ruling was read from `docs/evidence/filing_rulings_2026_12_05/rulings.md` (filing 1), which the task
  names. The SEL-158, SEL-130 and SEL-054 RESULTs, DIAG-007 and SQ-186 did not change the approach.

Spend: 152,535 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 1,046 s), against the
0.35M estimate.

## Part A: the editing branch is refused, and the advice says how to add a Prior art line

**The merge round** (`seldon/commands/dispatch_worktree.py`):
- `foreign_spec_block(driver, database, wt, tip, base, own_rel, writes)` is called in `_merge` right after the
  own-file `spec_modified` check and before any gate evidence is read. It returns None or
  `{reason, files, detail}`, and the round blocks on it.
- What it reads: every `.md` under `cc_tasks/` in the branch's own write set (fork to tip, read before the rebase as
  the protected-path check reads it), except the branch's own task file. `_registered_specs` looks them all up by
  `source_file` in one graph read per round.
- The predicate (`foreign_spec_modified`): a file is charged when (a) its spec region at the tip matches none of its
  registrations' hashes (for a legacy registration, the whole-file hash), and (b) its spec region at the tip differs
  from main's.
- Condition (b) is my addition, not in the task text. Without it, a branch that only appends Findings to a task
  whose spec main already changed would be blocked for main's edit. That is the same misattribution the filing
  reports. A file registered on the branch is not on main, so the hash alone decides for it (the Z case).
- A file every registration still matches is unchanged. A file with more than one registration is charged only when
  all of them disagree.
- `foreign_spec_modified` names each file (`merge.files`) and every task id registered on it (`merge.tasks`).
- A graph read that raises `Neo4jError` or `DriverError` blocks `foreign_spec_unread`, naming the unjudged files and
  the error. It never passes.
- A branch that writes no other task file never reads the graph.

**The advice** (`seldon/core/filing_look.py`, `seldon/commands/go.py`):
- `FL.ADD_LATER`: "Once the task is registered, never add the `**Prior art:**` line by editing its file (its merge
  refuses `foreign_spec_modified`/`spec_modified`, AD-038-R48): write it in an ADDENDUM file to the task
  (`<stem>_ADDENDUM_NN_<slug>.md`), or supersede the task and re-file it with the line."
- It is printed under registration's `Graphs:` hits and under `seldon go`'s Prior-art backlog task listing. The
  module docstring has a paragraph on the same rule.
- `says_why_with_addenda` reads the task and its `<stem>_ADDENDUM*.md` files (`dispatch.addenda_for`). `unanswered`
  uses it, so a `**Prior art:**` line in an addendum clears the listing. Addenda may carry this line: it is not a
  candidacy header (AD-038-R24).

**AD-038:** `docs/design/AD-038_ADDENDUM_sel168r_a_branch_that_changes_a_registered_tasks_spec_is_refused_at_its_own_merge.md`.
- It holds amendments sel168r.1 (the merge check) and sel168r.2 (the advice) to AD-038-R48, and the two declined
  items with their reasons and the reopen condition, copied from the ruling.
- `seldon prior-art verify` passed on the AD-038 family with this addendum in it (event `6d43191c`, record commit
  `ea50ed00`). All four of its internal receipts passed.
- The amend record is pending: `docs/decisions/register/pending/00001_1b1133702d7dc53e_seldon-ad-038-r48_amend.yaml`,
  `decided_by: cc:6a3b2a0e`. The merge numbers it.

**Tests:** `tests/test_sel164_foreign_spec_modified.py`, 16 tests. All 16 pass (79.6 s).
- Real `dispatch once` passes are planted in a scratch project with the stub `claude`:
  - X's branch changes registered Y's `**Touches:**` header, a body step, or adds a `**Prior art:**` line. All
    three block `foreign_spec_modified` with `files == [Y's file]` and `tasks == [Y's id]`, and the edit is not
    on main.
  - A branch writes registered Z (absent from main) with an edited spec: blocked.
  - A branch that appends below Y's `## Findings`, writes Y's RESULT, adds an ADDENDUM for Y and writes an
    unregistered `cc_tasks/` file: merged.
- Run directly through `foreign_spec_block`, the function `_merge` calls, against planted repositories and the test
  graph:
  - Z registered in one branch commit and edited in the next: blocked. Before the edit: passes.
  - A legacy whole-file registration whose file is back at its registered bytes: passes. With a finding appended
    (legacy files are whole-file immutable): blocked.
  - An edit main already carries, with the branch only appending a finding: passes.
  - The branch's own file is left to `spec_modified`.
  - A graph that raises `ServiceUnavailable`: `foreign_spec_unread`.
  - A branch with no other task file never opens a session.
  - The check sits after `spec_modified` and before `gate_evidence(` in `_merge`.
- Advice: an addendum's `**Prior art:**` line clears `unanswered`, and so does the line in the task. `render` and
  `seldon go`'s section carry `ADD_LATER`.
- Red first: the tests were run against a `git archive` copy of the pre-change HEAD (`be759b91`), with `PYTHONPATH`
  pointing at that copy so the supervisor ran the old code. Result: 14 failed and 2 passed. The two that passed are
  the negative controls (the merging branch, and a Prior art line in the task itself).
- Neighbouring tests run: `test_sel130_a_citing_task_is_not_held_for_a_notes_verdict.py`,
  `test_sel065_seven_filings.py`, `test_go.py`, `test_sel201_the_graph_arm_is_not_called_library.py` and
  `test_sel066_part_a_filing_governed_commits_and_protected_paths.py`: 144 passed. The full suite was not run in this
  session (doctrine: the merge gate selects it).

**Acceptance:**
- `check: pytest tests/test_sel164_foreign_spec_modified.py -q`: passed (16).
- `check: grep -q foreign_spec_modified seldon/commands/dispatch_worktree.py`: passed.

## What NOT to do, kept

- No spec hash was re-recorded or changed, and no command was added that does that (item 1 declined).
- `Exclusive`, `Touches` and `Prior art` stay inside the hashed region (item 2 declined).
- No registered task file's spec region was edited on this branch.
- No `for_operator` item was written.

## Limits and observations

- A branch that deletes a registered task file is not charged. The own-file check does not read a missing file
  either, and the addendum says so (section 5). Renumbering moves task files, so charging a deletion would need a
  rename-aware reading. Not built here.
- The check reads the write set measured before the rebase, and the tip and main after it. If main changes a file
  under the pass lease, the round re-rebases over it without re-running this check. Only housekeeping-only moves get
  that far: the `merge=union` files and `shared_paths`. A project whose `shared_paths` named task specs would
  bypass the check there.
- Registrations whose `file_hash` is null are ignored. They have nothing to compare against, as in `_spec_modified`.
- The own-file `spec_modified` check is unchanged, and it still charges the merging task for an edit to its spec
  that someone else made on main. Under this change, that someone else's branch is refused first, so the case should
  stop arising for edits made through a merge. A direct commit to main by a person is still charged to the victim.

## Resumed (ADDENDUM 01)

The first launch's merge was refused `regate_red` (gate run `10d676a4`, whole suite): one red, this branch's own.
`tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py::test_every_test_file_that_reads_source_as_text_is_a_declared_source_reader`
named `tests/test_sel164_foreign_spec_modified.py`, because `test_the_check_sits_beside_the_own_file_check_in_the_merge_round`
read `_merge` with `inspect.getsource` and asserted the order of three calls in its text.

- Resumed on a fresh worktree (`worktree-jazzy-percolating-lamport`): `main..worktree-breezy-baking-orbit` (head
  `e9b3136d`) was cherry-picked, so the commit hashes in the header above are the first launch's; on this branch they
  are `a6a557f6` (code and tests), `a6583811` (verify record), `18d6a148` (addendum), `d9979b87` (amend record),
  `2906ffa6` (RESULT). Nothing was redone.
- The source-reading test is replaced by two that run real `dispatch once` passes:
  - `test_a_branch_that_changes_its_own_spec_and_another_tasks_is_refused_for_its_own_first`: X edits its own spec
    and Y's; refused `spec_modified` on X's file (the own-file check comes first).
  - `test_a_branch_refused_for_another_tasks_spec_never_reaches_the_gate_evidence_step`: the project's gate is
    `false` and the stub session leaves no evidence, so reaching the evidence step would end `regate_red` with a
    `gate_run` recorded. The round ends `foreign_spec_modified`, no `gate`/`evidence_gate` in the merge record, and
    no `gate_run` event.
- `seldon.yaml` is not edited.
- `pytest tests/test_sel164_foreign_spec_modified.py -q`: 17 passed (85.1 s).
- `pytest tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py -k source_reader -q`: 3 passed.

## For factory

**Nothing to build:** your coordinator already supersedes and re-files to change a registered task, and seldon now refuses any other route at the editing branch's own merge.

What landed in seldon (AD-038 addendum sel168r, amendments sel168r.1 and sel168r.2 to AD-038-R48):
1. A merge round refuses any branch that changes the spec region of another registered task's file (headers or
   body, including a `**Prior art:**` line added after registration, and a task registered and then edited on the
   same branch). The reason code is `foreign_spec_modified`, and the block names the file (`merge.files`) and the
   task ids (`merge.tasks`). A graph that cannot be read blocks `foreign_spec_unread`. Appending below `## Findings`,
   a RESULT, an ADDENDUM file and unregistered `cc_tasks/` files still merge.
2. Registration's `Graphs:` block and `seldon go`'s Prior-art backlog now say to give a late `**Prior art:**` line in
   an ADDENDUM file to the task, or by supersede and re-file, and never by editing the registered file. An addendum
   carrying the line clears the listing.
3. Items 1 (re-record a spec hash) and 2 (move Exclusive/Touches out of the hashed region) are declined as SEL-152
   ruled. They reopen only on a measured case where supersede and re-file costs more than the edit it replaces.

Your class `merge_blocked:spec_modified` should stop recurring for edits made by another branch. A new block now
reads `foreign_spec_modified` on the branch that made the edit.
