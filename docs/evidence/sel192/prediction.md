# SEL-192 Part B: hypothesis, written before the first change (AD-041-R7)

**Date:** 2026-12-08. **Base:** `e2de0322` (main at registration). **Part A:** `repeats.md` and `data/repeats_base.md`.

## What Part A found (the premise)

- 12,606 git calls over the five files (the plan read 12,965), 5,718 of them repeats: **45.4 %** of calls. The plan's
  bar was "at least a third"; its refutation bar was 15 %. Part B is built.
- The repeats are cheap. Their logged git time is 98.4 s, about 17 ms a call. Two questions are 71 % of them, and their
  answer cannot change while the path exists: `rev-parse --path-format=absolute --git-common-dir` (3,756 repeats,
  65.9 s; asked by `worktree.primary_checkout` under `worktree.anchor`, under `dispatch.config_path`) and
  `-C <proj> rev-parse --show-toplevel` (303, 4.5 s; `hooks.toplevel`).
- The rest (about 1,650 repeats, 28 s) are state questions: `tree_state`'s `rev-parse --abbrev-ref HEAD` and
  `status --porcelain`, `status --porcelain -z`, `check-ignore`, `config --get core.hooksPath`, `rev-parse HEAD`. Their
  answer moves with the working tree, and 63 askings in the same run got a different answer with no git write in
  between (Python wrote a file), so a git-write boundary is not a sound state signal for them. A signal that is
  sound costs what `status` costs. They are not in this slice.

## The change

A workspace port, `seldon/core/workspace_port.py`, first slice: inside a pass (`dispatch once`), the two
invariant questions are asked once per path and the answer is handed to every later asker in the same pass. Outside
a pass nothing changes. Only a successful answer is kept, and it is dropped when the path no longer exists, so a
removed worktree is asked again as today.

## Hypothesis (numbers, bounds, refutation)

- **Calls removed.** The pass asks the common dir 2,718 times and the top level 419 times. There are about 244 passes
  (one `config --get core.hooksPath` from `dispatch_once` each). With one or two paths a pass, about 250 to 500 askings
  remain, so **2,300 to 2,700 calls are removed** (18 % to 21 % of 12,606).
- **Seconds.** One git call from Python costs 12 to 20 ms (`data/shim_overhead.txt`: 14.8 ms median, unshimmed, at
  load 4). Saving **28 to 54 s** in the five files run plainly. On a plain base of about 1,100 to 1,250 s (to be
  measured), that is **2.3 % to 4.9 %**, point 3.2 %.
- **The plan's bar is predicted to fail.** The plan's "at least 7 % of the five files' time" does not follow from
  its own premise. Even removing every repeat in the run, including those asked by other processes that no pass
  memory can reach, is 98 s, under 9 %. Removing every same-process repeat inside a pass is 66.5 s, about 5.5 %. So
  this slice is predicted to save less than 7 %, and the RESULT records the plan's hypothesis as refuted.
- **Refuted (this hypothesis) if** the branch's instrumented run removes fewer than 2,000 calls, or any test's
  outcome differs between base and branch, or the plain-run saving is outside 15 to 80 s. Load noise means the
  calls removed is the primary measure, and the seconds are secondary.
