# RESULT: SEL-192, seam 3: the tree is read once per pass state, measured first

**Repeats found:** 45.4 % of the five files' 12,606 git calls (5,718) repeat a question already answered in the same
state. That is above the plan's third, so Part B was built.
**Part B built:** yes, for the two invariant facts only. Inside a pass, a path's git common directory and top level
are asked once. This removed **2,814 calls (22.3 %)**.
**Seconds before and after on the five files:** base 1,170.8 test-seconds (plain, JUnit). The saving is estimated at
**44 s (39 to 58), 3.8 %**, from the calls removed times one asking timed directly (15.7 ms). The wall-clock A/B could
not resolve it: back-to-back runs swing about ±50 s per file. The three launch-file rounds averaged +20.4 s against the
20 s predicted for that file.
**Predicted against actual:** my hypothesis (`prediction.md`, written before the change) holds. The calls removed came
in at 2,814, 114 above the 2,300 to 2,700 band. The seconds (28 to 54 s) and the share (2.3 % to 4.9 %) are inside
their bands. **The plan's "at least 7 %" is refuted.** `prediction.md` predicted that refutation from Part A's own
numbers: every in-pass repeat together is about 5.7 %.
**Test outcomes changed:** 0 of 126, on base and branch.

**Date:** 2026-12-08. **Task:** `cc_tasks/2026-12-08_SEL-192_seam_3_the_tree_is_read_once_per_pass_state_measured_first.md`
(no addenda).
**Governing:** AD-041-R3, R5, R7, R8; plan item 3.
**Evidence:** `docs/evidence/sel192/` (`repeats.md`, `prediction.md`, `before_after.md`, `hand_made_breaks.txt`,
`data/`, `tools/`).

Recall used: seldon:2026-12-07_SEL-187_seam_2_a_whole_pass_tests_scaffold_project_is_copied_from_a_template_built_once_and_not_built_per_test_RESULT, seldon:2026-12-07_SEL-184_seam_1_the_controls_planted_probe_is_called_through_the_sessions_port_and_whole_pass_tests_use_its_stand_in_RESULT, seldon:2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured_RESULT

- **SEL-183** supplied the instruments: the git shim on `PATH`, the `sitecustomize` process log and the test-window
  plugin. They were extended here to log full argv, cwd, `GIT_*`, exit code and an MD5 of stdout, plus the asking
  seldon frames.
- **SEL-187** showed that its prediction missed because the plan's count was wrong. So the callers were counted
  first: 2,718 in-pass common-dir askings over about 244 passes. It also showed that side-by-side A/B runs are invalid
  and that a unit should be timed directly. So the runs were sequential and interleaved, and the seconds come from a
  directly timed asking.
- **SEL-184** supplied the interleaved A/B on `git archive` copies, and the way a port slice is written, with its
  rules pinned by small tests.

## What was done

### Part A (measure only), `52fb8e5b`

- The five files ran instrumented, serially (`tools/run_files.py instr`), 108 of 108 passed.
- `tools/analyse_repeats.py` counted the repeats. Its definitions were fixed in its docstring before any count was
  read:
  - a *question* is (cwd, argv, `GIT_*`);
  - a *write* is any verb not on the read list, and it ends the state for the whole test;
  - a *repeat* is the same question asked with no write since and given the same answer.
- `docs/evidence/sel192/repeats.md` holds calls, repeats, share, seconds in repeats, the tests reaching each
  repeated question, and who asked.
  - The common-dir question is 66 % of all repeats. It is asked under `worktree.anchor` each time `config_path`
    resolves a state file.
  - **63 askings got a different answer with no git write in between.** So "between two writes" is not a sound
    state for questions about the working tree.
- The shim adds about 14 ms a call outside its timed window (`data/shim_overhead.txt`). 5,120 git calls inside the
  commit hooks bypass the shim, because git puts its exec path first. Both limits are stated in `repeats.md`.
- `prediction.md` was committed with Part A, before any code changed.

### Part B, `2561318a`

- **`seldon/core/workspace_port.py`** is the workspace port's first slice (AD-041-R3).
  - `pass_scope()` opens the pass's memory. `remembered(path, question, ask)` answers each question once per real path
    inside a scope, and asks every time outside one.
  - Only `COMMON_DIR` and `TOPLEVEL` may be remembered; any other question raises `ValueError`.
  - Only an exit-0 answer is kept.
  - An answer is dropped once its path is no longer a directory.
  - A nested scope joins the outer one, and a thread starts with no scope.
- **Wiring:**
  - `worktree.primary_checkout` and `hooks.toplevel` ask through `remembered`. Each keeps its own git call,
    environment and errors.
  - `dispatch once` runs its whole body (now `_dispatch_once`) inside `pass_scope()`.
  - Outside a pass nothing changes, so supervisors, hooks, the MCP server and test code behave as before.
- **No event, criterion, refusal, exit code or merge outcome changed (R8).**
- **Test first.** `tests/test_sel192_a_pass_asks_a_paths_repository_once.py` has 8 tests. Collection was red before the
  module existed. After the change it is green. Its tests check that:
  - outside a pass every asking goes to git;
  - inside a pass there is one asking per path, with the same answers as outside;
  - the top level is asked once;
  - failures are not kept;
  - a removed path is asked again and fails as it does outside a pass (`FileNotFoundError`; my first draft of the
    test expected otherwise, and outside-a-pass behaviour decided it);
  - nested scopes share memory;
  - state questions are refused;
  - `dispatch once` runs in the scope.
- **Hand-made breaks (R7)**, `tools/hand_made_breaks.py`, `hand_made_breaks.txt`: six breaks, one per rule. Each was
  caught by its named test.
- **Seeds:** no SEL-169 seed sits on a changed function. S13 to S15 seed `commands/hooks.py`, not `core/hooks.py`.
  None was re-run.
- **Docs:**
  - `docs/architecture/dispatcher_architecture.md`: the workspace port now exists, with what it holds.
  - The plan's item 3: a "Landed" entry, and a line in the total.

## This task's gate (the whole suite was not run, as the task says)

- **Round 1.** The five files, SEL-184's contract test and SEL-187's equality test ran plain on base and branch,
  interleaved by file, 126 tests a side, all passed (`data/ab_round1.md`).
- **Launch rounds.** `test_dispatch_launch` ran two more rounds a side, all passed.
- **Instrumented runs.** The five files ran instrumented on base and on branch: 108 of 108 a side.
- **Small tests.** `tests/test_hooks.py`, `test_sel052_hook_path.py`, `test_hook002_ref_anchor.py` and the new file
  passed together: 42.
- **Wall clock.** Test runs in this session took about 2 h 10 min, all sequential.

## Not done, and why

- **The state questions are not remembered.** That is about 1,650 repeats, roughly 28 s, at most about 2.4 %. Part A
  measured their answers moving without git writes, so a git-write boundary would serve stale answers. A sound
  signal costs about what `status` costs. git's own prior art for this (`core.fsmonitor`, `core.untrackedCache`) makes
  `status` cheaper but does not remove the call.
- **No in-memory stand-in for the workspace port yet.** AD-041-R3 gives each port one. No test needs one for two
  answers that cost one git call a pass. This is a deliberate, recorded departure for this slice. The stand-in arrives
  with the seam that answers a test from it (items 8 and 9).
- **The common directory asked outside a pass** (1,320 askings by test code and supervisors) is left alone. A memory
  that outlives a pass is a different decision.

## For the coordinator

- **Re-read item 4's numbers before filing it.** This seam removed calls from every launching pass, and that moves
  the per-test seconds the plan's items 4 to 7 were sized on, by about 0.6 s a test in `test_dispatch_launch` (1,280 calls over 35 tests) and 0.8 s in `test_dispatch_parallel` (777 over 15).
- **One cheap follow-up, measured but not filed.** Seven `tree_state(...)["branch"]` call sites (`repeats.md`) run a
  `status` whose result they discard. A `branch()` read would remove them, with no memory and no state question.
  `repeats.md` lists the sites.
- **An instrument trap.** The `sitecustomize` frame filter excluded `/sel192/`, which also matched the archive copy
  under `/tmp/sel192/`, so B's caller frames were lost. The filter is narrowed now. Call counts were unaffected.

**Spend:** see the `part_complete` records (Part A recorded 178,655 tokens and 6,886 s at its boundary).
