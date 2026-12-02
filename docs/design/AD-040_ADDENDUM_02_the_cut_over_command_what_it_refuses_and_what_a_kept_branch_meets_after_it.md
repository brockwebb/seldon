# AD-040 ADDENDUM 02: the cut-over command, what it refuses, and what a kept branch meets after it

**Date:** 2026-12-02. **Status:** Accepted. Written by SEL-103
(`cc_tasks/2026-12-02_SEL-103_seldons_event_store_cuts_over_to_the_common_directory_and_its_ref.md`), AD-040 section 7
plan step 2. **Extends:** AD-040-R5 (how the cut-over is made) and section 8 (how it is reversed). No new ruling.
**Code:** `seldon/core/event_ref.py` (`cut_over`, `cut_over_plan`, `CutOverRefused`), `seldon/commands/events.py`
(`seldon events cut-over [--back] [--dry-run]`). **Test:** `tests/test_sel103_cut_over.py`. **Evidence:**
`docs/evidence/sel103/`.

## 1. The command

`seldon events cut-over`, run in the primary checkout:

1. takes the pass lease without waiting (a held lease is refused, naming its holder and the stop file to set);
2. refuses, naming each reason found: the placement is already `common_dir`; the checkout is not on `dispatch.branch`;
   the tree is not clean (untracked files count); a per-worktree lease has a live holder (a session in flight); a
   linked worktree holds store lines main's store lacks (section 3);
3. under the tracked store's lock: seals the tracked file's bytes to `refs/seldon/events` with `event_ref.seal` (so a
   repository whose ref already exists cuts over only if the file is an append to the ref's blob), copies the bytes to
   `<git common dir>/seldon/events.jsonl` (written to a temporary name, fsynced and renamed; a common-directory file
   already there must be a prefix of the tracked file, as one left by an earlier `--back` is), writes
   `placement: common_dir` into seldon.yaml's `event_store:` block (a text edit, so the file's comments are kept, read
   back before going on), drops the store's `merge=union` line from `.gitattributes`, and removes the file from the
   index and the tree;
4. makes ONE commit of those three paths, through the hooks, whose message names the ref and the commit it sealed;
5. carries any straggler (below) into the common store and seals again;
6. declares the fetch refspec (`project_new.refspec_step`) and pushes the branch and the ref by name.

A push that fails leaves the commit made and exits 1 with the two commands that finish it. `--dry-run` prints the
steps and writes nothing.

`--back` (section 8): the same lease and readiness checks with the placements swapped; under the common store's lock it
seals the store, writes the ref's blob as `seldon_events.jsonl`, sets `placement: working_tree`, restores the union
line, and commits the three paths in one commit naming the ref and its commit. The ref is kept. The common-directory
file is left where it is and is no longer read, so a later cut-over finds it a prefix of the tracked file.

## 2. The straggler

A writer resolves the store's path (`events._events_path`) before it takes the store's lock. One that resolved the
tracked path before seldon.yaml changed, and waited on the lock the cut-over held, re-creates the tracked file when the
lock frees: `_open_locked` opens with `O_CREAT` and re-opens when the locked inode is not the one at the path. Such a
line is never dropped (AD-040-R4): after its commit the cut-over appends any re-created tracked file's bytes to the
common store under its lock, removes the file and seals again. `--back` does the converse: bytes the common store gained
after the copy are appended to the tracked file, and the pass commits them as its own lines. The test
`test_a_straggler_append_to_the_tracked_path_is_carried_into_the_common_store` makes such an append after the commit.

## 3. Kept worktrees

Under `common_dir`, `reconcile_kept_events` withdraws a terminal task's lines in place and carries nothing from a
branch's tracked file (ADDENDUM 01 section 1: "nothing to carry"). A tree kept before the cut-over whose tracked file
holds lines main's store lacks would therefore keep them out of the store for good. The cut-over refuses while any
linked worktree holds such lines (`kept_events.worktree_lines` and `missing_from_main`, the same reading `seldon
dispatch reconcile-kept` makes) and names `seldon dispatch reconcile-kept <task>` as the way through.

Seldon's reading on 2026-12-02 (`docs/evidence/sel103/kept_trees.txt`, made by `kept_trees.py` with the cut-over's own
function `event_ref.kept_trees`): 21 linked worktrees, 0 lines main's store lacks.

A second thing a kept branch meets: a branch that changed `seldon_events.jsonl` since its merge base cannot be rebased
onto a main that removed the file without a modify/delete conflict on it. Its lines are already in the store (the
refusal above), so the resolution is to drop the branch's change to the file (`git rm seldon_events.jsonl` during the
rebase). The merge round does not yet do that by itself: a re-gate or redrive of such a branch after the cut-over is
a merge block naming the store, which AD-040 section 8 counts as a reading against the decision. Seldon's reading on
2026-12-02 (the same file): 8 of 21 kept branches change the store. The cut-over does not refuse on them (their
lines are in the store, and a refusal would hold the cut-over on trees that may never be merged); it names them in its
output, with the resolution, so a later block on one is recognised for what it is.
