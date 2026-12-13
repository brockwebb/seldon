# SEL-243 Part A: seam 13 (the commit gate's `ensure_installed`) measured before building. NOT REFUTED; Part B builds the one-call `git config` read, not the stand-in

**Date:** 2026-12-13. **By:** the SEL-243 session, on the base (`439e0423`, plus only this task's `Filed as` cell,
`9c3d3025`), before any code change. **Governing:** plan
`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` item 13, its hypothesis (163 to
336 gate test-seconds) and bound (refuted under 100); the task's Part A step 2 (if the one-call read brings the
per-pass cost low enough that the stand-in's saving falls under the bound, build the one-call read and no stand-in);
AD-041-R8 (no event, criterion, refusal, exit code or merge outcome changes). **Inputs:** SEL-242's
`docs/evidence/unmeasured_seams_release_checkin/candidates.md` (the 220 gate s, its 163 to 970 range, 11.45 s alone in
`test_dispatch_launch.py`, 46 passes at 0.249 s).

## What a pass pays today

`hooks.ensure_installed` (`seldon/core/hooks.py:489`) runs before the lease on every `seldon dispatch once`
(`seldon/commands/dispatch.py:1298`). On the scaffold (installed) it returns at `status(repo)["installed"]`, so a pass
pays `toplevel` plus `status`. `status` (`hooks.py:385`) asks git **11 times**: `rev-parse --show-toplevel`, then
**seven `git config` reads of four keys** (`core.hooksPath` four ways: plain, `--show-scope`, `--worktree`, `--local`;
`seldon.python`; `extensions.worktreeConfig`; and `drafts_enabled`'s second plain `core.hooksPath`), `rev-parse
--git-path hooks`, `worktree list --porcelain` (via `shared_hooks_path`), and `ls-files --error-unmatch`.

## Step 2's measurement: one `git config` call

Tool: `measure.py` (this directory), run as `PYTHONPATH=. python docs/evidence/seam13_ensure_installed/measure.py [reps]`.
Each repetition is one call inside `workspace_port.pass_scope()` (as the pass calls it), on a fresh scaffold copy
(`make_project`), so the toplevel memo is cold as at a pass's start. Git calls are counted by wrapping `subprocess.run`.
The one-call version reads `git config --show-scope --list -z` once and answers the seven reads from it. Everything
else is as `status`.

| Run (file) | real `ensure_installed`, s | one-call, s | ratio of medians | load (1 min) |
|---|---|---|---|---|
| three each (`measure_3.json`) | 0.2451, 0.2136, 0.2399 (median 0.2399) | 0.1244, 0.1047, 0.0932 (median 0.1047) | 0.436 | 6.8 |
| ten each (`measure_10.json`) | median 0.1922 (0.1899 to 0.2155) | median 0.0920 (0.0860 to 0.0990) | 0.479 | 8.4 |

- Git calls: **11 real, 5 one-call**. The ratio of calls, 5/11 = 0.455, sits between the two measured time ratios,
  so the cost is the git starts.
- On the scaffold the one-call `status` returns the same dict as the real one in every compared key (`installed`,
  `hooks_path`, `scope`, `shared_hooks_path`, `effective`, `python`, `drafts`, `sequenced`, and the advisories).
- **One trap found while measuring, and the build must handle it** (probed by hand in a scratch repository, git 2.50.1).
  An `include.path` in `.git/config` lists the included file's entries under scope `local`, but `git config --local
  --get` does not follow includes (git-config(1): `--includes` defaults to off when a specific file is given). A bare
  `--list` filter by scope would therefore read the included value as the shared `core.hooksPath` where today's read
  does not. Part B reads `--show-origin` as well. It keeps for `--local` and `--worktree` only the entries whose origin
  is that scope's own file. Git lists an `include.path` entry before the included file's entries, so the own file is
  the origin of the scope's first entry. The plain reads (no scope option) follow includes today and in the listing,
  so they take every entry.

## The saving, each way

The plan's numbers are SEL-242's. `ensure_installed` is 220 gate test-seconds at the per-file median share, 336 by ratio
of sums, and 163 at the low per-file extreme (970 at the high one), with 11.45 s alone in `test_dispatch_launch.py`.
Scaled by the measured ratios (one-call keeps 0.436 to 0.479 of the cost; it removes 0.521 to 0.564):

| Change | test_dispatch_launch.py alone | gate test-seconds, median share | bounds (163 to 336) |
|---|---|---|---|
| A stand-in alone, real call unchanged (the plan) | 11.45 s | 220 | 163 to 336 |
| The one-call read alone | 6.0 to 6.5 s | **115 to 124** | 85 to 190 |
| A stand-in on top of the one-call read (what it would add) | 5.0 to 5.5 s | **96 to 105** | 71 to 161 |

Plus, outside the tests, the one-call read saves about 0.10 s of every production pass (0.19 s to 0.09 s here; 0.249 s
at SEL-242's load). A stand-in saves nothing in production.

## The decision (step 2), and why

**The stand-in's saving, after the one-call read, falls at the bound: 96 to 105 at the median share, against 100, with
its lower bound at 71.** That is step 2's case. **Part B builds the one-call read and no stand-in.**

- The one-call read's own predicted saving is 115 to 124 gate test-seconds at the median share. That is above the
  plan's 100, so item 13 is **not refuted** and is built. Its lower bound (85) is under 100. The merge gate's JUnit is
  the measurement, as for every seam since SEL-184.
- It is cheaper in production too, and it needs no port, no scaffold registration and no contract between two
  implementations. Every whole-pass test keeps exercising the real hook check, so a seeded break in the hooks (seeds S13
  to S15, `docs/evidence/sel163/seeds.md`) still fails the whole-pass tests that reach it, as it does today.
- A stand-in on top would add 96 to 105 gate s at most, at the bound, and it would take the hook check out of every
  whole-pass test. If the gate's JUnit after this lands shows `ensure_installed` still above 100 gate test-seconds, the
  stand-in can be filed then from that measurement. Nothing here closes it.

## Which tests keep the real call, which would have taken the stand-in

No stand-in is built, so **every test keeps the real call**, including the ones the plan named to keep it:
`tests/test_hooks.py`, `tests/test_sel052_hook_path.py`, `tests/test_desk004r_tool_commits_what_it_writes.py`, and
every test asserting an install, a missing-hook refusal (`commit_gate_not_installed`) or a hook commit. The whole-pass
tests that would have taken it are the 78 files SEL-242's reach named (`reach_shares.txt`), less those three. They now
pay 5 git calls a pass instead of 11.

## What Part B changes, and what it does not

- `hooks.status` reads `git config --show-scope --show-origin --list -z` once and answers its reads from it.
  `drafts_enabled` takes the `core.hooksPath` that `status` already read. Called on its own, it reads as before.
- No event, criterion, refusal, exit code or merge outcome changes (AD-041-R8). `status` returns the same dict for the
  same configuration. The contract test (`tests/test_seam13_ensure_installed_stand_in_matches_the_real_call.py`, the
  name the task declared) runs today's per-key reads, kept in the test as the reference, against the one-call read
  over the configurations `status` distinguishes: scaffold installed; nothing installed; an old relative shared install
  (SEL-052); a worktree pointed elsewhere; an `include.path` in the local config; an unset interpreter; and a linked
  worktree.
- `seldon/commands/dispatch.py` and `tests/dispatch_scaffold.py` do not change: with no stand-in there is no port to
  receive.
