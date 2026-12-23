# AD-034 ADDENDUM 48: a task's scratch is bound to its task

**Date:** 2026-12-23. **Status:** Accepted. Decided in the task that builds it, SEL-283
(`cc_tasks/2026-12-23_SEL-283_filings_22a2f64a_and_36081464_are_answered_a_tasks_scratch_has_an_owner.md`, filed by
factory OODA-547). The operator may override it afterwards.
**Answers:** factory filings `36081464` (2026-12-05) and `22a2f64a` (2026-12-21, with its ADDENDUM 01).
**Adds:** AD-034-R68. **Amends:** nothing.
**Reads, does not amend:** AD-034-R54 and ADDENDUM 26 (what lets a finished task's tree go; only `git branch -d`
deletes a branch); FRICTION-002 Part B (a task that ended unmerged keeps its tree and branch).
**Code:** `seldon/core/dispatch.py` (`make_scratch`, `scratch_refusal`, `remove_scratch`, `working_directories`),
`seldon/commands/dispatch_worktree.py` (`sweep_scratch`, `sweep_stale_kept`, `sweep_after_merge`), `seldon/commands/dispatch.py`
(`_scratch_env`).
**Tests:** `tests/test_a_tasks_scratch_goes_when_its_task_ends.py`.
**Evidence:** `docs/evidence/task_scratch/` (`red.txt`, `green.txt`, `dry_run.md`).

## 1. Why

A dispatched session copies trees into the shared temporary folders, and nothing removed them. On 2026-11-18 57 GB of
such copies stood on the disk when three hazbrief sessions were stopped for space (filing `36081464`, item 2). On
2026-12-21 the volume fell to 2.1 GB free with finished tasks' copies still there (factory DIAG-035). The dispatcher
gave a launch no folder, so no record said whose a copy was. Four worktrees had a second form of the fault: their
launch left no finish record, and both sweeps read only trees that have a finish or a `worktree_kept` record.

## 2. Prior art

### External

- **systemd.exec, `PrivateTmp=`**: a service gets its own temporary directory, removed when the service stops.
  *Followed:* the folder belongs to the launch, and no age or size decides. *Departed from* in when it goes: a task that
  ended unmerged keeps its folder with its tree, as evidence, until the task ends. From memory; requires verification.
- **Bazel, `TEST_TMPDIR`**: a private directory per test, named to it in the environment. *Followed:* `TMPDIR` names
  it. From memory; requires verification.
- saved receipt: 54cc6da4d084df59

  That search of the two graphs returned rows that match its words. By the lines it printed, none is about giving a
  process its own temporary directory.

### Internal

- AD-034-R54 (SEL-112) and `sweep_stale_kept`: a tree goes by its task's state, never by age. *Followed.*
- Filing `22a2f64a`, ADDENDUM 01: a clone's newest file time misleads, because git refreshes the objects it shares by
  hard link. *Followed:* nothing here reads a file's time.
- SEL-101 (`events.HOLDER_ROOT`): a path that follows `TMPDIR` differs between processes. *Followed:* the store lock's
  record does not move with this change.
- saved receipt: 07f5efcfb8432edc

## 3. Ruling

- <a id="AD-034-R68"></a>**AD-034-R68. A launch has its own scratch folder, and it goes with the launch's worktree.**
  1. The dispatcher makes `~/.seldon/tmp/<task code>-<first 8 characters of the session id>` before a task's session
     starts, sets it as the session's `TMPDIR`, and records its path on `dispatch_launched` as `scratch`. A folder that
     cannot be made is recorded as `scratch_error`, and the session uses the shared one as before.
  2. A sweep removes the folder when the launch's worktree is gone, and either the launch landed on main or its task
     has ended (`completed`, `superseded` or `withdrawn`). A task that will run again keeps its folders. Each removal
     is a `scratch_removed` record.
  3. Only a path a launch recorded is removed, and only while it is a real directory of this user's, directly in the
     scratch home. A link, or a path that resolves elsewhere, is refused and named.
  4. A worktree that a launch named, with neither a landed finish nor a `worktree_kept` record, is read once its task
     has ended. It stays, with its reason, when it holds a modified tracked file, an untracked file or a commit not on
     main, when a live lease names it, or when a process works in it. So does one whose processes cannot be read.

  **The number that shows this worked:** the folders the scratch sweep would still remove after a pass has run, read by
  `docs/evidence/task_scratch/tools/dry_run.py`. Expected: zero in every repository whose dispatcher is on.

## 4. What follows from it

- **Why not under `/tmp`.** Every user can write there, and the system removes what is old there, while a kept task's
  folder must last as long as its tree. `~/.seldon` already holds the releases.
- **The path is short.** It is 41 bytes on this machine, against 49 for the `/var/folders/.../T/` it replaces. A Unix
  socket path holds 104 (`sun_path`, the macOS SDK's `sys/un.h`).
- **What else reads `TMPDIR`.** Python's `tempfile` and pytest's run folders follow it, so a test run inside a session
  leaves its folders in the session's own. The CLI keeps a `TMPDIR` it was given (its Bash wrapper sets one only when
  there is none). Seldon's write guard and its store lock do not read it. The launch's disk check (c12) reads the free
  space of the worktree's volume, which also holds the scratch home here.
- **macOS's `mktemp` does not follow it.** Without a template, `mktemp`, `mktemp -d` and `mktemp -t` use the user's
  `/var/folders` folder whatever `TMPDIR` says. The protocol gives the form that does.
- **A tree with no finish is judged more strictly than a kept one.** For a kept tree somebody recorded what the session
  left; here nobody did, so an untracked file may be the only copy of a RESULT (squiddy's SQ-206 tree holds one).
- **The working-directory test.** With its supervisor and lease gone, only the machine can say that a session still
  runs. The CLI's working directory is its worktree, and `lsof` lists it. That takes about 0.6 s, and only when such a
  tree would otherwise go.

## 5. What it does not cover

- What a session writes to `/private/tmp` or `/var/folders` by name. The protocol tells it not to. No sweep guesses an
  owner from a name or an age.
- What is there today: no launch recorded it.
- An OODA session (`ooda`, AD-038-R16). It writes no `dispatch_launched`, and `dispatch_ooda` removes its own tree.
- A launch with no finish and no worktree on record. Nothing says that its session ended, so its folder stays, and each
  pass names it.
- How much a running session writes. The disk ceiling still decides that.
