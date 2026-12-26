# RESULT: SEL-323, a project whose event store git ignores keeps what its sessions record

**Done: Part A.** When a session merges, the event lines in its worktree's ignored store now reach main's store before the worktree is removed. `seldon events
cut-over` accepts a store git ignores. A new command lists what was lost before.

**Nothing has changed in arnold.** It needs a seldon release that holds this change, then the commands below.

**Before arnold cuts over, one thing is Brock's to decide.** The cut-over pushes arnold's whole event store to its GitHub repository, and the store holds one live
credential value. See "What the cut-over would push".

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-26_SEL-323_a_project_whose_event_store_git_ignores_keeps_what_its_sessions_record.md`, with ADDENDUM 01.
**Failure class:** none (no class holds .gitignore or seldon/core/event_ref.py) | seen before: first | cause: arnold's `.gitignore` line `*.jsonl` ignores `seldon_events.jsonl`, so a session in a worktree writes to a store of its own that no merge carries and the worktree's removal deletes (record: arnold seldon_events.jsonl event 1d2db271-caf3-4863-8e5b-6194c480164b, `merge.discarded_ignored`) | change: removes the cause | sfv: unclassed
Recall used: seldon:AD-040-R1, seldon:AD-038-R25, seldon:2026-12-25_SEL-307_filing_cb542863_is_answered_a_task_registered_by_a_session_whose_branc_RESULT, seldon:LESSON-003, seldon:LESSON-004

## The cause holds

In a temporary repository that ignores the store, a session registered a task in its worktree, its branch merged and the worktree was removed. The graph held the task
and main's store had no creation event for it (`docs/evidence/ignored_event_store/red_on_main.txt`).

## What changed

- **A merged finish carries the lines first,** before it writes any event of its own. It records them as `kept_events_reconciled` with outcome `merged`. The sweep does
  the same for a worktree whose finish could not.
- **If a line cannot be carried, the worktree stays.** The finish says why, in `merge.event_lines.why`.
- **A tracked store behaves as before.**
- **The cut-over takes an ignored store.** `--dry-run` says that git ignores it and that the push sends its lines for the first time. An untracked store that git does
  not ignore is still refused.
- **`seldon events uncreated`** lists the tasks with no creation event and prints the `seldon artifact adopt` command with their ids. It writes nothing. A creation that
  is still in a worktree is listed apart, because adopting it too would create the task twice. `adopt` needed no change.

Three things the task did not ask for, each needed by the above:

- **`cut-over --back`** puts an ignored store back as an ignored file. Before, its commit would have claimed to hold a file it did not.
- **A clone that has not fetched the ref** still refuses to start a second store. It knew this from the file's history, which an ignored store lacks, so it now also
  reads the cut-over's commit.
- **A kept worktree of an ended task** stays while its ignored store holds lines main lacks.

## arnold, read only

| Reading, 2026-12-26 19:00 to 19:50 UTC | Count |
|---|---|
| Tasks with no creation event | 33 (35, less the 2 repaired by OODA-614) |
| Of these, launched | 30 |
| Lines `adopt` would append | 404: 33 creations, 371 links |
| What a replay of the store lacks against the live graph | 33 nodes, 371 links |

The last two rows agree, so the repair covers everything found missing. The replay also makes 8 `BuildRun` nodes the live graph does not hold. That is a different fault,
and nothing here touches it.

The evidence leaves out arnold's task names, because arnold is private and this repository is public.

## What arnold runs, in order

In a shell. Steps 4 to 6 need a time with no session in flight.

1. See that the current release holds the commit `fix(SEL-323): a project whose event store git ignores keeps what its sessions record`:
   `python -m seldon release status`
2. Stop new launches:
   `echo "SEL-323 cut-over" > /Users/brock/GitHub/arnold/.seldon/DISPATCH_STOP`
3. Wait until this shows no launch in flight:
   `cd /Users/brock/GitHub/arnold && seldon dispatch status`
4. List the lost tasks again, since the ids may have changed:
   `seldon events uncreated --project-dir /Users/brock/GitHub/arnold`
   Run the `seldon artifact adopt ... --dry-run` command it prints. Then run it again without `--dry-run`.
5. Check the repair. Only the 8 `BuildRun` rows should be left:
   `seldon events replay-check --project-dir /Users/brock/GitHub/arnold`
6. Once the push is decided (next section):
   `seldon events cut-over --project-dir /Users/brock/GitHub/arnold --dry-run`
   `seldon events cut-over --project-dir /Users/brock/GitHub/arnold`
7. Start launches again:
   `rm /Users/brock/GitHub/arnold/.seldon/DISPATCH_STOP`

Steps 1 to 5 and 7 can go ahead without step 6. The merged finish already keeps the lines, so the cut-over can wait.

## What the cut-over would push

- **The branch,** with one commit that changes `seldon.yaml`.
- **`refs/seldon/events`, which arnold's remote does not have today:** the whole store, 21,055 lines and 29.2 MB (about 5 MB compressed), and each later seal. It holds the
  text of arnold's documents, tasks and session records. arnold's repository is private.
- **One credential.** `python -m squiddy.secret_scan` finds a value from `.env` in 23 lines. The same value is already in 6 tracked files on arnold's `origin/main`, so the
  push adds copies and is not the first exposure. Store lines are never removed (AD-040-R4), so changing the credential is the remedy, and it is due whether or not
  arnold cuts over.

## The hypothesis

| Would refute it | Seen |
|---|---|
| A merged session's registered task has no creation event on main | No: exactly one, by a real pass, merge and removal |
| A line is written twice | No: a second sweep adds nothing |
| A tracked store's finish changes | No: nothing is read or recorded there |

These are temporary repositories. **The number to watch** is the count `seldon events uncreated` gives for arnold. After the repair it should be 0 and stay 0.

## Tests

- **Red first:** the merged-session test and the cut-over test were run on main and failed. The other new tests were not run there.
- **The new file** (12 tests), **the two other acceptance files** and `test_sel096_store_placement.py` pass on the committed code.
- **18 neighbouring test files pass,** with one test skipped: the store's ref and withdrawn lines, kept events, sweeps, adopt, parallel and serial dispatch, returns. Seven
  of them ran just before the commit. Only comments, docstrings and a line break in a string changed after that.
- **The whole suite was not run.**

**Files outside Touches:** `seldon/core/adopt_node.py` (the listing, beside `adopt`) and `seldon/core/events.py` (the clone's refusal).

## Found, not fixed here

- **A check-in session's worktree** is removed when it holds no commit (`_cleanup` in `seldon/commands/dispatch_ooda.py`). In a project with an ignored store its event lines
  go with it. The cut-over ends this for arnold.
- **AD-040 ADDENDUM 02** describes the cut-over of a tracked store only. The command's help and `--dry-run` describe both cases.
