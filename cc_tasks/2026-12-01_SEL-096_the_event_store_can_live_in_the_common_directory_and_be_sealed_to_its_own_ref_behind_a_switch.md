# SEL-096: the event store can live in git's common directory and be sealed to its own ref, behind a switch that defaults to today's placement

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** SEL-092 (task `85065453`), which decided AD-040 and files this as its first build step.
**After:** 2026-12-01_SEL-092_where_the_event_store_lives_is_decided_from_sel079s_table_the_record_of_fourteen_fixes_and_held_prior_art_and_the_change_is_planned
**Governing:** AD-040 (`docs/design/AD-040_the_event_store_leaves_the_working_tree_and_stays_in_git_on_its_own_ref.md`: R1 to R5); AD-034 (R8, R43, R44); AD-038 (R1, R25).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.0M tokens. Basis: SEL-078 and SEL-079 (each a store-path change with a failing-first test and loaded proof runs) were estimated at 0.8M and used 236k and 324k; this adds a new module, a config switch read by every store caller, and three Parts.
**Parts:** A 0.3, B 0.5, C 0.2.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/events.py, seldon/core/event_ref.py, seldon/core/dispatch.py, seldon/core/reconcile.py, seldon/core/kept_events.py, seldon/core/hooks.py, seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, seldon/commands/events.py, seldon/commands/init.py, seldon/commands/verify.py, tests/, docs/design/, docs/decisions/, docs/evidence/sel096/
**Premises:**
- premise: AD-040 is on main | check: test -f docs/design/AD-040_the_event_store_leaves_the_working_tree_and_stays_in_git_on_its_own_ref.md

Glob and read every sibling `*SEL-096*ADDENDUM*.md`. Read first, in full: AD-040 and SEL-092's RESULT and
`docs/evidence/sel091/` (`data.md` section 2 is the list of every reader this change must keep working; `prior_art.md`
quotes git's own documentation for each plumbing command used here).

**What this task is.** The smallest reversible step of AD-040: the mechanism, behind `event_store.placement`
(`working_tree`, the default and today's behaviour, or `common_dir`). No repository changes placement here,
including seldon. Reversal is leaving the switch at its default. AD-034-R44 refuses an `event_store.path` other than
`seldon_events.jsonl`; `placement` is a separate key, and R44's single-path rule then reads "one path per placement".

## Part A: the seal (AD-040-R2, R3)

1. `seldon/core/event_ref.py`: `seal(project_dir, store_path)` writes the store's bytes to `refs/seldon/events` with
   `git hash-object -w`, `git mktree`, `git commit-tree -p <current>` and `git update-ref refs/seldon/events <new>
   <current>` (compare-and-swap; the ref's absence is the all-zero old value). It refuses a store that does not begin
   with the ref's current blob (the append-only proof, AD-038-R1's, moved from HEAD's blob to the ref's) and retries a
   lost compare-and-swap a bounded number of times from config. No working tree, index or hook is touched.
2. The pass seals where it commits the store today, and pushes `refs/seldon/events` when it pushes main.
   `seldon init` and `seldon project new` write the fetch and push refspec for `refs/seldon/*`.
3. `seldon verify` fails a repository whose origin lacks the ref or whose ref is behind its local seal.
4. Measure the seal's wall time against SEL-079's hooked record commit (1.4 to 1.7 s) with SEL-079's
   `commit_cost.py` shape, at the same load. AD-040 section 8 says a slower seal shows the decision wrong in cost.

Acceptance:
- `check: python -m dotenv -f .env run -- python -m pytest tests/test_sel096_event_ref.py -q -p no:cacheprovider` passes.

## Part B: the placement switch (AD-040-R1)

1. `event_store.placement: common_dir` resolves the store to `<git common dir>/seldon/events.jsonl` through the one
   path function (`events._events_path`) and every caller that reads `event_store.path` (data.md 2.1 and 2.2). A
   linked worktree resolves to the same file as the primary. Appends keep `events.store_lock` with R44's bound.
2. With `common_dir`, the merge round has no store to commit, lock through its fast-forward, union-check or dedupe;
   the reconcile has no `event_store` class; registration, returns and Desktop commits do not commit store lines;
   the kept-events reconcile finds nothing to carry. Each of those paths is skipped by the placement, not deleted:
   `working_tree` keeps them all (AD-040-R5).
3. **The test that fails first** (`tests/test_sel096_store_placement.py`, the dispatch scaffold with
   `placement: common_dir`): two parallel non-exclusive tasks each append to the store and merge. Assert that no merge
   attempt names the store, no `record:` commit is made, both tasks' lines are in the one store file once each, and
   a seal puts them on the ref. Run it on main first and keep the red output in `docs/evidence/sel096/`.

Acceptance:
- `check: python -m dotenv -f .env run -- python -m pytest tests/test_sel096_store_placement.py -q -p no:cacheprovider` passes.

## Part C: a withdrawn task's lines are compensated, not removed (AD-040-R4)

1. With `common_dir`, a withdrawn, superseded or rejected task's lines are already in the shared store. Record one
   compensating event naming the lines it withdraws (reuse `events_discarded` if its replay semantics fit; say which),
   keep AD-038-R25's compensation of the live graph, and make replay skip the withdrawn lines' effects.
2. Test: replaying a store holding a withdrawn task's lines and its compensating event gives the same graph as
   replaying the store without those lines.
3. RESULT: the seal's measured time, which callers changed, and the cut-over task for seldon itself (AD-040-R5, plan
   step 2), filed with **After:** this task.

Acceptance:
- `check: sh -c "grep -q '^Recall used' cc_tasks/*SEL-096*_RESULT.md"` passes.

## What not to do

- Do not change any repository's placement, including seldon's: the default stays `working_tree`.
- Do not delete the tracked-placement code paths (AD-040-R5 keeps them selectable).
- Do not move the prior-art query log or the verdict ledger (AD-040 section 6).
