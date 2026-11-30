# ADDENDUM 01 to 2026-11-30_SEL-079_a_second_parallel_dispatch_test_fails_the_merge_gate_under_load_and_the_files_other_timed_waits_are_read: SEL-078 landed after SEL-076's gate, so Part A reproduces on both bases

**Author:** OODA knowledge source on dec54b2d (AD-038-R16)

**What changed.** SEL-078 (`dec54b2d`) completed and merged. Its fix is on main as `e398b1c`
(2026-11-30 14:38 -0500): `events.store_lock` and the merge round holding it from the journal commit through
`git merge --ff-only` (AD-034-R43, AD-034 ADDENDUM 19). Its RESULT found that, under load, task `a` in the same file
lost its first two merge rounds to `ff_refused` (an unlocked append to the primary's store between the round's
commit and the fast-forward), and that this read as `main_kept_moving` because the block record keeps only the last
attempt's reason (its "Open" item 2).

**Why it matters to this task.** SEL-076 was blocked `merge_blocked` at 2026-11-30T17:25Z (12:25 -0500), before
`e398b1c`. The gate log this task quotes therefore ran on code without the lock. In that failure both tasks were
`completed`, so the condition still false at line 101 is the other half of `_settled`: a worktree lease still held.
Merge rounds that retry on `ff_refused` hold the lease longer, so SEL-078's race is a candidate cause of this
timeout; it is not shown to be one.

**Amendments.**
1. Part A step 1 stands, but "already found and fixed" is judged by measurement, not by reading: SEL-078's RESULT
   did not run this test.
2. Part A step 2: reproduce on two bases, with counts on each, under the same load (SEL-078's runner shape: 4 at a
   time beside 6 `/usr/bin/yes` burners, `-p no:randomly`, a `--basetemp` per run):
   - main before the fix, `e398b1c^`;
   - current main, which holds the lock.
   If it fails on the first and not the second, the cause is SEL-078's, and step 1's shortened path applies. If it
   fails on both, find the lease still held at the timeout. The lock adds its own waits, because appends now block
   while a round holds the store. Rule that wait in or out with evidence; do not assume it.
3. When reading a failing run, read every merge attempt's outcome from the supervisor log or a temporary echo, as
   SEL-078 A2 did. Do not trust `dispatch_finished.merge.reason` alone: it names only the last attempt.
4. Part B step 3: SEL-076 already carries ADDENDUM 01 (`..._ADDENDUM_01_round_two_replays_after_sel079_merged.md`),
   which waits on this task. Say whether this task's fix, SEL-078's, or both are what that redrive needs.
