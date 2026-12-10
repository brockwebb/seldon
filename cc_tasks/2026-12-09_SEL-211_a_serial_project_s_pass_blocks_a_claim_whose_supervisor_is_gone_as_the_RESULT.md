# RESULT: SEL-211, a serial project's pass blocks a claim whose supervisor is gone, as the parallel pass does, so its queue moves again within one pass

**Done.** Before this change, a serial pass treated any `in_progress` dispatcher claim as the claim in flight and
never asked whether its holder was alive. It now ends an in-place claim whose holder is gone in the same pass, using
the finish `_reap_stale` already gives worktree and lane tasks. Then the reconcile commits the dead launch's store
lines, and the candidates are evaluated on a clean tree. Over SQ-206's planted state the base code refused both
candidates `dirty_tree` in two passes out of two. The changed code blocked the task `holder_gone` in the first pass,
committed its lines and launched the next candidate. The replay over the record gives the same result for squiddy
on 2026-12-09: 1 pass instead of 55. The five other dead supervisors on record are unchanged.

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-09_SEL-211_a_serial_project_s_pass_blocks_a_claim_whose_supervisor_is_gone_as_the.md` (no addenda).
**Recall used:** seldon:AD-037-R30, seldon:2026-12-03_SEL-114_a_dispatcher_process_runs_one_promoted_release_of_seldon_from_start_to_finish_and_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass_RESULT, seldon:AD-038-R40. R30 and SEL-114's `test_sel114_supervisor_lost.py` fixture (a real session that dies at its merge) shaped the landing test. AD-038-R40 is why the lane branch's in-place claims get the same reap.
**Spend:** 197,913 tokens at `part_complete` Part A (est. 0.6M), wall 1,278.5 s.

**Failure class:** kind:refused:dirty_tree | seen before: 5 (seldon:SEL-153, factory:FAC-321, factory:FAC-330, seldon:SEL-206, factory:FAC-339) | cause: in a project whose pass is serial with no coordination lane, a pass takes any dispatcher claim the graph holds `in_progress` as the claim in flight and never asks whether its supervisor is alive, so after a supervisor dies no pass reconciles and every candidate is refused `dirty_tree` (record: seldon docs/evidence/diag004/relaunch/episode_9_squiddy.txt; reproduced in docs/evidence/serial_dead_claim/step1_base_two_passes.txt) | change: removes the cause | sfv: none

## Part A

1. **The test first, and it was red.** The test is `tests/test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone.py`,
   built on `tests/dispatch_scaffold.py`. A real serial pass claims the task, commits its launch and records the
   CLI's worktree. `dispatch_worktree_named` is appended and not committed, and the holder dies there: a stand-in
   `_run` raises after the `init`, with no `EXIT=` line. The claim then names PID 999999. `_launch_inplace` leaves no
   worktree lease, because the in-place holder holds the pass lease instead. Two candidates follow it.
   **Base code, two passes** (`docs/evidence/serial_dead_claim/step1_base_two_passes.txt`, by
   `tools/observe_two_passes.py`): each pass ended `nothing_eligible` with `claim_in_flight: true`. Both candidates
   were refused `dirty_tree` (`c6,c7`, dirty `seldon_events.jsonl`). There was no `dispatch_finished`, the stuck file
   was `{}` and the named line stayed uncommitted. That matches the prediction in every field. squiddy's refusals also
   named c2, which comes from squiddy's own tasks. On the base code the new file went 7 failed, 1 passed
   (`red_on_base.txt`). The one that passed is the live-holder control, as it must.
2. **The assertions.** After one pass, the task is `blocked` with exactly one `dispatch_finished` `holder_gone`. That
   finish names the dead holder, the worktree, the branch and the child session from the record. The worktree and
   branch are kept, the named line is committed, the first candidate is launched and nothing is refused `dirty_tree`.
   A second pass adds nothing. A session that finished green before its holder died (exit 0, RESULT committed, Stop
   gate passed, holder died at its merge) is landed under AD-037-R30: one `supervisor_lost`, `merged`,
   `finished_by: pass`, `completed`. The controls cover claims the proof cannot speak for:
   - A live holder holds the pass lease flock from another process. The pass gets `lease_held`, and HEAD, the claim,
     the store and the uncommitted line are all unchanged.
   - A claim made by this process is left in flight.
   - A claim made on another host is left in flight.
   - A holder that is not a `dispatcher:<host>:<pid>` id is left in flight.
   - A caller that does not hold the lease, or has none, changes nothing.

   After the change the file went 8 passed (`green_after.txt`).
3. **The change.**
   - `seldon/commands/dispatch_worktree.py`: the finish inside `_reap_stale` is extracted unchanged into
     `_end_dead_holder`. It covers the `holder_gone` finish, the block, `lost_landing` and `land_lost`, the notifier
     and the kept worktree. `_reap_stale` now calls it, so there is one finish and no second copy.
   - New `inplace_holder_gone` (the proof), `_inplace_launch` (the dead launch's child session, worktree and branch,
     read from the record) and `reap_dead_inplace`. The last one sorts the claims with `_classify`, passes only the
     in-place ones to the proof and finishes each dead one through `_end_dead_holder`.
   - `seldon/commands/dispatch.py` `_pass`: in the no-lane branch, a claim found in flight is checked once before
     `claim` is settled, and `claim` is then read again. In the lane branch, the in-place claims are checked after the
     lane reap. A pass that finds no claim runs exactly the queries it ran before.
   - No lease file or worktree is released or deleted. No refusal, gate, alarm, setting or `_stuck` behaviour changed.

   **The proof the serial case uses, and why it cannot call a live session dead.** It uses the pass lease's flock,
   not a PID and not an age. `worktree_holder_alive` decides by the flock wherever one is held. An in-place holder
   (`_launch_inplace`, serial or exclusive) holds the pass lease, an `fcntl.flock`, from its claim through its finish,
   and the kernel drops a flock when its holder dies. So when this pass holds the flock (the lease body names this
   PID) and finds an in-place claim made on this host by another process, the claimant no longer holds the lock it
   had for its whole run. A live holder still holds the flock, so no other pass can run beside it: `D.Lease` raises
   `LeaseHeld` and the pass changes nothing (the live control). Each case where the flock cannot speak for the claim
   is left in flight:
   - A claim made by this process.
   - A claim made on another host.
   - A holder id that does not parse.
   - A worktree task, which a lease of its own names and `_reap_stale` judges by that lease's flock.
   - Lane claims caught between claim and lease. `_start_claimed` writes the lease before the pass lease is
     released, so these are always seen with their lease.

   The PID is never read for liveness, because after a restart the number may belong to another process.
   **Known limits:**
   - If the host name changes across a restart, the claim is left as before. That errs toward the stall, not toward
     blocking a live session. squiddy's name survived the 2026-12-09 restart: the redrive's own claim names
     `HexagonMBP.local`.
   - An in-place session's process group is not recorded anywhere, so if a holder were killed alone and its session
     outlived it, the pass could not signal that session (`orphaned_session_terminated: false`). The task is still
     blocked and its worktree kept. A restart, the case on record, kills both.
   - A worktree task left `in_progress` in a serial project with no lane (possible only after `max_parallel` is
     lowered from above 1 to 1) is still the claim in flight, as before. This task is scoped to in-place claims.
4. **The serial transcript.** `tests/test_dispatch_serial_transcript.py` passes unchanged and nothing was re-recorded.
   The transcript has no claim-in-flight pass with a dead holder, and a pass with no claim runs the base code's
   queries.
5. **The replay over the record** is in `docs/evidence/serial_dead_claim/replay.md` (output `replay_output.md`, script
   `tools/replay.py`, read-only over the nine repositories). As predicted, squiddy's SQ-206 is blocked `holder_gone`
   at the 14:15:56Z pass. `inplace_holder_gone`, run on the recorded claim `dispatcher:HexagonMBP.local:73184`,
   returns True. R30 would not land it (no `EXIT=` line). The five in seldon and factory are unchanged.
   **A correction to the prediction's reason:** factory's pass is serial with a coordination lane, not parallel. Its
   three deaths are unchanged because each was a lane task under a worktree supervisor, which `_reap_stale` already
   judged.
6. **The number that shows it worked.** For every `dispatch_finished` `holder_gone` or `released_unfinished`, and
   every hand block that names a lost supervisor, in a serial project's store: the seconds from the last `timestamp`
   in the launch's segment of its session log to the event that ended the claim. `tools/replay.py` reads it from the
   stores (column "step 6"). It adds no event, alarm or setting.
   - **Baseline:** SQ-206, 17,267 s (14:06:19Z to the hand's block at 18:54:06Z), with 55 passes refusing over 16,666 s.
   - **Predicted after:** about 577 s, ended in the first pass after the death.
   - **Divergence:** the task predicted at most one poll interval (300 s). That holds in passes but not in seconds
     from the last line when the death is a machine restart, because no pass can run while the machine is down. The
     first fire came 417 s after the 14:08:59Z boot. seldon's parallel pass read 483 s and 489 s for the same restart.
     This is a correction to the reading's bound, not a refutation: the hypothesis was 55 passes to 1, and the plant
     and the replay both give 1.
7. **For factory** is below.

## Checks

- `check: python -m pytest tests/test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone.py -q -p no:cacheprovider`: 8 passed in 79.20 s, exit 0 (run through `python -m dotenv -f .env run --`).
- `check: python -m pytest tests/test_dispatch_serial_transcript.py -q -p no:cacheprovider`: 2 passed in 56.76 s, exit 0.
- `check: test -f docs/evidence/serial_dead_claim/replay.md`: exit 0.
- Neighbouring tests, run at `-n 6`:
  - The transcript, SEL-114, SEL-054 launch path, SEL-113, SEL-145, lane-prefix, SEL-062 B and SEL-083 files: 80 passed.
  - `test_dispatch.py` and `test_dispatch_parallel.py` with `-k 'stale or reap or holder or claim or lease or in_flight'`: 12 passed.
  - The files that plant `in_progress` claims (`test_dispatch_launch.py`, SEL-008, both SEL-034 files, FRICTION-001, SEL-096): 93 passed.

  Their planted claims name hosts `h`, `host` and `elsewhere`, which the proof leaves alone.

## For factory

Answers to filing `3ecfeeb6`, "a serial project's dead supervisor is never reaped and its launch lines refuse every
task dirty_tree":

1. **Is a serial project's dead supervisor now found?** Yes, in the first pass that runs after its death. The proof
   is the pass lease's flock. An in-place holder holds that lock for its whole run, so a pass that holds the lock and
   finds an in-place claim made on this host by another process knows that process is gone. The PID is never used.
   That pass blocks the task `holder_gone`, or lands it under AD-037-R30 if its session had finished green, and
   keeps its worktree and branch. The same pass then commits the dead launch's store lines and evaluates the queue
   on a clean tree. The rule covers serial projects with no lane (squiddy, hazbrief-mcp, ai-readiness-kg,
   icsp_notebook, arnold, aacps-ai-policy, critical-thinking-ai). It also covers in-place claims in factory's lane
   branch, where a worktree or lane task was already reaped.
2. **Is a `dirty_tree` streak behind a claim recorded anywhere new?** No. A dead claim now lasts one pass, so the only
   streak that can stand behind a claim is one behind a live session. `_stuck` leaves that silent by design: the
   session dirties the tree. Neither step 1 nor step 5 showed otherwise. The last-pass record (`claim_in_flight`,
   `refused`) still shows each pass's reading, as before.

Nothing for factory to do. The change reaches every consumer through the next promoted release of seldon.
