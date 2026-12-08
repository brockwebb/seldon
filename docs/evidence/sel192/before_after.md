# SEL-192 Part B: before and after

**Date:** 2026-12-08. **Base (A):** `52fb8e5b` (Part A, no code change). **Branch (B):** `2561318a` (Part B).
**Hypothesis:** `prediction.md`, committed in `52fb8e5b` before the change.

## Calls removed (the primary measure)

Each side ran the five files once, instrumented and serially (`tools/run_files.py instr`). A is Part A's run in this
worktree (`data/repeats_base.md`). B ran in a `git archive` copy of `2561318a` (`data/repeats_branch.md`).

| file | git calls A | git calls B | removed | repeats A | repeats B |
|---|---:|---:|---:|---:|---:|
| `test_dispatch_launch` | 4,069 | 2,789 | 1,280 | 2,276 (55.9 %) | 1,029 (36.9 %) |
| `test_dispatch_parallel` | 4,584 | 3,807 | 777 | 2,045 (44.6 %) | 1,310 (34.4 %) |
| `test_sel024_gate_record` | 1,628 | 1,284 | 344 | 415 (25.5 %) | 108 (8.4 %) |
| `test_sel054_identity_and_controls` | 735 | 561 | 174 | 246 (33.5 %) | 82 (14.6 %) |
| `test_sel098_kept_hold` | 1,590 | 1,351 | 239 | 736 (46.3 %) | 512 (37.9 %) |
| **all five** | **12,606** | **9,792** | **2,814 (22.3 %)** | 5,718 (45.4 %) | 3,041 (31.1 %) |

By question:
- the common directory went from 4,175 askings to 1,646;
- the top level went from 526 to 218;
- every other question went from 7,905 to 7,928. The difference of 23 comes from polling loops whose number of turns
  depends on timing.

Repeats remain after the change:
- **1,320 common-dir askings.** These are asked outside a pass: by test code, which calls `config_path` and the
  state-file paths directly, and by `dispatch supervise` children. A pass's memory does not reach them, by design.
- **About 1,650 state questions.** These are `tree_state`, `status -z`, `check-ignore`, `config` and `rev-parse
  HEAD`, which `prediction.md` left out.

**Instrument note.** Every frame in B's caller log was dropped. The archive copy sat under `/tmp/sel192/`, and the
hook's filter excluded any path containing `/sel192/`. So B's "in pass" and "asked from" columns read 0 and "(no
seldon frame)". The call and repeat counts come from the shim and do not depend on frames. After the run, the filter
was narrowed to `/sel192/tools/`.

## Seconds

- **One removed asking, timed directly** (`tools/time_removed_call.py`, `data/removed_call_seconds.txt`). This is
  `worktree.primary_checkout` called from a process with seldon's dispatch command, neo4j and pytest imported. It
  takes 15.7 ms (p10 13.8, p90 20.7, n = 300, load 5.1). The remembered answer takes 90 µs.
- **Estimated saving.** 2,814 calls at that cost is **44 s** (39 to 58 s), or **3.8 %** (3.3 % to 5.0 %) of the
  base's 1,170.8 test-seconds in the five files, from round 1's JUnit below. Per file:

  | file | removed calls | estimated saving |
  |---|---:|---:|
  | launch | 1,280 | 20 s |
  | parallel | 777 | 12 s |
  | gate record | 344 | 5 s |
  | controls | 174 | 3 s |
  | kept hold | 239 | 4 s |

- **Wall-clock A/B, interleaved, plain** (`tools/ab_files.py`). For each file, A and B ran back to back, alternating
  which side went first.
  - Round 1, the seven named files (`data/ab_round1.md`): A 1,273.5 s, B 1,347.6 s. That is a net loss of 74 s, set
    by `test_sel054_identity_and_controls` (-132.5 s). That file keeps the real probe, and this change removes only
    about 3 s from it, so the swing is load (5 to 9 during the run).
  - `test_dispatch_launch`, the file with the most calls removed, ran three rounds (`data/ab_launch_*`). A minus B
    was +53.0, +39.6 and -31.5 s, a mean of +20.4 s. That mean matches the 20 s the removed calls predict.
  - The wall clock on this machine swings about ±50 s per file between back-to-back runs, so it cannot resolve a 20 s
    effect. **The seconds above are the directly timed estimate, not a wall measurement.** The merge gate's JUnit is
    the next measurement.

## Outcomes

**Tests whose outcome differs between A and B: 0 of 126.** That covers the five files, SEL-184's contract test
(`tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py`) and SEL-187's equality test
(`tests/test_sel187_a_copied_scaffold_project_equals_a_built_one.py`). All passed on both sides, in round 1 and in the
three launch rounds. The instrumented runs passed too: 108 of 108 on each side.

## Predicted against actual

| claim | predicted (`prediction.md`) | actual | verdict |
|---|---|---|---|
| Part A: repeats among calls | the plan: at least 33 %; refuted below 15 % | 45.4 % | **holds**; Part B built |
| calls removed | 2,300 to 2,700 | 2,814 | above the band by 114 (4 %). Fewer askings remain per pass than the one or two paths assumed. Not refuted (bar: under 2,000) |
| seconds saved, five files | 28 to 54 s | 44 s (39 to 58), estimated | in the band |
| share of the five files | 2.3 % to 4.9 % | 3.8 % | in the band |
| test outcomes changed | none | 0 of 126 | holds |
| **the plan: at least 7 % of the five files' time** | predicted to fail, before the change | 3.8 % | **refuted** |

**Why the plan's 7 % could not hold.** A repeat costs one git call, about 16 ms. Removing every repeat in Part A's
run, including those in other processes that no pass memory reaches, is 98 s, about 8 %. Only the in-pass,
same-process repeats can be reached, and they are 66.5 s, about 5.7 %. This slice removes the invariant 71 % of
those. The rest are state questions, and their answers moved without a git write 63 times in one run.

## What is left, measured, for the next seams

- **`tree_state` callers that read only `["branch"]`.** There are seven call sites (`repeats.md`). Each runs a
  `status` it throws away. A `branch()` read would remove those calls without any memory. That is about 200 to 400
  calls in these files (an estimate, not counted per site).
- **The state questions.** About 1,650 repeats, roughly 28 s, at most about 2.4 %. A sound per-state answer needs a
  signal for working-tree changes. git's own answer to that is the fsmonitor and untracked cache (`git-config(1)`
  `core.fsmonitor`, `core.untrackedCache`), which make each `status` cheaper but do not remove the call.
- **The common directory outside a pass.** Test code and supervisors ask it 1,320 times. A process-wide memory would
  reach them, but it would outlive a pass. That is a decision for the record port (plan item 8), not for this one.
