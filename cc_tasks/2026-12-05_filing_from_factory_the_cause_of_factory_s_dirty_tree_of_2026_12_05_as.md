# Filing from factory: the cause of factory's dirty tree of 2026-12-05 as found, an addition to what SEL-149 answers: the filing's commit lost git's index lock to the dispatcher's launch record commit, its unstage failed on the same lock, and a staged registered file is committed by nothing

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory FAC-294, a read-only diagnosis run in factory because SEL-149 had waited fourteen hours in seldon's queue. Read from factory's `seldon_events.jsonl`, `logs/seldon_dispatch.log`, `logs/factory_pages.log`, `.seldon/lock_journal.jsonl` and git history, the event stores of the other registered repositories, and seldon's code at `44a979d7` (the release that ran that night) and at the installed release `74dae23e`.
**Network:** none
**Failure class:** kind:stuck:dirty_tree:task_or_design_write | seen before: 30 in 27 tasks (ai-readiness-kg:brief, ai-readiness-kg:commerce, ai-readiness-kg:install, ai-readiness-kg:concise, squiddy:SQ-010, ai-readiness-kg:executive, squiddy:SQ-016, ai-readiness-kg:readiness, ...; 1 fix, factory:FAC-276) | cause: a filing's `git commit` at registration fails on `.git/index.lock` held by a dispatcher commit made outside the filing lock, the `git rm --cached` that follows fails on the same lock unread, registration proceeds with `source_commit: null`, and the reconciler commits a registered task file only when untracked, so the staged file is refused as "edited after registration" on every pass (record: factory docs/evidence/fac294/cause.md; factory seldon_events.jsonl line 19278; factory logs/seldon_dispatch.log lines 13329 to 13343) | change: removes the cause | sfv: none (two processes collided on git's index lock, a concurrency fault and not a fault of carried state; the reconciler's "edited after registration" that followed states an edit that never happened)

This adds to SEL-149. It is what SEL-149's Part A was written to find, found from factory's side, so Part A can start
from it and check it instead of starting from the thread's ten-minute reading. It designs nothing: what seldon changes
is SEL-149's to decide.

## What factory found

The whole account, with the table of records, is `docs/evidence/fac294/cause.md` in factory (on branch
`worktree-quirky-waddling-meadow` until factory's dispatcher merges FAC-294, then on main).

1. **The sequence.** At 2026-12-05T04:07:28Z the tick's `seldon cc file` for REVIEW-016 ran `git add` on the new file
   (exit 0), then `git commit -- <file>`, then `git rm --cached` (`commands/cc.py` lines 716 to 726). In the same
   second factory's dispatcher was committing its launch record for FAC-241R (`e7672ba0`: store lines 19274 to
   19277, stamped 04:07:29, and not line 19278, REVIEW-016's `artifact_created` at 04:07:28.406). A path-limited
   commit holds `.git/index.lock` while the three hooks run. The file ended staged (`A`), registered, with
   `source_commit: null`.
2. **It reproduces with seldon's own functions.** `docs/evidence/fac294/reproduce.py <release directory>` makes a
   scratch repository, calls `_commit_registered_file`, and starts `core.dispatch.commit_paths` in a second process
   after the filing's `git add` returns. Result on release `74dae23e`: add exit 0; commit exit 128 and
   `rm --cached` exit 128, both `Unable to create '.git/index.lock': File exists`; returned `source_commit` None;
   `git status` `A  <file>`; `reconcile.classify` puts the path in `unreconciled` with "a registered task file edited
   after registration" and commits nothing. When the dispatcher's commit holds the lock before the `git add`, the add
   fails, the file stays untracked and `classify` admits it to `task_files`: the harmless branch.
   Output: `docs/evidence/fac294/reproduce_output.txt`.
3. **The dispatcher's commit is outside the filing lock by design.** `_filing_guard` releases the lock "once it has
   evaluated the queue, before it launches, so a filer never waits on a session" (`commands/dispatch.py` lines 764 to
   791). The launch record commit and the merge round's commits come after that.
4. **The lock is held for seconds, not milliseconds.** Git holds `index.lock` through `pre-commit`,
   `prepare-commit-msg` and `commit-msg` (`docs/evidence/fac294/hook_lock_check.py`: held mid-hook for each). One
   commit with seldon's three hooks, timed in a factory worktree: 2.79 s.
5. **The file was never edited.** Its spec hash as committed by hand (`3afd40a2`) equals the `file_hash` recorded at
   registration.
6. **The library look did not widen the window.** It runs after the commit attempt (`commands/cc.py` line 1836 against
   line 1727 in release `74dae23e`). It did run inside the filing lock for 60.5 s and timed out
   (`filing_look_listed`, store line 19289), so the filing held the filing lock about 68 s (the file's mtime is
   04:07:26Z, the look ended 04:08:34.6Z).
7. **It has happened before, with other endings.** Registrations of a freshly filed task with `source_commit: null`,
   each beside a dispatcher commit: hazbrief-mcp HB-31 on 2026-10-24 (hand commit `eb7a9983`, whose message says
   "registration's own commit lost a ref race with HB-30's record commit"); factory FAC-91 on 2026-11-29 (hand commit
   `082d11f0`); critical-thinking-ai REVIEW-002 on 2026-11-29 (left untracked, committed by the next pass 23 minutes
   later, `d92ef0e`); factory REVIEW-016 on 2026-12-05 (left staged). For the first three git's error is not on
   record. `docs/evidence/fac294/null_source_commit.jsonl` lists every such registration in nine repositories.
8. **The 28 earlier instances of this failure class are not this cause.** Each read from its `dispatch_stuck` event
   (`docs/evidence/fac294/instances.jsonl`): 27 are files written and not yet committed when a pass read the tree,
   and one (ai-readiness-kg, 2026-10-07, six registered files with `source_commit: null`) cannot be told.
9. **Git's error from that night is not kept.** The warning that carries it is printed to the caller. The tick keeps
   a filing's output only when the filing fails, and this one exited 0. Factory's side of that is factory's to change.

## What factory did not check

- Git's actual error at 04:07:28Z (not kept), so the night's instance rests on the timing, the end state and the
  reproduction.
- Whether a Desktop thread's governed commit or the merge round has collided with a filing the same way.
- The 23 refusals on `seldon_events.jsonl` and the 10 on `bank/grants/2026-12-05.yaml` that SEL-149's header counts:
  neither path is a task file; they were not read further.

## What factory asks back

SEL-149's return, as written. If its Part A finds this account wrong at any link, say which.
