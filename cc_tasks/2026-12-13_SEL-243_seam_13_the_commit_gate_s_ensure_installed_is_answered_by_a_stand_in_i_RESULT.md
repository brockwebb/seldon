# RESULT: SEL-243, seam 13 built as the one-call `git config` read, not the stand-in: `ensure_installed` 11 git calls a pass to 5, about 119 gate test-seconds estimated (108 net), no outcome changed

**First line in full:** item 13 is not refuted and is built, but in the form Part A's step 2 provides for, not as a
stand-in. `hooks.status` now reads its `git config` values in one call. On the scaffold, `ensure_installed` makes 11
git calls a pass before and 5 after: 0.192 s to 0.088 s (ten calls, median), 54 % removed. Part A predicted 52 % to
56 %. `test_dispatch_launch.py` alone fell 6.22 s (136.26 s to 130.04 s, three runs a side; predicted 6.0 to 6.5 s).
No test's outcome differs (0 of 191). Suite, **estimated** (the merge gate's JUnit is the measurement): **119 gate
test-seconds (88 to 181), about 108 net** of the new contract test. A stand-in on top of the one-call read would have
added 96 to 105 gate s, at the plan's 100 bound, so it was not built.

**Date:** 2026-12-13. **Task:** `cc_tasks/2026-12-13_SEL-243_seam_13_the_commit_gate_s_ensure_installed_is_answered_by_a_stand_in_i.md`
(task 9b9efa73, no addenda). **Governing:** AD-041 R1, R2, R7, R8; the plan
`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` item 13 (W14).
**Evidence:** `docs/evidence/seam13_ensure_installed/`. `prediction.md` (Part A, committed before any code change)
holds the measurement and the decision. `before_after.md` (Part B) holds the seconds, the outcomes and the estimate.

## Part A: measured first

- `ensure_installed` on the scaffold, real, inside a pass scope (`measure.py`):
  - three calls: 0.2451, 0.2136 and 0.2399 s;
  - ten calls: median 0.1922 s.
- The one-call version (`git config --show-scope --list -z`, the other four git calls unchanged):
  - three calls: 0.1244, 0.1047 and 0.0932 s;
  - ten calls: median 0.0920 s.
- Git calls: 11 real against 5 one-call. The time ratios (0.436 and 0.479) bracket 5/11.
- Scaled onto SEL-242's 220 gate s (163 to 336):
  - the one-call read alone saves 115 to 124 gate s (85 to 190);
  - a stand-in on top of it would add 96 to 105 (71 to 161), at the bound.
- **Decision (step 2):** build the one-call read and no stand-in. It is cheaper in production too, by about 0.10 s
  of every dispatcher pass in every project. It needs no port and no scaffold registration. Every whole-pass test
  keeps the real hook check, so a hook break still fails them.
  - If the gate JUnit after this lands still shows `ensure_installed` above 100 gate s, the stand-in can be filed from
    that measurement.
- **A trap found while measuring.** `git config --local --get` does not follow an `include.path` (git-config(1):
  `--includes` is off when a file is named). The listing, however, reports an included file's entries under the
  including file's scope. A filter by scope alone would have changed `shared_hooks_path` and `status`'s problems for
  a checkout with an include.
  - Part B reads `--show-origin` too, and keeps for `--local` and `--worktree` only the entries from the scope's own
    file. That file is the origin of the scope's first entry: git lists the `include.path` entry before the included
    file's entries.

## Part B: built

- **`seldon/core/hooks.py`:**
  - `ConfigListing` and `config_listing` are new;
  - `status` is now `status_from(repo, config_listing(repo))`;
  - `drafts_enabled` takes the `core.hooksPath` that `status` already read.
  - `seldon/commands/dispatch.py` and `tests/dispatch_scaffold.py` are unchanged (no port: nothing to receive).
- **The contract test:** `tests/test_seam13_ensure_installed_stand_in_matches_the_real_call.py`, the name the task
  declared.
  - Its reference is the old per-key reads, copied.
  - It was red first (`contract_red.txt`): 22 failures, including `assert 7 == 1` on the `git config` count.
  - One repository with a linked worktree is stepped through the states `status` distinguishes.
  - Two hand-made breaks fail it (`breaks.txt`).
- **The contract test was restructured for its cost.** Its first form built ten repositories and cost 13.44 s alone,
  a quarter of the saving. The final form costs 5.57 s alone, about 11 gate s.
- **Seeds:** `docs/evidence/sel163/seeds.md` holds none in the changed code. The hand-made breaks stand in for them.
- **Runs:** each file ran alone, serial, with JUnit, on the base and on the branch (`base/`, `branch/`,
  `compare.py`).
  - Files: the three hook files the plan named, four other `status` callers' files, and `test_dispatch_launch.py`
    three times.
  - All passed on both sides. 0 of 191 outcomes differ.
- **Not run:** the whole suite. The reach table was not re-recorded.

| | before | after |
|---|---|---|
| `ensure_installed` git calls, scaffold | 11 | 5 |
| `ensure_installed` seconds, median of ten | 0.1922 | 0.0881 |
| `test_dispatch_launch.py` alone, median of three | 136.26 s | 130.04 s |
| the eight files alone, total | 293.27 s | 286.05 s (+5.57 s contract) |

## Predicted against found

| | predicted (Part A) | found |
|---|---|---|
| share of the call removed | 52 % to 56 % | 54 % |
| `test_dispatch_launch.py` alone | 6.0 to 6.5 s | 6.22 s |
| outcomes differing | 0 | 0 of 191 |
| suite, gate test-seconds | 115 to 124 (85 to 190) | estimated 119 (88 to 181), 108 net; the gate JUnit measures it |

## What W15 should re-read first because this seam changed it

- **The pass's git calls.** Each pass now makes 6 fewer `git config` calls before the lease. The discarded
  `git status` reads that W15 targets are unchanged, so their share of a pass rises slightly. Re-read their seconds
  as a share of the pass as it is now, not of SEL-242's split.
- **The base seconds, under the same load.** `test_dispatch_launch.py` measured 130 to 136 s alone here, at load 5 to
  9. SEL-242 measured it at 76.77 call-seconds. W15's 3.21 s alone for the discarded status reads must be re-measured
  on its own base under the same load as its after-runs, as here, not taken from SEL-242.
- **Nothing in `tree_state` or its seven call sites changed.** `seldon/core/hooks.py` is the only production file
  touched. So W15's call sites and line numbers in `seldon/commands/dispatch.py` are as SEL-242 left them.

**Commits:**
1. `9c3d3025`: the W14 `Filed as` cell, committed alone.
2. `fbfeda2b`: Part A's evidence (`prediction.md`, `measure.py`, `measure_3.json`, `measure_10.json`); then
   `seldon dispatch part-complete --part A`.
3. `9ee11987`: Part B. The one-call read, the contract test, the evidence, item 13's Landed note, the W14 row and the
   plan's total. Then `seldon dispatch part-complete --part B`.
4. This RESULT.

Recall used: seldon:2026-12-13_SEL-242_the_parts_sel_183_did_not_measure_are_measured_and_the_plan_gains_their_items_or_ends_RESULT, seldon:AD-041-R8, seldon:2026-12-07_SEL-184_seam_1_the_controls_planted_probe_is_called_through_the_sessions_port_and_whole_pass_tests_use_its_stand_in_RESULT

Prior art used:
- SEL-242's numbers (220 gate s, 163 to 336, 11.45 s alone) and its `run_alone.sh`.
- SEL-184's contract-test form: a reference and the new path run on the same input, asserting the same result.
- SEL-192's `workspace_port.pass_scope`, so the timings start each pass with a cold toplevel memo.
- git-config(1) on `--show-scope`, `--show-origin`, `-z` and `--includes`; git-worktree(1) on `config.worktree`.
- The ports-and-adapters form AD-041 R1 names was weighed and not needed: the cheaper real adapter removed the
  reason for a stand-in.

## Found, for a later task

- On git 2.50.1, `git worktree add` copies the main worktree's `config.worktree` into the new worktree. So a fresh
  linked worktree of an installed checkout reads as installed, with no `point_worktree`. `hooks.point_worktree`'s
  docstring premise ("a worktree nobody pointed") may describe older git only. Seen in this task's contract test; not
  investigated further.
