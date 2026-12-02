# RESULT: SEL-096, the event store can live in git's common directory and be sealed to its own ref, behind a switch

**Task:** `cc_tasks/2026-12-01_SEL-096_the_event_store_can_live_in_the_common_directory_and_be_sealed_to_its_own_ref_behind_a_switch.md`
(no addenda existed at the start). **Date:** 2026-12-02. **Branch:** `worktree-breezy-sparking-horizon`.
**Status:** Parts A, B and C built and tested; the full suite passes on the branch. No repository changed placement.

Recall used: seldon:AD-040-R1, seldon:AD-040-R2, seldon:AD-040-R4, seldon:AD-040-R5, seldon:AD-034-R44, seldon:AD-038-R1, seldon:2026-11-30_SEL-079_a_second_parallel_dispatch_test_fails_the_merge_gate_under_load_and_the_files_other_timed_waits_are_read_RESULT

How they changed the approach: AD-040-R1 to R5 are the specification built here (R5 is why every tracked-store path is
skipped by the placement and none deleted). AD-034-R44 kept `event_store.path` pinned and made `placement` a separate
key. AD-038-R1's append-only proof (HEAD's blob) was moved to the ref's blob, as R2 says. SEL-079's RESULT gave the
measurement shape (`commit_cost.py`) and the bound the seal is held to. SEL-078's RESULT was read and did not change the
approach beyond what the others already set.

## What was built

The record of the build, with its two departures from AD-040's text, is
`docs/design/AD-040_ADDENDUM_01_what_sel096_built_the_seal_the_placement_switch_and_the_withdrawn_lines.md`.

### Part A: the seal (AD-040-R2, R3)

- `seldon/core/event_ref.py` (new): `seal` (hash-object, mktree, commit-tree, update-ref compare-and-swap; append-only
  proof against the ref's blob by git's blob hash of the file's prefix; lost swaps retried `event_store.seal_attempts`
  times, default 3), `push` (by name, not forced; records `refs/remotes/<remote>/seldon/events`), `restore` (a missing
  store from the local ref, else origin's copy), `ensure_refspec` (fetch refspec only), `origin_findings` (verify).
- The pass seals where it committed the store (`_record_own_lines`, the full reconcile) and pushes the ref with main
  (`_push`), and also when HEAD did not move (`_push_unless_tried`), since a seal moves no branch.
- `seldon init` and `seldon project new` declare the fetch refspec (`project_new.refspec_step`).
- `seldon verify`'s "Event log" check fails a `common_dir` repository with no ref, no remote, or a ref origin lacks,
  holds behind, ahead or diverged (read from the remote-tracking ref; no network). The check count is unchanged (25).
- `seldon events seal [--push]`: the same seal by hand; refuses the tracked placement.
- **Departures from R3's text** (addendum section 3): no push refspec is configured, because a `remote.<name>.push`
  replaces `push.default` for every plain `git push` (git-push(1)), and the pass pushes the ref by name; verify reads
  origin's ref as last fetched or pushed, not over the network.

**The seal's measured time** (`docs/evidence/sel096/seal_cost.py`, SEL-079's shape, 20 rounds interleaved at the same
load, load1 9.6 to 10.0; outputs `seal_cost_empty_store.txt`, `seal_cost_23mb_store.txt`), medians:

| store at start | hooked commit (as SEL-079 timed it) | `git add` + hooked commit | seal in-process | seal, cold process |
|---|---|---|---|---|
| empty | 0.392 s | 0.412 s | 0.131 s | 0.215 s |
| 23.4 MB (copy of seldon's store) | 0.425 s | 0.688 s | 0.507 s | 0.580 s |

Every seal is under SEL-079's 1.4 to 1.7 s, so AD-040 section 8's cost criterion does not show the decision wrong.
SEL-079's 1.4 to 1.7 s was measured at load1 77 to 185; today's load was about 10, so the like-for-like comparison is
the same-load columns: the seal is cheaper than the record commit plus its `git add`. It grows with the store (it
hashes and writes the whole file, as the commit's `git add` does).

### Part B: the placement switch (AD-040-R1)

- `event_store.placement: working_tree | common_dir` (default `working_tree`), validated with the block
  (`events.event_store_refusal`; `seal_attempts` and `remote` are the other new keys). `events._events_path` (public
  `store_path`) resolves `<git common dir>/seldon/events.jsonl` under `common_dir`; a linked worktree resolves to the
  primary's file. Appends keep `store_lock` and R44's bound; `lock_wait_s` reads the project's block for a
  common-directory store. A `common_dir` store with neither file nor ref raises `StoreMissing` naming the repository.
- **Callers changed** (data.md 2.1, readers now asking `store_path`): `core/projects.py`, `models.py` (lock-bump
  deferral read), `core/recall.py`, `core/recall_audit.py`, `core/prior_art.py` (the lease probe),
  `commands/events.py` (migrate-legacy-ids), `commands/verify.py` (event-log and replay checks);
  `commands/dispatch_stations.py` already used `_events_path`.
  **Skipped under `common_dir`** (data.md 2.2, each by `events.store_in_tree`, none deleted): the merge round's store
  lock and dedupe (`dispatch_worktree._merge`), the reconcile's `event_store` class (`reconcile.governed_paths`),
  `_record_own_lines` (seals instead), registration (`cc.py`), returns (`returns.py`), Desktop/MCP commits
  (`dispatch.commit_journal_append`), the cadence commit and the models lock commit, the union declaration
  (`hooks.append_only_paths`), the kept-events carry (`reconcile_kept_events`).
- **The test that fails first**, `tests/test_sel096_store_placement.py`: red on main `0390a7d6` (main refuses the
  `placement` key at config load), output `docs/evidence/sel096/red_store_placement_on_main.txt`, made by
  `docs/evidence/sel096/red_on_main.sh` (a `git archive` copy of main with only the test and the scaffold laid over
  it); green on the branch. It asserts no merge names the store, no `record:` commit, both lines once in the one file,
  the seal puts them on the ref, and the pass pushed the ref to origin.
- `tests/dispatch_scaffold.py`: `make_project(placement="common_dir")`; the stub commits the store only where it is
  tracked (unchanged for every existing test).

### Part C: a withdrawn task's lines are compensated, not removed (AD-040-R4)

- `events_discarded` is reused (its replay semantics fit: it names the discarded ids and every compensation) with
  `withdrawn_in_store: true`; `sync.withdrawn_ids` makes `full_replay` and `incremental_sync` skip the named lines. A
  record without the flag (the tracked placement's) skips nothing, so tracked replay is unchanged. `events_discarded`
  joined replay's audit-only types.
- At a kept finish under `common_dir` (`dispatch_worktree._withdraw_in_store`), a terminal task's lines (its
  `child_session_id`'s lines that act on an artifact) are withdrawn in place; AD-038-R25's live compensation is kept,
  factored into `_compensate_discard` and shared by both placements. `seldon dispatch reconcile-kept` passes the
  session id from the launch record.
- `tests/test_sel096_withdrawn_lines.py`: replaying the store with the withdrawn lines and their record equals
  replaying it without them (states, labels, properties less stamps, edges), and a control shows the skip is
  load-bearing (a session's removal of a link main's log held is replayed without the skip, and the rebuilds differ).

## Verification

- `python -m dotenv -f .env run -- python -m pytest tests/test_sel096_event_ref.py -q -p no:cacheprovider`: 21 passed.
- `python -m dotenv -f .env run -- python -m pytest tests/test_sel096_store_placement.py -q -p no:cacheprovider`: 1 passed.
- `tests/test_sel096_withdrawn_lines.py`: 3 passed.
- Full suite on the branch (`pytest tests/ -q -p no:cacheprovider -n 6`, the gate command's form without the recorder
  plugin): **4629 passed, 8 skipped in 1328 s** (log at `/tmp/sel096_suite1.log`, run before `seldon events seal` was
  added; that command's test, the SEL-096 files and `test_verify_event_log.py`, `test_legacy_events.py` and
  `test_go*.py` were re-run after it: 25 and 294 passed).

## Filed

- **SEL-103**, seldon's cut-over (AD-040-R5, plan step 2):
  `cc_tasks/2026-12-02_SEL-103_seldons_event_store_cuts_over_to_the_common_directory_and_its_ref.md` (task `f024376c`), **After:** this
  task. It adds `seldon events cut-over` (and `--back`), runs it in seldon under the pass lease, and reads AD-040
  section 8 after seven days.

## Notes for the merge

- The change writes outside its declared Touches: `seldon/commands/cc.py`, `init.py`, `project.py`,
  `seldon/core/projects.py`, `project_new.py`, `prior_art.py`, `recall.py`, `recall_audit.py`, `returns.py`, `sync.py`,
  `seldon/models.py`. Each is a caller the task's Part B step 1 names by reference (data.md 2.1 and 2.2), or the replay
  rule Part C asks for; the round records them as `undeclared_writes`.
- Main's gate commands are broken until SEL-102 lands (`env PYTHONPATH=.` drops the gate recorder plugin's path); a
  re-gate of this branch on main's command fails in under a second for that reason, not for this change.

## Spend

311,634 tokens at the last `part_complete` (the dispatch log's count: input, cache writes and output), of the 1.0M estimate;
wall clock 2,902 s since launch at that point, 1,328 s of it the full suite.
