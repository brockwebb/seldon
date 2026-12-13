# SEL-243 Part B: seam 13 built as the one-call `git config` read (Part A's step 2), seconds before and after

**Date:** 2026-12-13. **By:** the SEL-243 session. **Base:** `439e0423` plus this task's commits up to Part A
(`9c3d3025`, the `Filed as` cell, and Part A's evidence). The hook code is unchanged until Part B. **Branch:** this task's Part B
commit. **Prediction:** `prediction.md` (this directory), written and committed before any code change.

## What was built

- `seldon/core/hooks.py`:
  - `ConfigListing` and `config_listing(repo)` read `git config --show-scope --show-origin --list -z` once and answer
    `get(key)`, `get(key, "local"|"worktree")` and `scope_of(key)` as the per-key reads did. The include trap is
    handled by origin; `prediction.md` explains it.
  - `status(repo)` is now `status_from(repo, config_listing(repo))`. `status_from` is the old body with its seven
    `git config` calls replaced by the listing's answers.
  - `drafts_enabled(repo, hooks_path=None)` takes the `core.hooksPath` `status` already read. Called alone (the
    pre-commit hook, `hooks.pre_commit`) it reads it itself, as before.
- `tests/test_seam13_ensure_installed_stand_in_matches_the_real_call.py`, the contract test, first red, then green:
  - `ReferenceReads` is the old per-key reads, copied, kept as the reference.
  - One repository is stepped through the states `status` distinguishes: the scaffold's gate installed
    (`install_commit_gate`); a linked worktree as `git worktree add` leaves it, unpointed and pointed; no interpreter;
    an interpreter not executable; its own `config.worktree` pointing elsewhere; an include after and before the own
    values; SEL-052's old relative shared install; nothing installed; a `command`-scope value.
  - At each state, every read `status` makes is compared both ways. The whole `status` dict and `drafts` are compared
    at four of the states.
  - The saving is pinned: `ensure_installed` on an installed checkout makes one `git config` call.
- **Not built:** the stand-in and its port. `seldon/commands/dispatch.py` and `tests/dispatch_scaffold.py` are
  unchanged, as Part A decided.

## Evidence files

| File | What |
|---|---|
| `contract_red.txt` | Step 1's red run: 22 failures on the base code, `config_listing`/`status_from` missing, and `ensure_installed` making 7 `git config` calls (`assert 7 == 1`). It was the first form of the test (ten repositories, two tests each), later restructured for cost (below). |
| `breaks.txt` | Two hand-made breaks against the final test: dropping the own-file origin filter fails it at "include after the own values"; handing `drafts_enabled` the shared value instead of the effective one fails it at "scaffold installed". |
| `measure.py`, `measure_3.json`, `measure_10.json`, `measure_10_branch.json` | Part A's timings, and the same tool on the branch. |
| `run_alone.sh`, `run_set.sh`, `base/`, `branch/`, `contract/` | Each file run alone, serially, with JUnit, on the base and on the branch. |
| `compare.py` | Every test's outcome, base against branch, and each file's call-seconds. |

## The call itself (`measure.py`, scaffold, one call in a pass scope, cold toplevel memo)

| | git calls | median seconds (ten calls) | load |
|---|---|---|---|
| base `ensure_installed` | 11 | 0.1922 | 8.4 |
| branch `ensure_installed` | **5** | **0.0881** | 7.5 |

Saved: 0.104 s of every pass (54 %). Part A predicted 0.52 to 0.56 removed.

## The test files, each alone (`compare.py`; runs.txt in `base/` and `branch/` has the load per run)

| file | runs | tests | base call s (median of runs) | branch call s | change s | outcomes differing |
|---|---|---|---|---|---|---|
| test_desk001_desktop_commit | 1/1 | 16 | 33.58 | 35.18 | +1.61 | 0 |
| test_desk004r_tool_commits_what_it_writes | 1/1 | 10 | 20.35 | 19.78 | -0.57 | 0 |
| test_dispatch_launch | 3/3 | 33 | 136.26 | 130.04 | **-6.22** | 0 |
| test_hooks | 1/1 | 23 | 59.28 | 60.14 | +0.85 | 0 |
| test_sel017_links_hook_parts | 1/1 | 14 | 19.13 | 18.11 | -1.02 | 0 |
| test_sel052_hook_path | 1/1 | 5 | 6.72 | 5.51 | -1.21 | 0 |
| test_sel063_part_b | 1/1 | 17 | 3.43 | 3.05 | -0.38 | 0 |
| test_sq096_pass_ledger | 1/1 | 7 | 14.52 | 14.24 | -0.28 | 0 |
| **all** | | | 293.27 | 286.05 | -7.22 | |
| test_seam13 (new, the contract) | -/1 | 3 | - | 5.57 | +5.57 | - |

- **No test's outcome differs**: 0 of 191 test results (`test_dispatch_launch` three runs a side, the rest one).
- `test_dispatch_launch.py`: 136.48, 136.26 and 132.16 s before; 129.65, 130.04 and 148.50 s after. The third branch
  run is high because the load rose under it (`branch/runs.txt`). The medians differ by **6.22 s**. Part A predicted
  6.0 to 6.5 s.
- The hook files' single runs move by up to 1.6 s each way. That is noise at one run: they call `status` a few times
  a test, against tens of commits.
- The contract test costs **5.57 s alone** in JUnit, about 11 gate seconds. Its first form built ten repositories,
  two tests each, and cost 13.44 s alone. That was restructured to one repository stepped through the states, with
  the whole `status` dict compared at four states. Equal reads give equal dicts by construction; the reason is in its
  `_check` docstring. Both breaks still fail it.

## Against the prediction

- Per pass: predicted 52 % to 56 % removed, found 54 % (0.192 s to 0.088 s, 11 git calls to 5).
- `test_dispatch_launch.py` alone: predicted 6.0 to 6.5 s, found 6.22 s.
- Suite, **estimated** (not run in this task; the merge gate's JUnit is the measurement): SEL-242's 220 gate s (163 to
  336) times the measured 0.54 is **119 gate test-seconds (88 to 181)**. Less the contract test's ~11 gate s, that is
  **about 108 net (77 to 170)**. The central estimate is above the plan's 100 bound; the lower bound is under it.
- Production: about 0.10 s of every dispatcher pass, in every project, before the lease.

## Seeds (step 3)

`docs/evidence/sel163/seeds.md` holds no seed in `seldon/core/hooks.py`, `seldon/commands/dispatch.py` or
`tests/dispatch_scaffold.py`'s changed lines. This task changes only `hooks.py`'s `status`, `drafts_enabled` and the
new listing. So there was no SEL-169 seed to re-run. The two hand-made breaks above stand in for it, as
`docs/evidence/sel183/trial/` did for moved claims.

## Test files outside this task's Touches, for a later task

None needed editing. Callers of `hooks.status` and `drafts_enabled` whose tests were run unchanged and passed:
`tests/test_sel017_links_hook_parts.py`, `tests/test_sel063_part_b.py`, `tests/test_sq096_pass_ledger.py`,
`tests/test_desk001_desktop_commit.py`. Callers not run here, left to the merge gate's selection:
`seldon/commands/hooks.py`, `seldon/commands/verify.py`, `seldon/commands/project.py`.
