# RESULT: SEL-283, a dispatched task's scratch has an owner and goes when its task ends

**Both filings are taken up, here.** From the first release with this change, each dispatched session gets a temporary
folder of its own, and the dispatcher removes it with the session's worktree. A worktree whose launch left no finish
record is now read too. Nothing that exists today was removed.

Recall used: seldon:2026-12-14_SEL-254_filing_531b869c_is_answered_a_key_under_a_name_seldon_does_not_list_is_not_inherited_by_a_dispatched_session_RESULT, seldon:2026-12-04_SEL-135_a_landed_merges_worktree_is_swept_and_a_failure_after_the_session_does_not_lose_its_finish_RESULT, seldon:LESSON-003, seldon:LESSON-004

**Failure class:** kind:session_stop:disk_ceiling | seen before: 9 (hazbrief-mcp:HB-197, hazbrief-mcp:HB-198, hazbrief-mcp:HB-199, factory:FAC-271, squiddy:SQ-219, squiddy:SQ-219R, factory:FAC-459, squiddy:SQ-245, ...) | cause: the dispatcher names no scratch folder for a launch and its sweeps read only worktrees with a finish or a kept record, so a session's copies outlive its task and the volume runs low (record: seldon cc_tasks/2026-12-05_filing_from_factory_a_dispatched_session_s_copies_in_the_temporary_fol.md, "What factory saw", item 4) | change: removes the cause | sfv: none (a resource guard stopped a session on a nearly full volume: no state of the pipe)

**Addenda read:** this task's ADDENDUM 01 and 02, filed after the first launch (see "Landed"), and the filing's ADDENDUM 01. **Model calls from code:** zero.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What changed

- **A folder per launch.** The dispatcher makes `~/.seldon/tmp/<task code>-<session>` (this task's would be
  `SEL-283-1c61502e`), sets it as the session's `TMPDIR` and records it on `dispatch_launched`. If it cannot be made,
  that is recorded and the launch goes on with the shared folder.
- **It goes with the worktree.** Once the worktree is gone, the folder is removed if the launch landed on main or its
  task has ended. A task that will run again keeps its folders. A running session's folder stays.
- **Only a recorded path is removed.** A link, or a path outside the scratch home, is refused and named.
- **A worktree with no finish** is read once its task has ended. A modified file, an untracked file, a commit not on
  main, or a process working in it keeps it, and the pass says which.
- **The session protocol** now says that scratch goes in `$TMPDIR`.

The decision is AD-034-R68, in AD-034 ADDENDUM 48, with its pending register record.

**Two choices to know about.** The folders are under `~/.seldon`, not `/tmp`, because the system deletes what is old in
`/tmp` and a kept task's folder must last. And macOS's `mktemp` ignores `TMPDIR` unless its template names it (measured
here), so the protocol gives the form that works.

## The dry run today

Over the nine repositories with a dispatcher (`docs/evidence/task_scratch/dry_run.md`), one worktree would go:
ai-readiness-kg's `virtual-zooming-harp`, which the old sweep would remove too. No folder would go, since none is
recorded yet.

Of the four trees with no finish, two (factory's FAC-189 and OODA-200) are already off the disk. The other two are now
read and stay: factory's OODA-133 tree has 1 commit that main lacks, and squiddy's SQ-206 tree has 3.

## Tests

| Check | Result |
|---|---|
| New tests on the code before the change (`red.txt`) | 24 failed, 8 passed |
| The three files of the acceptance check (`green.txt`) | 64 passed |
| All 141 test files that use the dispatcher's launch, finish or sweep, those three included | 2,531 passed |

One of the 2,531 (`test_a_project_with_no_dispatch_block_is_left_alone`) failed first, because `seldon/` held
uncommitted changes and it reads that word in the output. It passed once they were committed.

The 8 that passed before test the folder helpers, which the red run was given so that it failed on behaviour and not on
missing names, or cases where nothing should be removed. The full suite was not run here. The merge gate will be a full
one, because `tests/conftest.py` changed.

**Three files outside the task's Touches changed.** `tests/conftest.py` keeps tests out of the real `~/.seldon/tmp`. The
serial transcript test and its fixture were re-recorded, because launches now record a folder. The new fixture equals
the old one once exactly those additions are removed (`docs/evidence/task_scratch/transcript_check.txt`).

`seldon decision check` is clean. `seldon prior-art verify` reports problems only in ADDENDA 14, 19 and 22, none in
this one. The two external sources, systemd's `PrivateTmp=` and Bazel's `TEST_TMPDIR`, are cited from memory and marked
as needing verification: no held copy exists and this task had no network.

## Landed (ADDENDUM 02)

**This launch lands the kept branch, with one change: each test now has its own scratch home.** The work was not on
main (`git cherry` showed all seven commits missing). All seven were cherry-picked in order with no conflict. AD-034
ADDENDUM 48 was still unused, and the serial transcript passes as it was recorded, so nothing was renumbered or
re-recorded.

**Failure class:** test:seldon:tests/test_sel086_part_a.py | seen before: 1 (seldon:SEL-283) | cause: the branch's `_isolated_scratch_home` fixture gives every test of a worker one scratch home, so a test whose project has no `seldon.yaml` fails when an earlier test made a launch folder (record: logs/dispatch/twinkling-leaping-adleman.gate.log:126) | change: removes the cause | sfv: none (a test fixture shared between tests)

**The two gate reds classed `flake` were an order dependence, not chance in the code under test.** The failing test's
project has no `seldon.yaml`. The folder sweep reads that file only when the scratch home exists, and any earlier test
on the same worker that made a launch folder left it there. Run alone, the test always passed, which is why the class
read `flake`.

**The change** is in `tests/conftest.py`, already named above as outside Touches: the home is numbered per test
(`_h12/scratch_home`). The new test is in its own file, `tests/test_each_test_gets_its_own_scratch_home.py`, also
outside Touches, because this task's test file sets a home of its own and would hide the shared one.
`tests/test_sel086_part_a.py` and `sweep_scratch` are unchanged.

| Run, random order off unless said | Before the change | After it |
|---|---|---|
| The new test, two cases in one process | 1 failed, 1 passed | 2 passed |
| A test that makes a launch folder, then the test the gate failed on | 1 failed, 1 passed (the gate's error) | 2 passed |
| The new file and ADDENDUM 01's three, in that order | not run | 45 passed |
| The same four files in reverse | not run | 45 passed |
| The acceptance check (random order on) | not run | 64 passed |

The runs are in `docs/evidence/task_scratch/red_shared_home.txt` and `green_home_per_test.txt`.

**Other tests that depend on the home:** none found. I ran the ten test files that name the merge finish or the sweep
with every test's home made beforehand. One of 175 tests failed, and it is the one the gate failed on. It now always
starts with no home. The full suite was not run here; the merge gate runs it.

## What stays uncovered

- A copy written to `/private/tmp` or `/var/folders` by name. The protocol says not to; nothing sweeps it.
- Everything that is there today, since no launch recorded it.
- The dispatcher's own OODA sessions (`ooda` in `seldon.yaml`), which record no launch. Factory's OODA tasks are
  ordinary tasks and are covered.
- A launch with neither a finish nor a worktree on record. Nothing shows that its session ended, so its folder stays,
  and each pass names it.
- How much one session writes while it runs. The disk ceiling still decides that.

## What to watch

After a pass, the dry run should name no folder in any repository whose dispatcher is on. That is not proven on a real
launch yet: the tests drive whole launches with a stand-in for the Claude CLI. The CLI's own code sets `TMPDIR` for its
shell only when it is unset, which I read and did not run.

## For factory

**Title:** the disk report reads the dispatched tasks' new scratch folder
**Spend:** est. 0.3M tokens. Basis: one configuration file, a small change to the script that reads it, and their test.
**Network:** none
**Touches:** scripts/disk_where.yaml, scripts/disk_where.py, tests/test_disk_where_reads_the_holders_outside_the_repositories.py
**Parts:** A 1.0.

Both filings, `22a2f64a` and `36081464`, are taken up by seldon SEL-283. A worktree with no finish record is now
something seldon's sweep reads. Two of the four remain, and both stay for now: your OODA-133's, whose branch has 1
commit that main lacks, and squiddy's SQ-206's, with 3.

From the first seldon release with this change, a dispatched session's `TMPDIR` is its own folder,
`~/.seldon/tmp/<task code>-<session>`, and the dispatcher removes it with the worktree. Your disk report needs a change
for that: `scripts/disk_where.yaml` finds the user temporary folder through `$TMPDIR`. Run inside a dispatched session,
it would read only that session's folder, and it never reads `~/.seldon/tmp`.

1. In `scripts/disk_where.yaml`, under `outside.scratch_roots`, add a root for `~/.seldon/tmp`. Its entries are named by
   task code (`SEL-283-1c61502e`), as the report's matching expects. A missing folder should read as empty until the
   first launch makes it.
2. Read the user temporary folder from `getconf DARWIN_USER_TEMP_DIR` instead of `$TMPDIR`, so that the report is the
   same inside and outside a session. The script knows only `path` and `env` roots, so it needs a third kind.
3. Keep FAC-527's rule for copies outside the worktree, and name `$TMPDIR` as the place for them. A copy written to
   `/private/tmp` by name still has no owner.
