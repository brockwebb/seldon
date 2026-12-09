# SEL-206: the gate-evidence commit on the primary waits for a held index, as the record commits do since SEL-153

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-09. **Authored by:** seldon DIAG-004 (the read-only diagnosis factory's tick filed for the class `kind:refused:dirty_tree`; DN-019 D4), from its RESULT.
**Governing:** AD-038-R1 (the dispatcher commits its own record) and AD-038-R20 (the filing lock covers the pass's reading of the tree, not its launch). Prior art: SEL-149 (`filing.git_index_waiting`, built for the filer's side; `docs/evidence/sel149/cause.md`) and SEL-153 (the same wait for `core/dispatch.py` `commit_paths`), whose RESULT names this function under "Open, not built"; git's `lockfile.c` timeout backoff, which the helper follows.
**After:** 2026-12-08_DIAG-004_why_the_failure_class_kind_refused_dirty_tree_recurs_diagnosed_read_only
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.3M tokens. Basis: SEL-153, the same change to the sibling function with the same planted test, read 82,014 tokens at its Part record against an estimate of 0.4M; the build reference class median is 215k.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, tests/test_the_gate_evidence_commit_waits_for_a_held_index.py
**Failure class:** kind:refused:dirty_tree | seen before: 3 (seldon:SEL-153, factory:FAC-321, factory:FAC-330) | cause: `commands/dispatch_worktree.py` `commit_paths_on_main` adds and commits gate evidence on the primary checkout with plain git calls, so it fails at once on an `index.lock` another writer holds and, when its add succeeded, leaves the file staged, the state that refused eight factory tasks on 2026-12-05 until a Desktop thread committed the file by hand (record: seldon cc_tasks/2026-12-05_SEL-153_the_dispatchers_record_commits_wait_for_a_held_index_as_a_filings_commit_does_since_sel149_RESULT.md, "Open, not built"; seldon docs/evidence/sel149/cause.md; seldon docs/evidence/diag004/episodes.txt, E5) | change: removes the cause | sfv: none (two processes meeting on git's index lock, a concurrency fault and not a fault of carried state)
**Premises:**
- premise: the wait helper SEL-149 built exists | check: grep -q "def git_index_waiting" seldon/core/filing.py

## Why

DIAG-004 read every dirty-tree refusal since 2026-12-01 (`docs/evidence/diag004/episodes.txt`): eight episodes, five
writers. Seven cleared with no hand. The one a hand had to end (factory, 2026-12-05 04:13Z, 653 s, eight tasks
refused) was a file left **staged** after two git writers met on the index. SEL-149 made the filer wait for a held
index and SEL-153 made the dispatcher's record commits (`core/dispatch.py` `commit_paths`) wait. One committer on the
primary still does not: `commands/dispatch_worktree.py` `commit_paths_on_main`, which commits gate evidence with a
plain `git add` and `git commit`. On a held `index.lock` it returns `git_failed`; when the add succeeded and the
commit met the lock, nothing unstages the file, and a staged file is what the reconciler refuses as edited (SEL-149
`cause.md`). No collision of this committer is on record: this closes the last known door of a cause already
reproduced twice, and its test is the reproduction.

## Part A

1. **The test first, and see it red**, in the test file named in Touches. It plants a second writer that holds
   `<git dir>/index.lock` when `commit_paths_on_main`'s add returns (SEL-149's `_Planted`, as SEL-153's test uses
   it). **Predicted on the base code:** the commit gives up at once with `index.lock': File exists` and the tree is
   left with the evidence file staged. Then the assertions the fix must meet: the commit lands once the lock is gone,
   within `filings.index_lock_wait_s`; a lock held past the bound returns `committed: False` with the file **not**
   staged; a failure that is not the lock (a pre-commit hook that refuses) returns at once, as it does today. If the
   base code does not show the predicted state, stop and say what it showed in the RESULT: the cause as stated is
   then wrong for this function.
2. **The change.** Route `commit_paths_on_main`'s add and commit through `filing.git_index_waiting` with the
   project's `filings.index_lock_wait_s` (read as `commit_paths` reads it since SEL-153), and unstage through the
   same wait after a commit that still fails. Change nothing else; the bound is the existing setting, not a new one.
3. **The number that shows it worked**, in the RESULT: the test's red-then-green counts, and from the pass logs of
   seldon, factory and squiddy the count of `evidence: ... NOT committed` lines on record before this change (the
   baseline the next reading is compared with; zero is a valid baseline and is said as zero).

Acceptance:
- `check: python -m pytest tests/test_the_gate_evidence_commit_waits_for_a_held_index.py -q -p no:cacheprovider` passes.

## What not to do

- Do not make this commit take the filing lock: a filing holds it about 65 s (SEL-149 `lock_hold.txt`).
- Do not add a refusal, a gate or a new setting.
