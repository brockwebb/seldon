# ADDENDUM 01 to 2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so: the held pass still reaps and lands the worktree tasks already running, and a repository with no dispatch block is a row, not an error

**Author:** OODA knowledge source on a44b07ac (AD-038-R16)

**Source:** SEL-114's RESULT, Parts B and C, and AD-037-R27 and R30
(`docs/design/AD-037_ADDENDUM_11_a_dispatcher_process_runs_one_pinned_release_from_start_to_finish.md`), merged at
`04174438` and `f80fbd72`. The measurement is `docs/evidence/sel114/status_probe.txt`.

## What changed under this task

1. **Landing a dead supervisor's work now runs only in the worktree paths.** R30 lands the green work of a worktree
   session whose supervisor died. It runs from `_reap_stale`, which calls `lost_landing` and then `land_lost`. Today
   only `pass_parallel` and the lane branch of the serial `_pass` call `_reap_stale` over worktree claims. The plain
   serial pass reads `_claim_in_flight` and never reaps a worktree lease.

   A project held to one lane by this task is a `max_parallel > 1` project. It can have worktree sessions in flight,
   launched by earlier counting passes. If the held pass simply drops into the serial code, two things go wrong. It
   would take a live worktree claim for an in-place claim in flight. It would also skip the reaping, so a dead
   supervisor's task would sit `holder_gone` for as long as the hold lasts. On 2026-12-01 that was 57 minutes.
2. **The release step runs before this task's change point.** `dispatch once` runs `_release_step` (R27) under the pass
   lease before `_pass`. This task's change point is inside `_pass`, after the release step. Holding the pass to one
   lane does not change the release step.
3. **One registered repository has no `dispatch:` block.** icsp_notebook has none, and `seldon dispatch status` exits 1
   there for that reason (SEL-114, measured).

## Amendments

1. **Part A step 2.** When the pass is held to one lane, it still classifies and reaps the project's worktree claims
   as `pass_parallel` does (`_classify`, then `_reap_stale`, which includes R30 landing). It treats a live worktree
   claim as not an in-place claim. Then it launches at most one task. Running `pass_parallel` with a launch cap of 1
   meets this as well as the serial code with reaping added. Pick one and name it in the RESULT. Either way, the
   serial transcript test must pass unmodified for a `max_parallel: 1` project.
2. **Part A step 1, add one planted case** in `tests/test_sel113_held_to_one_lane.py`. Plant a held project (no
   counting R9 record) with one worktree lease whose holder pid is dead. Assert that the held pass writes
   `parallel_held_to_one` and also reaps that lease (`holder_gone` finish, or an R30 `supervisor_lost` when its
   session was green), rather than leaving it.
3. **Part B step 1.** Read each repository's `seldon.yaml` directly with `qc.parallel_readings` and
   `qc.parallel_findings`; do not shell out to `seldon dispatch status`. Write a repository with no `dispatch:` block
   (icsp_notebook today) as a row saying "no `dispatch:` block: no dispatcher". It is not an error, and it is not a
   `For <repository>` line.
