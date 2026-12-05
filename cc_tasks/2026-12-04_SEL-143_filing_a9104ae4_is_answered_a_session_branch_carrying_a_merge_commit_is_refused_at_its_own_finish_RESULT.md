# RESULT: SEL-143, filing a9104ae4 is answered: a session branch carrying a merge commit is refused at its own finish

**Task:** SEL-143 (`5370ff56`). **Branch:** `worktree-dapper-enchanting-snowflake`.
**Commits:** `26c2c58a` (Part A: the code, its test, the decision, AD-037 ADDENDUM 12 and the pending register
record for AD-037-R31), then this RESULT.
**Addenda:** none (no `*SEL-143*ADDENDUM*.md` exists).

Recall used: seldon:AD-036-R16, seldon:AD-038-R48

- AD-036-R16 set the form of the `## For factory` section below (the return is filed from it).
- AD-038-R48 is why the header's Touches mismatch (below) is recorded here and not fixed by editing the task file.
- The SEL-045R hit pointed to its ADDENDUM 02, which I read as the rule being put in code; the SEL-099, SEL-124,
  SEL-126, STD-001R and SQ-021 hits are the failure-class instances and the return form, and did not change the
  approach.

Spend: 135,279 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 3,452 s), against the 0.5M estimate.

## Part A: refuse at the finish

**Decision** (`docs/evidence/merge_commit_at_finish/decision.md`): option **(a)**. The rule is **AD-037-R31**, in
`docs/design/AD-037_ADDENDUM_12_a_branch_carrying_a_merge_commit_is_refused_at_its_own_finish.md`, registered with
`seldon decision accept --decided-by cc:5370ff56` (pending record
`docs/decisions/register/pending/00001_ac54d22a7cfa3580_seldon-ad-037-r31_accept.yaml`; the commit gate refused the
addendum until it was staged, AD-033-R2). Why (a):
- It tells the session while it can still act.
- It keeps `rebase`'s decision 3: the round resolves no conflict.
- It changes no merge that already works.
- (b)'s tools don't keep a hand resolution on their own. Checked against the installed git 2.50.1 man pages
  (excerpts saved in the evidence directory): git-rebase(1) says a plain rebase "will simply drop merge commits",
  and with `--rebase-merges` "Any resolved merge conflicts ... will have to be resolved/re-applied manually".
  git-rerere(1) needs `rerere.enabled`, which the round cannot assume.
- Fail-fast at the component's own boundary (Shore 2004) is cited, not re-derived.

**What changed:**
- `seldon/core/worktree.py`: `branch_merge_commits(worktree, main)`. It reads the merge round's own range,
  `git merge-base HEAD <main>`..HEAD, with `git log --merges --abbrev=8` and returns `[{sha, short, subject}]`. A
  failed read raises; it never returns "no merges".
- `seldon/core/stations.py`: `merge_commit_refusal(merges, main)` builds the one message. `stop_gate` takes
  `merges=`/`main=`. A non-empty list is a failure row (part `merges`) under the same ceiling and no-progress rules.
  It is judged whether or not a Part was declared. The full message goes into `reason`, and the record carries
  `merge_commits` (`[]` when judged and none).
- `seldon/commands/dispatch_stations.py`: `_session_merges` returns None (not judged) outside a dispatched branch
  worktree, as `_session_dirt` does. A failed read is said on stderr and not judged. The Stop hook passes it in.
  `part-complete` refuses before it records anything, and exits non-zero with the message.
- The merge round (`dispatch_worktree.py`, `worktree.rebase`) is unchanged.

**Touches:** the header lists `seldon/commands/dispatch_worktree.py`, which was not changed. It does not list two
files that were:
- `seldon/commands/dispatch_stations.py`: the Stop hook and `part-complete` live there, not in `dispatch_worktree.py`.
- `docs/design/AD-037_ADDENDUM_12_...md`: the rule the task asked for.

The pending register record is also written outside the list. These are undeclared writes, audited and not refused.
The header is not edited (AD-038-R48).

**Tests** (`tests/test_merge_commit_refused_at_finish.py`, 8):
- the range counts only merges past the fork. A `--no-ff` merge on main before the worktree was cut is not
  counted;
- the message names the sha, the subject, `git rebase`, `cherry-pick` and `squash`;
- the Stop hook, run as the CLI runs it, blocks a worktree branch carrying a merge and names its 8-character sha.
  After the same work is replayed by `cherry-pick` it passes with `merge_commits == []`;
- a linear branch passes on the first Stop (the negative control);
- the primary checkout is not judged;
- `part-complete` refuses, exits non-zero, names the sha and records no `part_complete`. On a linear branch it
  records as before;
- **the filing's case.** Main and a kept branch each change `conf.txt`, and the session merges the kept branch
  with a resolved conflict. Main then moves by one record commit. `worktree.rebase` of that branch fails with
  `conflicts == ["conf.txt"]`, which reproduces the filing's `rebase_conflict`. The Stop gate now blocks it at the
  finish. Replayed by `cherry-pick`, resolved once, it passes the gate and rebases clean onto the moved main with
  the resolution intact.

**Red first** (`docs/evidence/merge_commit_at_finish/red_before_build.txt`): 6 failed, 2 passed. The two that passed
were the primary-checkout control and the linear `part-complete` control, which have to hold both before and after.
The filing reproduction already failed only at the gate assertion: the rebase conflict reproduced.

**Checks:**
- `test -f docs/evidence/merge_commit_at_finish/decision.md`: present.
- `/opt/anaconda3/bin/python -m pytest tests/test_merge_commit_refused_at_finish.py -q -p no:cacheprovider`: 8 passed.
- The pyflakes gate (`tests/test_sel081_store_lock_and_reconcile.py`, `tests/test_sel077_part_b.py`, `-k "flake or
  lint"`): passed.
- Full suite at `26c2c58a` (`python -m dotenv -f .env run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -p
  no:cacheprovider -n 6`): 5385 passed, 8 skipped, EXIT 0, in 2,836 s.
- `seldon dispatch part-complete --part A` was run on this branch and recorded, so the new check passed on the
  branch that adds it (the branch has no merge commit).

## For factory

- **Chosen:** (a). The Stop gate and `seldon dispatch part-complete` refuse a dispatched session's worktree branch
  that carries a merge commit past `git merge-base HEAD <dispatch branch>`. The rule is **AD-037-R31** (seldon,
  `docs/design/AD-037_ADDENDUM_12_a_branch_carrying_a_merge_commit_is_refused_at_its_own_finish.md`). The merge
  round still rebases with a plain `git rebase` and still resolves no conflict.
- **The exact message** (`stations.merge_commit_refusal`; shown for the filing's commit). `part-complete` prints it
  after `Part <name> is not recorded complete: ` and adds `; then run part-complete again`. The Stop gate puts it
  in its block reason after `Merge commits: `.

  > this branch carries 1 merge commit(s) past its fork from main: 9a2c5394 "Merge branch worktree-peppy-percolating-candle". The merge round rebases with a plain `git rebase`, which drops a merge commit and replays the merged commits one by one, so a conflict the merge resolved is met again and the task is blocked rebase_conflict (AD-037-R31, SEL-143). Bring the work in as replayed or squashed commits instead: `git reset --hard` to the commit before the merge, then `git cherry-pick` the merged branch's commits (or `git merge --squash <branch>` and commit), resolving any conflict once in those commits

- **The line a coordinator's replay addendum should now say** instead of "merge the kept branch":
  "Cherry-pick (or `git merge --squash` and commit) the kept branch's commits onto this branch, resolving any conflict
  in those commits; a merge commit is refused at the finish (seldon AD-037-R31)."
