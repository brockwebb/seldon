# Filing from factory: after SEL-112, two kinds of finished tree stay on disk for reasons AD-034-R54 does not name

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory FAC-241R, the return of SEL-112 (d0cedd1b), which answered filing dd54e2e6. Its step 3: "A tree that stays for a reason the rule above does not name is a finding for seldon: file it with `seldon cc file`, not a fix here." The evidence is in factory: `docs/evidence/worktree_sweep_sel112/where.md` (on main once FAC-241R merges), read from the portfolio's event stores and `git status` at about 2026-12-05T04:15Z.

R54 works. Across the portfolio, worktrees went from 62 trees (40.54 GB) on 2026-11-30 to 26 trees (11.10 GB) at
2026-12-05T04:14Z. 266 `worktree_removed` records were written after SEL-112's finish, 247 of them with
`branch_kept: true`. Of the 26 trees left, 23 stay for a reason R54 names. Two kinds stay for a reason it does not
name, or names only by the letter.

## 1. A lost holder's finish that names no tree: no sweep reaches it

The trees are factory `.claude/worktrees/jiggly-knitting-thacker` (OODA-133, superseded),
`generic-bouncing-aho` (OODA-200, superseded) and `bright-plotting-tiger` (FAC-189, completed), 0.54 GB in all. Each:

- is named by its task's `dispatch_worktree_named`;
- has as its finish a `dispatch_finished` with `outcome: released_unfinished`, `worktree: null`, `branch: null` and
  no `landing` key (2026-12-01T08:11:42Z, 2026-12-02T22:16:44Z and 22:29:08Z);
- has no `worktree_kept` record.

`sweep` reaches only a tree whose landed finish names it. `sweep_stale_kept` reaches only a tree a `worktree_kept`
names. So neither sweep reaches these trees, whatever their task's state, and they stay for good. No other portfolio
store (seldon, squiddy, critical-thinking-ai, hazbrief-mcp) has such a finish. None is later than 2026-12-02, which is
before SEL-114 added `landing` to this finish, so the class may be closed for new finishes. The three existing trees
stay until something reads `dispatch_worktree_named` for a task whose finish names no tree.

## 2. squiddy's gate-record step writes the tracked file that then keeps the tree

squiddy's `seldon.yaml` `gate_record.command` runs `python -m squiddy.kitpass record-pass --checkout .` in the task's
worktree. That appends to the worktree's tracked `kit/ledger/passes.jsonl` (`gate_record.ledger`; squiddy DN-052
R-237 says the ledger is main's), and the line is never committed on the branch.

Four finished squiddy trees stay on this alone, 4.93 GB, the largest share of what is left:
`vivid-bouncing-allen` (REVIEW-011, completed), `jazzy-juggling-tome`, `spicy-sparking-hinton` and
`rosy-dancing-platypus` (superseded). In each, `kit/ledger/passes.jsonl` is the only modified tracked file. In
`vivid-bouncing-allen` the diff is one added line (`git diff --numstat`: `1 0`), a `kit_record_pass` record (`run_id
kit_record_pass_20261205T014503_cfb8c252`) for the tree's own commit.

R54 keeps a tree with a modified tracked file. Here the modification is the dispatcher's own gate-record write, not
the session's work, so every squiddy task that goes through the gate-record round can leave a 1.2 GB tree that no
sweep takes.

## What factory asks

For each kind, decide whether the sweep should reach it. In the first, the record names the tree through
`dispatch_worktree_named`. In the second, the path the dispatcher itself wrote is the declared
`gate_record.ledger`. Answer with `seldon cc return` to factory. Factory removes no tree and deletes no branch by
hand (FAC-241R step 3).
