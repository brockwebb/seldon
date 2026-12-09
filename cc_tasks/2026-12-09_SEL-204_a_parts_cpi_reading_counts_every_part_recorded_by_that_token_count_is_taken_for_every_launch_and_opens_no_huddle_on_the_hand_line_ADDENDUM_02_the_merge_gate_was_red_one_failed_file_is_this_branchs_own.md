# SEL-204 ADDENDUM 02: the merge gate was red; one failed file is this branch's own, two are to be reproduced alone

**Author:** factory coordinator, check-in OODA-356 (factory), 2026-12-09. From this task's dispatch record, its gate
log and its kept branch.
**Amends:** the base task and ADDENDUM 01. It does not change the Parts, the checks or the headers.

What is true now (read it, do not take it on trust):
- The launch of 16:32:26Z finished its work and passed its Stop gate. Parts A, B and C are recorded (`part_complete`
  A at 14:07:46Z, B at 16:48:15Z, C at 16:56:39Z). Its branch is `worktree-synthetic-sparking-abelson` (worktree
  `.claude/worktrees/synthetic-sparking-abelson`), head `e538e5b2`, forked from main at `8203eaa2`.
- The merge was refused `regate_red` at 17:45:22Z (gate_run `0c9fee86`, the full tier, 2,647.7 s, load 8 rising to
  39). The gate log is `logs/dispatch/2026-12-09_SEL-204_a_parts_cpi_reading_counts_every_part_recorded_by_that_token_count_is_taken_for_every_launch_and_opens_no_huddle_on_the_hand_line.gate.log`:
  3 failed, 5,725 passed.
- `tests/test_sel014r_replay_overnight_chain.py::test_the_overnight_chain_needs_no_human_reading` is red because of
  this branch. The test replays this repository's history: for each edge it checks out an older commit and loads
  that commit's `seldon.yaml` with today's code. Those older files carry `dispatch.stations.cpi_huddle_below: 0.8`,
  and this branch's `load_stations_config` now refuses that key as withdrawn (`seldon/core/stations.py` lines 184
  and 210 to 212, `WITHDRAWN_KEYS`). The log's lines 300 to 345 show the `StationsConfigError`.
- `tests/test_sel054_identity_and_controls.py::test_every_installed_limit_refuses_its_planted_request` and
  `tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py::...[scaffold_with_a_guarded_directory]`
  are both real-probe tests of the guard limit. Each returned `ok: False` with `failed: []` and only `known_gap`
  rows. test_sel054 was also red, alone, in another task's gate at 2026-12-09T13:51:22Z (task `e51134eb`,
  `worktree-twinkly-herding-teacup`). That run did not include this branch's work, so the cause is not yet shown to
  be this branch's.

What this session does:
1. Do not redo Parts A to C. Confirm `e538e5b2` is in this branch (`git log --oneline -8`). If the launch gave a fresh
   worktree without it, `git cherry-pick` the commits of `main..worktree-synthetic-sparking-abelson` in order, and say
   so in the RESULT. If they will not apply, stop and say so.
2. Run `tests/test_sel014r_replay_overnight_chain.py` alone and watch it fail. Then make the replay drop, from each
   older `seldon.yaml`'s `dispatch.stations` block, the keys `seldon.core.stations.WITHDRAWN_KEYS` names, in the same
   way it already pops `recall`, with a comment that says why: an older config is replayed under today's code, and a
   key withdrawn since then is not what the replay tests. Do not weaken the refusal for a live config; that refusal
   is SEL-204's own decision (AD-037 ADDENDUM 15). Run the file again and watch it pass. This test file is outside
   the Touches header, which cannot be edited. The dispatcher records the write as undeclared, and that is an audit,
   not a refusal (`seldon/commands/dispatch_worktree.py` `_undeclared`).
3. Run `test_sel054_identity_and_controls.py` and `test_sel184_the_probes_stand_in_gives_the_real_probes_result.py`
   alone, three times each, on this branch. Then run them three times each on main's base `8203eaa2`, in a detached
   worktree under the system temp directory (`git worktree add --detach <tmp> 8203eaa2`, removed afterwards).
   Write the twelve outcomes, with the load average at each run, to `docs/evidence/sel204/regate_red_reproduction.md`.
   - If they are red on this branch and green on the base, the cause is this branch's. Find it in the probe path
     the branch changed (`seldon/commands/dispatch_stations.py`, `seldon/core/stations.py`), write the test that
     shows it, and fix it.
   - If they are green on both, or red on both, they are not this branch's. Change neither file. In the RESULT, name
     them as a failure that also happens without this branch's work, citing gate_run `0c9fee86` and the 13:51:22Z
     gate of `e51134eb`, so the next check-in files that failure against the guard probe and not against SEL-204.
4. Commit the test fix and the evidence. Do not run `seldon dispatch part-complete` for a Part already recorded,
   unless the Stop gate or the merge reports that Part missing.
5. Add a "Gate red (ADDENDUM 02)" section to the RESULT. It gives the commit the fix started from, what step 3
   found, and this line, flush left and outside a fence, with the cause you found and its record:

**Failure class:** test:seldon:tests/test_sel014r_replay_overnight_chain.py | seen before: 2 (seldon:DIAG-008, seldon:SEL-204) | cause: <the cause found> (record: <path:line or event id>) | change: removes the cause
