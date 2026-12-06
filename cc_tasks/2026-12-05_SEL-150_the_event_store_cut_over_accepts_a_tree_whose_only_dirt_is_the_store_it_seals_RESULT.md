# RESULT: SEL-150, the event-store cut-over accepts a tree whose only dirt is the store it seals

**The ruling holds and is built.** `seldon events cut-over` now goes ahead when the only dirt in the tree is a
modification of the configured tracked store, staged or unstaged: ` M` or `M `. That is the observed-stop line
`dispatch once` appends while a stop file stands. The line is carried into the common directory's store and sealed
to the ref. It is not lost. Any other dirty path, an untracked store (`??`), an `MM` store and every dirty path on
`--back` are still refused.

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-05_SEL-150_the_event_store_cut_over_accepts_a_tree_whose_only_dirt_is_the_store_it_seals.md`. There were no addenda.
**Answers:** seldon:2026-12-03_filing_from_factory_under_a_stop_file_the_pass_dirties_the_tracked_store_and_the_cut_over_refuses_it
**Recall used:** none. AD-040-R5 and SEL-092's RESULT were read as the governing context. The task file already
named the change, so they did not alter the approach.
**Spend:** 76,671 tokens at `part_complete` Part A (est. 0.3M), wall 2,258 s.

## Step 1: the seal path takes the working-tree bytes (the ruling holds)

`seldon/core/event_ref.py` `_forward` takes `EV.store_lock(tracked)` and calls `seal(project_dir, store_path=tracked)`.
`seal` reads `_snapshot(store)`, which is the file on disk. `_forward` then runs `data = tracked.read_bytes()` and
writes those bytes to the common store. It finally runs `git rm --cached` and unlinks the file. Every read is of
the working-tree file under the store lock, and none reads the committed blob. An uncommitted tail is therefore
carried.

## Step 2: red first

`tests/test_cut_over_accepts_its_own_dirty_store.py` reuses the fixtures of `tests/test_sel103_cut_over.py`
(`_tracked_project`, `_cut`, `_unchanged`, `_common_store`). It tests the following:

- a store-only dirty tree, unstaged and staged (parametrized), cuts over. The appended line appears once in the
  common store, and the ref's blob equals the pre-cut bytes. The tree is clean afterwards.
- a second dirty path (`stray.txt`) beside the store is still refused, and the message names it.
- an untracked store (`?? seldon_events.jsonl`) is still refused.
- `MM` is still refused. The index holds a third version, and `git rm --cached` in `_forward` would itself refuse it.
- `--back` takes no exemption.

Red on this code: `2 failed, 4 passed in 14.01s`. Both store-only cases failed with `cut-over refused: the tree is
not clean (1 path(s): seldon_events.jsonl)`.

## Step 3: the change

In `_check_ready`, the forward direction only (`want_placement == working_tree`) drops exactly the lines
`" M <rel>"` and `"M  <rel>"`, where `<rel>` is `EV.store_relpath`. Every other refusal is unchanged.

Two defects turned up while building it, and both are fixed in the same function:

- **The strip ate porcelain's first column.** `_out()` strips stdout, so the first ` M seldon_events.jsonl` line
  became `M seldon_events.jsonl`. It matched neither form, and the old message's `d[3:]` printed it as
  `eldon_events.jsonl`. The status is now read unstripped.
- **A failed `git status` read as clean.** Empty output from a failed command gave an empty `dirty` list. A
  non-zero exit is now a refusal that quotes git's stderr (CLAUDE.md section 4).

Prior art: a write-ahead-log hand-off, as the task file names it. The log's unflushed tail belongs to the log and
moves with it.

## Step 4: green

- `tests/test_cut_over_accepts_its_own_dirty_store.py`, `tests/test_sel103_cut_over.py` and
  `tests/test_review010_event_store_integrity.py`: `20 passed in 66.51s`.
- Full suite, run as the gate runs it (`-n 6`, `PYTHONPATH` set to the worktree, dotenv): `5462 passed, 8 skipped
  in 1930.70s (0:32:10)`, `EXIT 0`.

## For factory

The cut-over now accepts a tree whose only dirt is its own tracked store (` M` or `M ` on `seldon_events.jsonl`).
Factory's quiet-window job (`scripts/quiet_window.yaml` `sel103-part-b`) may drop its commit of
`seldon_events.jsonl` before the cut-over. The observed-stop line written under the stop is carried into the
common store and sealed to `refs/seldon/events`. Any other dirty path still refuses the cut-over, and so do an
untracked store and an `MM` store. This takes effect once this task has merged and factory's seldon pin includes it.

## Not done, by the task's instruction

- `dispatch once` commits nothing under a stop.
- No repository was cut over.
- No file in another repository was edited.
- There was no merge, push or `seldon cc complete`. The dispatcher does those.
