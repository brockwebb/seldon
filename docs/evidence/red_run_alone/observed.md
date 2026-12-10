# SEL-214 step 1: what the merge round holds at a red, what the sources do there, and where this design follows them

Read on 2026-12-10, before any code was changed, at main `5004e09d`.

## 1. What the round holds at a red

`dispatch_worktree._merge` has two `regate_red` sites. Both call `_gate` and, when it is red, `blocked("regate_red",
..., **red_shared(gate, main_sha, writes))`. `red_shared` is evaluated before `blocked` takes the pass lease, so
anything it runs runs outside the lease, as the gate itself does.

1. **The re-gate after a rebase** (call site `regate`): it runs when main moved a file the branch wrote
   (`merge_rule.regate_decision`). DIAG-006 counted 0 of 52 blocks here.
2. **The round's own evidence gate** (call site `merge_gate`): it runs when no other evidence stands. All 52 of
   DIAG-006's blocks came from this site, at attempt 1.

At either site the round holds:

| what | where |
|---|---|
| the tip | `WT.rev(wt, "HEAD")` in the session's kept worktree. It is the rebased tip that the gate just ran on, and the plan records it as `commit` in the `gate_run` record. |
| the base | `main_sha`, main's head that the round rebased onto. Recorded as `merge.base` (SEL-163) and as `base` in the `gate_run`. |
| the failed files | `gate["failed_files"]`, parsed from pytest's `FAILED`/`ERROR` lines (`gate_plan.parse_output`). Empty for a timeout, a kill, or a gate that ran no test. |
| the gate's log | `<log_dir>/<stem>.gate.log`, with the run's offset and id (`gate_run.log_offset`, `run_id`). |
| the branch's writes | `writes`, the files changed from fork to HEAD. |
| the records | the event store. SEL-163's `red_class` reads it, along with the closure R39 holds. |

`red_class` (SEL-163) classes the red from these alone:
- `branch` when a failed file is in `writes`;
- `main` when every failed file failed in a recorded run on `base`, in the red scheduled run, or in another task's gate
  inside 24 h;
- `unshared` otherwise, when failed files are named;
- `unclassed` when none is named.

R42 (`r42_due`) re-gates `main` and `unshared` blocks once, after a passing full gate on main.

No store holds a run on any block's base. The only runs the round makes are whole-suite (or scoped) gates of the
tip. The base is never checked out: `_merge` has the base's sha, and no tree at it.

The machinery that can make a tree at a commit is `dispatch_gate._check_out_main`. It runs `git worktree add --detach`
at `dispatch.gate.scheduled_worktree` under a lock and an ownership marker. It is shared by the scheduled run and the
release trial, and it holds one checkout per project.

The machinery that can run named test files is `gate_plan.run` with a scoped plan. `_steps` turns `tests` into
`test_command` with `{tests}` replaced. It brings the recorder, the ceiling (`timeout_s`, killpg on expiry) and the
`gate_run` record (`record_payload`).

## 2. What the sources do at this point

| source (held copy) | what it does at a red | here |
|---|---|---|
| Luo and others 2014, `luo2014flakytests` (factory `corpus/inbox`), section 1 and section 4 | "at Google, a failing test is rerun 10 times against the same code version on which it previously failed, and if it passes in any of those 10 reruns, it is labeled as a flaky test"; "the most common approach is to rerun the failing test multiple times on the same code"; the cost: "rerunning the tests multiple times is time consuming"; and section 3: tests become flaky when "new tests ... violate the isolation between tests" | **Follows:** rerun the failing test on the same code, and label a pass on rerun as flaky, never as passing. **Departs:** one rerun per tree, not ten (a bounded cost per red, which the replay measures), and the rerun is alone, not in the suite's order. So a pass alone is "did not repeat alone", which covers a flake *and* an order dependence (the 59% Gruber and others 2021 find in Python, quoted by ADDENDUM 38). Both are not the branch's code change in the failing file's own behaviour, and both are recorded per file for the register to tell apart. |
| Memon and others 2017, `memon2017googletesting`, section II | flaky tests meant "we could not rely on regression test selection heuristics such as 'rerun tests that failed recently' ... as we would end up mostly re-running flaky tests"; culprit finding needs a PASSED and a FAILED either side of a change ("we know for sure the culprit CL") | **Follows:** the class needs a pass and a fail either side of the change: the base is the PASSED side, the tip the FAILED side. **Departs:** no bisection over many changes. A merge round has exactly one change between base and tip, so the pair of runs is the whole bisection. |
| Ananthanarayanan and others 2019, `ananthanarayanan2019green`, sections 1 and 3 | a change commits only if it builds and passes on master's head with the change on top; a change is never charged for master's own red | **Follows:** a red that fails alone on the base is main's, not the change's. |
| the Chromium commit queue's rerun of a failed test "with patch" and then "without patch" | named by DIAG-006 from memory, **not verified** (not held; this task's Network line is `none`) | the design is that procedure: the tip run is "with patch", the base run is "without patch". Cited as unverified, and the replay is what supports it here. |
| DeFlaker (Bell and others 2018) | named by DIAG-006 from memory, **not held** (factory holds `bell2015electrictest`, a different paper) | not used. Its signal (a newly failing test that ran no changed code is flaky) needs coverage, which the gate does not record. |

## 3. Where the throwaway checkout goes

The base run needs a tree at the base. The task forbids the primary checkout and the session's kept worktree.
`scheduled_worktree` is one checkout per project, held under the scheduled run's lock: a red during a scheduled run
would have to wait for it, or fail.

This design makes a fresh `tempfile.mkdtemp` directory per run (prefix `seldon-red-alone-`) and adds a detached
worktree there (`gate_plan.run_alone`). It removes the worktree, the directory and git's record in a `finally`. The
path is unique, so no ownership marker is needed: nothing else can name it.

The tip runs in such a checkout too, not in the kept worktree, so the two runs differ only in the commit. The
checkouts, links (`dispatch.worktree_links`), command and ceiling are the same.
