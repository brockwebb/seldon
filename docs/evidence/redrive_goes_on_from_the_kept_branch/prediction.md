# SEL-344: the 24 relaunches, and what the new rule should do with them

Written 2026-12-27, before any change to the code. `rows.json` holds the 24 rows; `tools/count.py` made it, reading only.

## What was counted

24 relaunches of 21 tasks since 2026-12-12, all in a new tree, 20 merged, 1,911,723 tokens. OODA-627's count is confirmed.
Two things it did not say:

- **All 24 kept trees were still on disk** when the relaunch started. None had to be rebuilt.
- **All 24 had an addendum filed after the block.** Factory's check-in writes one for every such redrive, and most of it says
  how to bring the kept commits over (`git cherry-pick`, edit the RESULT, record the Parts).

What the relaunch's branch held that the kept one did not, the RESULT aside, is `beyond_kept` in each row.

## The cause

`interruption.resume_plan` returns a plan only when the newest finish is `interrupted`, so a `merge_blocked` task launches with
`--worktree` and no name, and the CLI cuts a new tree from main.

## The rule

- **An addendum the last session was not given, or a block only work can answer:** the session goes on in the kept tree.
- **No such addendum, and a block a new gate can answer:** the pass merges the kept branch on a new gate. No session.
- **The kept tree or its branch is gone:** a fresh launch, and the launch record says why.

## Predicted for the 24, as they were filed

| Route | Rows |
|---|---|
| merged by the pass, no session | 0 (each has a new addendum) |
| session in the kept tree | 24 |
| fresh launch | 0 |

So the proposal's first row, alone, would have saved none of the 24. What it saves depends on the check-in no longer writing an
addendum when there is nothing to say.

## Predicted for the same 24 had no addendum been written

By the block's reason and class alone: 13 go to the merge path (5 `unshared`, 2 `flake`, 1 `unclassed`, 5 `ungated` in a project
that has since declared a gate) and 11 to a session (6 `branch`, 4 `rebase_conflict`, 1 `register_invalid`).

Of the 13, few would land: the two of factory and the two of critical-thinking-ai needed a new line in the branch, and the arnold branches edit the
same places. I expect 3 to 5 of the 13 to have applied to main without a conflict and needed no change.

## What would refute it

- Any of the 24 still launching in a new tree while its kept tree is on disk.
- A merge without a gate that passed on the tip merged.
- An `interrupted` finish that resumes any differently.
