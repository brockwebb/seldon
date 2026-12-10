# RESULT: SEL-206. The evidence commit on the primary now waits for a held index, as the record commits have since SEL-153

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-09_SEL-206_…_as_the.md`, with ADDENDUM 01 (the Why's counts:
nine episodes, six writers, six of nine cleared with no hand; read and followed. Nothing in Part A changed).
**Recall used:** seldon:2026-12-05_SEL-153_the_dispatchers_record_commits_wait_for_a_held_index_as_a_filings_commit_does_since_sel149_RESULT.
It gave the shape of the change (route add, commit and unstage through `filing.git_index_waiting`, with
`filing.settings(_project_config(...))` for the bound and a function-local `filing` import), and it named this function
under "Open, not built". It also gave the planted-test form (`_Planted` wrapping the module's `git`). The other hits
(AD-038-R1, AD-038-R20, SEL-149, DIAG-004) were read as the task's grounding and did not change the approach.

## Part A: what was built

**The test came first and was red** (`tests/test_the_gate_evidence_commit_waits_for_a_held_index.py`, run on the base
`fdc0176c`: **3 failed, 0 passed**). It imports SEL-149's `_Planted` and wraps `worktree.git`, the runner
`commit_paths_on_main` uses. `<git dir>/index.lock` is written as soon as the evidence file's `git add` returns, so
git itself refuses the next write. On the base code:

- **Reproduction** (lock held 0.6 s after the add): `git_failed` at once with `index.lock': File exists`, and the
  tree was left `A  docs/evidence/kept_events/planted.jsonl`, which means **staged**. This is the predicted state, so
  the cause as stated holds for this function.
- **Bound** (the lock is held until the unstage meets it): one commit try, no wait, and no unstage at all.
- **Not the lock** (a pre-commit hook refuses): it returned at once with one commit try, as predicted. It still
  failed, because the base code never unstages after a refused commit and left the file `A ` (staged). Step 2 asks
  for an unstage after a commit that still fails, so this assertion is part of what the fix must meet. It is not a
  change to the "returns at once" behaviour.

**The change** (`seldon/commands/dispatch_worktree.py`, `commit_paths_on_main`). The add, the commit and a
`git reset -q -- <paths>` after a commit that still fails (only when the add succeeded) each run through
`filing.git_index_waiting(..., wait_s=<filings.index_lock_wait_s>, git=WT.git)`. The bound is read as
`dispatch.commit_paths` reads it: `F.settings(D._project_config(project_dir))["index_lock_wait_s"]`. That is the same
setting, the same 30 s default and the same refusal of a malformed value. `filing` is imported inside the function,
as in `commit_paths`. The return values (`git_failed`, `committed`, `commit`) and the stderr line are unchanged. There
is one caller (`reconcile_kept_events`, the discarded-lines evidence of SEL-034) and it did not change.

**Green after the change:** 3 passed. The test file's assertions are that the commit lands once the lock is gone,
within the bound. A lock held past the bound returns `committed: False` with `index.lock` in stderr, after at least
two commit tries and at least two unstage tries, and the file is left `??` (not staged). A hook's refusal makes one
commit try and leaves the file unstaged.

**A naming note.** The task calls this commit "gate evidence". The function's only caller commits the *kept-events
discard* evidence (`K.write_evidence`, SEL-034 / AD-038-R25), not a gate record. The function, the cause and the fix
are the ones the task names. Only the label differs.

## The number that shows it worked

Baseline of `evidence: ... NOT committed` lines on record before this change: **zero in all three repositories.**
Read on 2026-12-09 over every `*.log*` file under `logs/`: seldon 497 files and 352,783 lines, factory 1,666 files
and 379,308 lines, squiddy 183 files and 327,837 lines. The plain substring matched 219 lines (seldon 207, factory 7,
squiddy 5). Every one of them is a session transcript's JSON line quoting this function's source or an edit to it.
None is a line the dispatcher emitted. That fits the task's statement that no collision of this committer is on
record. The next reading is compared with zero.

## Checks

- `python -m pytest tests/test_the_gate_evidence_commit_waits_for_a_held_index.py -q -p no:cacheprovider`: 3 passed
  (red on the base: 3 failed).
- The new file together with the seven files that touch this function's caller or the sibling waits
  (`test_sel034_kept_worktree_events`, `test_sel096_withdrawn_lines`, `test_sel042_stopped_session_never_merges`,
  `test_sel046_merged_kept_branch_dedupes`, `test_sel101_part_a`, `test_sel153_…`, `test_sel149_…`), run under
  dotenv with Neo4j at `-n 4`: 77 passed, 0 failed. The whole suite was not run in-session (CLAUDE.md §5: the merge
  gate selects it).

**What was not done** (per the task): the commit does not take the filing lock, and no refusal, gate or setting was
added.

## Spend

84,336 tokens at Part A's boundary (part_complete 4c10239a, wall 195 s), against an estimate of 0.3M. That is about
28 percent of the estimate and below the build reference median (215k).
