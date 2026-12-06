# SEL-158 Part A step 4: every `spend_ceiling` hard stop since 2026-11-28

Produced by `docs/evidence/sel158/stops.py` (read only; output `stops.out.txt`, one JSON row per stop and a count),
read 2026-12-06 over the event stores of seldon (the moved store, AD-040), factory, squiddy and critical-thinking-ai.
A row is a `dispatch_finished` with outcome `hard_stopped` whose `hard_stop.reasons` holds `spend_ceiling`, on or after
2026-11-28T00:00Z. Estimate, ceiling and tokens are the `session_stop`'s own `reading`. Nothing was changed.

**13 stops**: factory 6, critical-thinking-ai 4, seldon 1 (SEL-157), squiddy 0. This matches the task's count (12 in
FAC-280's window plus SEL-157). Every one was written by the inspector (`station: dispatcher`), none by the Stop gate.

| repo | task | finished | estimate | ceiling (binding) | tokens | tokens / estimate | what became of it | landed later by | kept branch |
|---|---|---|---:|---:|---:|---:|---|---|---|
| critical-thinking-ai | CTAI-022 | 2026-11-28T07:28Z | 30,000 | 97,752 (floor) | 99,098 | 3.30 | merged_replay | CTAI-022R | `worktree-silly-snuggling-brook`, 1 commit |
| factory | FAC-91 | 2026-11-29T13:28Z | 50,000 | 98,179 (floor) | 115,016 | 2.30 | merged_replay | FAC-91R (cited by OODA-070) | `worktree-toasty-bubbling-puzzle`, 1 commit |
| factory | FAC-92 | 2026-11-29T13:48Z | 10,000 | 100,248 (floor) | 113,382 | 11.34 | merged_replay | FAC-92R (cited by FAC-93, OODA-070) | `worktree-mossy-sparking-teapot`, 2 commits |
| critical-thinking-ai | CTAI-033 | 2026-11-29T22:44Z | 80,000 | 139,080 (floor) | 150,986 | 1.89 | merged_replay | CTAI-033R3 | `worktree-federated-enchanting-volcano`, 1 commit |
| factory | OODA-117 | 2026-11-30T15:06Z | 100,000 | 120,000 (estimate) | 192,111 | 1.92 | taken_up | OODA-138 | `worktree-stateful-strolling-bear`, 1 commit |
| critical-thinking-ai | CTAI-043 | 2026-11-30T17:14Z | 50,000 | 126,758 (floor) | 135,519 | 2.71 | merged_replay | CTAI-043R4 | `worktree-woolly-dazzling-cerf`, 1 commit |
| factory | FAC-132 | 2026-12-01T00:41Z | 100,000 | 120,000 (estimate) | 152,947 | 1.53 | merged_replay | FAC-132R (cited by OODA-132) | `worktree-composed-dreaming-tiger`, 1 commit |
| factory | OODA-134 | 2026-12-01T08:23Z | 100,000 | 120,000 (estimate) | 125,326 | 1.25 | taken_up | OODA-138 | `worktree-vivid-petting-lemur`, 1 commit |
| factory | OODA-149 | 2026-12-01T14:59Z | 100,000 | 120,000 (estimate) | 121,015 | 1.21 | kept_branch | - | `worktree-proud-chasing-lecun`, 1 commit |
| factory | OODA-150 | 2026-12-01T15:22Z | 100,000 | 120,000 (estimate) | 132,746 | 1.33 | taken_up | OODA-151 | `worktree-wondrous-hatching-papert`, 2 commits |
| factory | OODA-177 | 2026-12-02T07:37Z | 100,000 | 120,000 (estimate) | 128,391 | 1.28 | taken_up | OODA-178 | `worktree-abstract-sprouting-hoare`, 1 commit |
| critical-thinking-ai | CTAI-076 | 2026-12-05T04:10Z | 100,000 | 120,000 (estimate) | 140,315 | 1.40 | merged_replay | CTAI-076R | `worktree-playful-forging-pretzel`, 1 commit |
| seldon | SEL-157 | 2026-12-06T14:00Z | 1,000,000 | 1,200,000 (estimate) | 1,290,310 | 1.29 | merged_replay | SEL-157R | `worktree-cheeky-whistling-flurry`, 2 commits |

"Commits" are the kept branch's commits ahead of its recorded base, read with `git rev-list --count` on 2026-12-06.

## What became of the work

- **merged_replay, 8**: a later task named `<number>R...` landed. Each is titled "lands from its kept branch".
- **taken_up, 4** (OODA-117, 134, 150, 177): no replay by name. The next coordinator OODA (OODA-138, 151, 178)
  landed and cites the stopped OODA, taking up its changes.
- **kept_branch, 1** (OODA-149): nothing landed in its place. Its branch `worktree-proud-chasing-lecun` is still kept,
  1 commit ahead.
- **lost, 0 branches**: every one of the 13 kept branches still exists with at least one commit.
- **Work that had to be redone, 1** (CTAI-076): the filing counts this one as having lost its work. Its kept commit says
  "catalog runs reverted, build not run; RESULT names the remaining steps", so the stop came before the build. Factory
  OODA-295 replayed it as CTAI-076R at 0.8M, which landed the branch and ran the rest. The other replays landed what
  their branches held.

## What the readings say about the stop

- 5 stops were bound by the floor (DISP-001R's median first-inspection reading, 97,752 to 139,080). The estimates
  there were 10,000 to 80,000, and those sessions were stopped at 1.0 to 1.1 times the floor's ceiling.
- 8 were bound by the estimate. Seven were OODAs or returns at 100,000 (the template and return default), stopped at
  121,015 to 192,111 tokens. SEL-157 was stopped at 1.29M against 1.0M.
- No stop came near the band (2,000,000; `job_token_cap_default`). Under SEL-158 none of the 13 would have been
  stopped. Each would have written one `spend_estimate_passed` and run to its own end.
