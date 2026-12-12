# RESULT: SEL-233, filing b155487f is answered: an earlier launch's Part counts as landed when every commit of its branch has its patch on main

**The prediction held, 4 of 4.** It was written in `docs/evidence/sel233/observed.md` before the change. One case
was red before the change and green after it. Three were green both times.

| Case (`tests/test_a_part_on_a_cherry_picked_branch_counts_as_landed.py`) | Predicted | Before the change | After |
|---|---|---|---|
| SEL-205's shape: A recorded by a `holder_gone` launch whose one commit was cherry-picked onto main, B by the merging launch | `missing: []` | **A missing** (red) | `missing: []` |
| The branch has one commit whose patch is not on main | A missing | A missing | A missing |
| The branch has two commits, only the first picked (one `+` line) | A missing | A missing | A missing |
| The branch no longer resolves (fail closed) | A missing | A missing | A missing |
| The branch is an ancestor of main (fast-forward) | A counts | A counts | A counts |

**SEL-205's real branch, read in this repository:**

- `git cherry main worktree-serialized-forging-koala` prints `- a07683f6e46fda8de5c59e92e708a5df4ae25bf2`.
- `git merge-base --is-ancestor worktree-serialized-forging-koala main` exits 1.
- So the old `contained` said False for this branch, and `branch_on_main` says True.

## What changed

- **`seldon/commands/dispatch_worktree.py`, `parts_reading.contained`.** It reads ancestry first, as before. When the
  branch is not an ancestor of main, it now calls `completion_gate.branch_on_main(project_dir, main, branch)` and
  takes its answer.
- **No second `git cherry` parse.** The completion gate's reader is reused. The "does not resolve" refusal is the
  same `rev-parse` check both readers already made.
- **Not changed:** `LANDED_OUTCOMES` and what a merge gate runs.
- **The rule:** `docs/design/AD-034_ADDENDUM_42_a_part_recorded_on_a_branch_whose_every_patch_is_on_main_counts_as_landed.md`,
  amendment 42.1 to AD-034-R41.
  - The task named ADDENDUM 41, but SEL-232 took it, so this is 42.
  - Its pending register record is `docs/decisions/register/pending/00001_e82bec3bbadc68b9_seldon-ad-034-r41_amend.yaml`
    (`seldon decision amend seldon:AD-034-R41 ... --decided-by cc:6ab71f34`). It is committed with the addendum, and
    `seldon decision check` reports `register: clean`.
- **Commit:** `43d08994`.

## Step 1: who reads ancestry alone (`observed.md`)

- `contained` has one caller, `parts_in_merge`, which is called from `parts_reading`. `parts_reading` has one caller:
  the merge finish (`dispatch_worktree.py:3045`).
- No caller relies on ancestry alone.
- The other `merge-base --is-ancestor` sites ask a different question: whether a commit is in a history.
  - The after-merge sweep's `branch_in_main` is a field in its record, and the sweep keeps the branch either way.
  - The others are `prune.on_branch`, `gate_reach`, `gate_plan`, `event_ref` and `completion_gate.py:133`.
  - None of them was changed.

## Tests run (step 5)

- The new file: 5 passed (`check: python -m pytest tests/test_a_part_on_a_cherry_picked_branch_counts_as_landed.py
  -q -p no:cacheprovider`).
- The test files that import `parts_in_merge`, `parts_reading` or `completion_gate`, run with Neo4j credentials from
  `.env` (`-n 4`): **316 passed in 89.22 s**. The files were sel111, sel135, sel125, sel062 part C, sel070 parts A and
  B, sel072 part B, sel076 part A and sel058.
- The whole suite was not run, as the task says.

## Open tasks that carry "record again any Part whose branch is not in your own"

**0 open tasks today, in any registered repository.**

- **How I searched.** I grepped `cc_tasks/*.md` in every repository under `~/GitHub`. That covers every repository in
  factory's `registry.md`: seldon, squiddy, hazbrief-mcp, ai-readiness-kg, arnold, aacps-ai-policy,
  critical-thinking-ai and factory.
- **The patterns:** "part whose (recording) branch is not in", "record again any Part", "re-record (the) Part", and
  "Record Part X" / "record again" in addenda.
- **The task files that carry the instruction:**
  - SEL-204 ADDENDUM 03 ("record again any part whose recording branch is not in this branch").
  - SEL-205 ADDENDUM 02 ("record Part A in this launch").
  - Both tasks are `completed` (`seldon task list --all`: `0c6c975e`, `44fbc98e`).
- **The other hits are not open tasks:**
  - factory's OODA-357 RESULT, which is a record.
  - The filing itself, and this task.
  - The SEL-204 and SEL-205 ADDENDUM 01s. They say *not* to record a Part again.

## A departure from the task's words, decided and recorded here

Step 6 says to file the return with `seldon cc return`. The task's What NOT to do says "do not edit ... any other
repository's files". `seldon cc return` writes and registers a task file in factory, so the two conflict.

- **What I did.** I wrote `## For factory` below and checked it with `seldon cc return <task> --dry-run`, which
  writes nothing. I did not file it.
- **Why that is enough.** The dispatcher's `file_return_at_merge` files the return from that section when this branch
  merges. SEL-232 answered `c9b931e4` the same way. A return filed from this branch before the merge would also claim
  an answer that is not yet on main.
- **The override, if this was wrong:** after the merge, in a shell in the seldon repository, run
  `seldon cc return 6ab71f34`. Re-running it reports the return it filed.

Recall used: none

None of the eight recall hits changed the approach. The task file gave the line numbers I read: SEL-111's
`parts_in_merge`, SEL-135's one definition, and R41's `branch_on_main`. SEL-232's way of filing the return comes from
this machine's session notes, not from a recall hit.

## For factory

This is the return to `b155487f`, "a Part recorded before a restart is not counted when the resume cherry-picked its
commits". The rule is seldon AD-034 ADDENDUM 42 (amendment 42.1 to AD-034-R41).

**1. Yes.** An earlier launch's Part now counts as landed in either of two cases:

- `git cherry <main> <branch>` lists no `+` line: every commit of the branch has a patch-equivalent on main.
- The branch is an ancestor of main, as before.

The reader is the one R41's completion gate already used (`completion_gate.branch_on_main`), so seldon now has one
definition of "on main". These do not count:

- A branch with any commit whose patch is not on main, including a partial pick.
- A branch that no longer resolves.
- A branch on which `git cherry` fails.

**2. So a resume by cherry-pick (or rebase) does not record a Part again.**

- The merge counts the Parts the cut-off launch recorded.
- No Part's tokens are read twice in the Part CPI readings.
- A resume addendum no longer needs "record again any Part whose branch is not in your own". It still needs it when
  the resume did not take every commit of the kept branch.
- No open task in any registered repository carries that instruction today. SEL-204 ADDENDUM 03 and SEL-205
  ADDENDUM 02 carried it, and both tasks are completed.

**What factory might do with it.**

- **The coordinator's resume template** (factory CLAUDE.md, "The coordinator" section 3) can drop the re-record line.
  Keep "Do not run `seldon dispatch part-complete --part X` again" for Parts whose commits the resume cherry-picks in
  full.
- **When to rely on it:** once the seldon release factory runs carries this change. Check in the seldon repository,
  in a shell:

      python -m seldon release status
