# Plan: the dispatcher's seams, in order of measured seconds (AD-041-R7)

**Date:** 2026-12-07. **By:** SEL-183 (task `b9de5e0e`). **Decision:** AD-041. **Architecture:**
`docs/architecture/dispatcher_architecture.md`. **Evidence:** `docs/evidence/sel183/`.
**Use:** the coordinator files these one at a time, in this order, each as its own task. This plan files nothing.
When a seam lands, its RESULT records its before and after, and the next item's numbers are re-read before it is
filed: a landed seam changes the costs of the ones after it.

**Goal:** the dispatcher's whole-suite test-seconds fall, one seam at a time, in the order of each seam's measured saving, with no event, criterion, refusal, exit code or merge outcome changed.
**Serves:** seldon AD-041 (R7 and R8: the dispatcher is migrated one seam at a time in the plan's order), decided by SEL-183.

## The items, in factory's plan reader's form (SEL-234)

Added by SEL-234 (filing `016af7fe`), in factory DN-017's form, so factory's tick (`scripts/plans.py`) raises the next
ready seam. One row per section below, in this plan's order; nothing about the order, sizes or readings changed.
`Filed as` is the task code; its id and what the record says it found are in the line. Each unfiled seam waits on the
seam before it, because the next item's numbers are re-read after the last lands: the reader settles that wait by the
last seam's task being done, and the check-in that files the next seam re-reads its numbers first. Items 9 to 12 carry
no size in this plan, so their `Size` is `-`.

| Item | Line | Waits on | Size | Filed as | Origin |
|---|---|---|---|---|---|
| W1 | Seam 1: the controls' planted probe answered by a stand-in in whole-pass tests (port: sessions). Landed: task 7e14f1ca, hypothesis stands | SEL-183 | S | SEL-184 | plan |
| W2 | Seam 2: one scaffold project per test, copied from a template. Landed: task 114bca88, per-project part holds, suite saving does not | W1 | S | SEL-187 | plan |
| W3 | Seam 3: the tree read once per pass state (port: workspace, first slice), measured first. Landed: task b7573157, step 1 holds, the 7 % does not | W2 | M | SEL-192 | plan |
| W4 | Seam 4: launch planning's rule claims move to in-process tests (the first rule seam), with the first sensor. Landed: task ddf292f2 | W3 | S | SEL-193 | plan |
| W5 | Seam 5: the merge decision extracted as `merge_decision(facts)`, with the second sensor. Landed: task a596a8b8 | W4 | M | SEL-195 | plan |
| W6 | Seam 6: the gate record extracted (`_ensure_record`, `gate_record.coverage`). Landed: task eaf02d89 | W5 | M | SEL-196 | plan |
| W7 | Seam 7: finish classification extracted as `classify_finish(facts)`. Landed: task 44fbc98e | W6 | M | SEL-205 | plan |
| W8 | Seam 8: seldon's register read through the workspace port. Refuted, not built: task 75a3ab67 (99 reads, under 100) | W7 | S | SEL-219 | plan |
| W9 | Seam 9: eligibility takes its git reads as facts from the pass. Refuted, not built: task 0c1eb71b (0.46 s, under 10 s) | W8 | - | SEL-227 | plan |
| W10 | Seam 10: reconcile, `core/reconcile.py:classify` a pure function of entries, texts and the time (about 61 s). Refuted, not built: task 2b8d9a55 (0.34 s, under 10 s) | W9 | - | SEL-238 | plan |
| W11 | Seam 11: standing conditions and pass entry as rules over the last events (about 45 s). Refuted, not built: task 13ce27c5 (0.48 s, under 10 s) | W10 | - | SEL-239 | plan |
| W12 | Seam 12: the launch environment as `session_env(environ, allowlist, child_id, extra)` (about 33 s). Refuted, not built: task cec24359 (5.73 s, under 10 s) | W11 | - | SEL-240 | plan |
| W13 | The parts SEL-183 did not measure (release and promotion, the check-in, ensure_installed, the launch pass) are measured and ordered, or the plan ends. Measured: task 98a44881, release (8.2 s alone) and the check-in (5 to 6 s alone) refuted; ensure_installed (about 220 gate s) and the discarded status reads (about 147 gate s) added as W14 and W15 | W12 | - | SEL-242 | added by OODA-393 from SEL-240's RESULT |
| W14 | Seam 13: the commit gate's `ensure_installed` answered by a stand-in in whole-pass tests not about the hooks (port: hooks), about 220 gate s. Landed as the one-call `git config` read, no stand-in: task 9b9efa73 (11 git calls a pass to 5, 0.19 s to 0.09 s; about 108 gate s net, estimated) | W13 | - | SEL-243 | added by SEL-242 from SEL-242's RESULT |
| W15 | Seam 14: the seven branch-only `tree_state` sites ask the branch alone, not a `git status` they discard (port: workspace, second slice), about 147 gate s. Landed as `D.current_branch`: task f37eb715 (9 status calls a launching pass removed, 22.8 ms a site; about 107 gate s net, estimated) | W14 | - | SEL-245 | added by SEL-242 from SEL-242's RESULT |

## How the order was set

The order follows each seam's predicted saving over the whole suite. Every prediction rests on a measurement taken by
SEL-183, and each item cites its source:
- `data/instrumented_next4.md`: the five costliest scaffold files, 108 tests and 1,556 s, run alone and instrumented;
- `data/make_project_seconds.txt` and `data/register_read_seconds.txt`: two functions timed alone;
- `data/reach_shares.txt`: the share of SEL-175's whole-suite test-seconds (12,095 s) that a change to a function
  selects;
- `classification_launch.md` and `classification_next4.md`: tests by class and by stage, with their gate seconds.

"Test-seconds" means the sum of tests' times in a gate JUnit. Each gate runs on six workers, so wall time falls by
about a sixth of any saving in test-seconds.

**Two kinds of seam.** A *port seam* lets a whole-pass test answer an effect it does not test from a stand-in
(AD-041-R3, R5). A *rule seam* moves a decision and its tests down to a rule module (R1, R2). The profile found the
port seams larger, so they come first. Part B of SEL-183 defined "the first seam" as the costliest *rule* seam, launch
planning. It is item 4 here, and its hypotheses are `docs/evidence/sel183/prediction.md`.

**Every seam task does the following** (AD-041-R7, R8):
- writes its hypothesis before its first change;
- changes no event, criterion, refusal, exit code or merge outcome;
- re-runs the SEL-169 seeds that failed the files it changes (`docs/evidence/sel163/seeds.md` and `data/`);
- makes one hand-made break per moved claim, as `docs/evidence/sel183/trial/` did;
- records test-seconds from its gate JUnit and the selection share from `docs/evidence/sel183/tools/reach_share.py`,
  before and after.

## The seams

### 1. The controls' planted probe, answered by a stand-in in whole-pass tests (port: sessions). Size: S.

- **Measured.** The probe is 617 s of the five files' 1,556 s (40 %). Leaving out the controls' own file it is 388 s of
  1,230 s (32 %), and it is 18 % to 37 % per file. Every launching test pays 13 `dispatch tool-gate` children of about
  0.78 s each, because every test builds a new project and so a new fingerprint. A change to `controls.try_limits`
  selects 64 files holding 8,531 s (70.5 %).
- **Change.**
  - In `seldon/commands/dispatch.py:_controls_gate` (:3886), call `CT.try_limits` through a sessions-port function
    that the pass receives.
  - The real adapter is today's `controls.try_limits`. Production behaviour does not change: AD-038-R45 still runs
    every planted request.
  - The stand-in returns the result the real probe gives for the scaffold's launch line.
  - `tests/dispatch_scaffold.py` and `tests/test_dispatch_launch.py`'s `project` fixture install the stand-in unless a
    test asks for the real probe.
  - The tests of the controls (`tests/test_sel054_identity_and_controls.py` and any other test asserting `limits_tried`
    or `limit_control_failed`) keep the real probe.
  - A contract test runs the scaffold's spec through both the real probe and the stand-in and asserts the same result
    (SWE ch. 13).
- **Test files touched:** `tests/dispatch_scaffold.py`, `tests/test_dispatch_launch.py` (its fixture), one new
  contract test. The other test files do not move.
- **Seeds to re-run:** S17 (`dispatch_stations.py:tool_gate_command`) and S21 (`dispatch_scaffold.py:install_commit_gate`).
- **Hypothesis.** Saving of **1,500 to 3,200 test-seconds**, which is 12 % to 26 % of SEL-175's suite. The bounds are the
  per-file probe shares, 18 % and 37 %, applied to the 8,531 s that reach the probe. Each launching test should fall by
  about 10 s.
- **Refuted if** the measured saving is under 1,000 s, or if a re-profiled `test_dispatch_launch.py` still shows the
  probe above 5 % of its time.
- **Landed (SEL-184, measured; `docs/evidence/sel184/before_after.md`).** The probe in a re-profiled
  `test_dispatch_launch.py` is **0 s, 0 %** (131 s, 35 % before; 169 `tool-gate` children to 0). In the four
  non-controls files of the five it is 388 s to 0 s; the controls' own file keeps its real probe by design. Each test
  that paid the probe fell by a median **10.2 s** (13 tests, three plain runs each side). Whole suite, **estimated**
  (not run in the task): **1,214 to 2,496 test-seconds**, 2,159 at the measured aggregate share, which is 10 % to
  21 % of SEL-175's suite; the merge gate's JUnit is the measurement. The estimate is lower than the plan's because
  11 of the 64 files still build their projects without the scaffold (their own fixtures, 1,784 s; listed in
  `docs/evidence/sel184/suite_estimate.txt`). **The hypothesis stands.** The stand-in is not a recorded answer: it
  hands the same plants to the same tool gate in process (`seldon/core/sessions_port.py`), so a break in the tool gate
  (seed S17) now also fails the whole-pass tests that launch.

### 2. One scaffold project per test, copied from a template (the whole-pass fixture). Size: S.

- **Measured.** `make_project` takes 1.64 s alone (median of five). The five files build 0.87 projects a test
  (`git init` counts). Each project build makes its first commit through the three commit hooks, three Python starts.
  The fixture is 16 % of `test_dispatch_launch.py` (1.74 s a test).
- **Change.**
  - Build the scaffold project once per session, or once per worker, into a template.
  - Copy it for each test and set the test's own paths: the origin URL, the models home, the database name.
  - Keep `make_project`'s signature and options. Any option the template does not cover builds as today.
  - History-pinning tests, such as the serial transcript (DESK-004R), must see the same commits. If a copy cannot give
    them that, they keep building as today.
- **Test files touched:** `tests/dispatch_scaffold.py`; nothing else moves.
- **Seeds to re-run:** S21 and S13 to S15 (the hooks, each alone, as SEL-169 found they mask each other).
- **Hypothesis.** A project costs **0.1 to 0.4 s** instead of 1.64 s. Over about 1,560 scaffold tests at 0.87 projects
  a test, that saves **1,700 to 1,900 test-seconds** (14 % to 16 %), assuming the gate's load scales the fixture like
  the rest.
- **Refuted if** a copied project costs more than 0.5 s, or if any test's outcome differs between a copied project and
  a built one.
- **Landed (SEL-187, measured; `docs/evidence/sel187/before_after.md`).**
  - **The per-project part holds.** A copied project costs **0.052 s** against 1.44 s built (medians of five, alone).
    In pytest runs at load 10 to 15 the median copy was about 0.17 s. No test's outcome differs: 0 of 115 across
    SEL-183's five files, the contract test and the serial transcript, which passes on copies, so no test keeps
    building.
  - **The suite saving does not hold.** It is estimated at **about 240 to 750 test-seconds** (2 % to 6 %), against the
    predicted 1,700 to 1,900.
    - The count premise was wrong. `make_project` builds 522 projects in 511 tests (83 files; static count,
      `data/suite_projects.txt`), not 1,560 × 0.87. The 1,560 was SEL-183's count of every scaffold-class test.
    - Of the 522, 32 name the test's own directory and build as today, and 27 pass parametrized options of their own,
      so each of those pays one template build.
    - `test_dispatch_launch.py`'s 35 projects come from its own fixture and do not move. ADDENDUM 01 kept that
      fixture out of scope.
    - The fixture's measured share fell from 7.6 % to 3.2 % in `test_dispatch_parallel` and from 3.1 % to 1.6 % in
      `test_sel098_kept_hold`. It did not fall in `test_sel024_gate_record`, where no call's options repeat.

### 3. The tree read once per pass state (port: workspace, first slice). Size: M. Measure first.

- **Measured.** git is 365 s of the five files' 1,556 s (23 %), over 12,965 calls. The single `ten_passes` test makes
  623 calls. `tree_state` runs 10 to 11 times in one launching pass (`data/cprofile_summaries.txt`). `rev-parse` is
  2,013 of `test_dispatch_launch.py`'s 4,059 calls.
- **Change.** Step 1, measurement only: log every git question a pass asks, with the pass state it was asked in, and
  count the repeats asked between two writes. Step 2, only if step 1 finds repeats: the pass asks the workspace port
  once per state and hands the facts to the rules.
- **Hypothesis.** Step 1 finds at least a third of the calls repeat a question already answered in the same state. If
  so, step 2 saves **at least 7 % of the five files' time**.
- **Refuted if** step 1 finds fewer than 15 % repeats. In that case step 2 is not built, and the seam's RESULT says so.
- **Landed (SEL-192, measured; `docs/evidence/sel192/repeats.md`, `before_after.md`).**
  - **Step 1 holds.** 45.4 % of 12,606 git calls repeat a question already answered in the same state (5,718
    repeats). 66 % of the repeats are one question: `worktree.anchor` asks for the git common directory every time
    `config_path` resolves a state file. The repeats are cheap, about 16 ms each, 98 s in all.
  - **Step 2 was built for the invariant facts only.** `seldon/core/workspace_port.py` makes a pass ask a path's
    common directory and top level once. It removed **2,814 calls (22.3 %)**, estimated at **44 s, 3.8 %** of the
    five files' 1,171 test-seconds (one asking timed at 15.7 ms). No test's outcome changed (0 of 126).
  - **The 7 % does not hold, and could not.** Every in-pass repeat together is about 5.7 %. The state questions
    (`status`, `rev-parse HEAD`) are not remembered, because 63 of their answers moved without a git write.
  - Left for later, measured: seven `tree_state(...)["branch"]` call sites that run a `status` they discard.

### 4. Launch planning (rule; the rule exists). Size: S. The first *rule* seam.

- **Rule.** `core/dispatch.py:694 plan_launches`, `touches_overlap` :678, `fifo` :3549, `finished_first` :3568,
  `core/optimistic.redrive_first`. All are pure today. There are 50 in-process tests in
  `tests/test_dispatch_concurrency.py`.
- **Tests that move.** Their rule claims move to the in-process tests, and the missing ones are added:
  - `tests/test_dispatch_parallel.py::test_overlapping_tasks_serialize[two_neo4j_tasks]`;
  - `tests/test_dispatch_parallel.py::test_overlapping_tasks_serialize[overlapping_paths]`;
  - `tests/test_dispatch_parallel.py::test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones`;
  - `tests/test_sel098_kept_hold.py::test_the_holders_redrive_goes_first_among_launches`.
  The stage keeps one or two of them whole-pass, for the wiring.
- **Seeds to re-run:** those failing `test_dispatch_parallel.py` or `test_sel098_kept_hold.py` in
  `docs/evidence/sel163/`.
- **Hypothesis** (`docs/evidence/sel183/prediction.md` H1 to H3): a saving of **99 to 180** test-seconds in SEL-175's
  gate and 134 to 286 in SEL-172's. The selection share of `plan_launches` goes from 22.5 % to about 21.0 %.
- **Also builds the first sensor** (AD-041-R6 (a)): each merge reports, by name, the new tests that enter through the
  scaffold.

### 5. The merge decision (rule; extract). Size: M.

- **Rule to extract** from `commands/dispatch_worktree.py:_merge` (:2062-2371):
  - the regate-on-overlap decision (:2200-2219);
  - the "main moved only by housekeeping" decision (:2305-2312, copied in `_regate_unchanged` :3790-3798);
  - the call to the pure `worktree.check_union_text` (:381).
  The extracted function is `merge_decision(facts) -> decision`.
- **Tests that move:** the R1 and R2 tests of `tests/test_dispatch_parallel.py` in `classification_next4.md`: R2 171 s,
  plus `test_a_duplicate_event_id_in_a_union_file_is_merge_blocked` (R1, 74.6 s), in SEL-172's gate.
- **Hypothesis.** A saving of 150 to 220 test-seconds in SEL-172's gate terms.
- **Also builds the second sensor** (R6 (b)): any rule module that imports an adapter or an effect module is
  reported.

### 6. The gate record (rule; extract). Size: M.

- **Rule to extract:** `commands/dispatch_worktree.py:_ensure_record` (:2521-2547) and `core/gate_record.coverage`
  (:245-258). `GR.parse` (:115) is already pure.
- **Tests that move:** the R2 tests (199 s) and the R1 load tests (26 s) of `tests/test_sel024_gate_record.py`.
- **Hypothesis.** A saving of 150 to 200 test-seconds in SEL-172's terms.

### 7. Finish classification (rule; extract). Size: M.

- **Rule to extract:** the if/return cascade in `commands/dispatch_worktree.py:finish_session` (:1250-1300+), which
  becomes `classify_finish(facts) -> outcome` beside the pure `interruption.classify`.
- **Tests that move:** in `tests/test_dispatch_launch.py`, the failing session, the zero exit with no RESULT, and the
  RESULT not committed (119 s in SEL-172's gate). Others will be found by grepping for `EVENT_FINISHED` assertions.
- **Hypothesis.** A saving of 80 to 110 test-seconds from these three. The seam counts the rest.

### 8. Seldon's register read through the workspace port (port). Size: S.

- **Measured.** `qc.parallel_records` takes 2.1 s per read (330 records from 545 files) and reads the source
  checkout's register. `status` reads it twice. A change to it selects 13 files (1,833 s).
- **Change.** The pass reads the opt-in records once through the workspace port and hands `parallel_opted_in` its
  records. Tests that are not about opt-in get a stand-in register.
- **Hypothesis.** **2 s per read avoided**. The seam counts the reads in a whole-suite run before predicting a total.
- **Refuted if** fewer than 100 reads happen in a suite run (under 200 s).
- **Refuted, not built (SEL-219, measured; docs/evidence/seam8_register_read/prediction.md).** 99 register reads in one whole-suite run, under the plan's 100; 668.8 s at load 45 to 65, 2.8 to 4.0 s a read alone. The cost is in the read itself (1,172 yaml.safe_load calls for 586 register files), not in reading it again.

### 9. to 12. The rest, by measured gate seconds (SEL-172)

- **9. Eligibility** (about 97 s). Move `evaluate`'s git reads (c1 `is_tracked`, c11, c12) to the pass, so that
  `evaluate` takes them as facts. Tests: `test_dispatch_launch.py` numbers 3, 13, 14 and 17, and the
  `parse_concurrency` test in `test_dispatch_parallel.py`.
  - **Refuted, not built (SEL-227, measured; docs/evidence/seam9_eligibility/prediction.md).** The reads it would move
    are 18 git calls and 0.46 s alone across the five tests (30.75 call-seconds), under 2 s at any measured gate load,
    against a 10 s bound. The 97 s was the tests' whole gate time, not the reads'.
- **10. Reconcile** (about 61 s). Turn `core/reconcile.py:classify` into a pure function of entries, texts and the
  time. Tests: numbers 28, 30, 31, 32 and 35 of `classification_launch.md`.
  - **Refuted, not built (SEL-238, measured; docs/evidence/seam10_reconcile/prediction.md).** The reads it would move
    out of `classify` (6 git status calls, 4 filing reads, 2 mtimes, the configuration reads) are 0.34 s alone across
    the five tests (17.45 call-seconds), under 3 s at any measured gate load, against a 10 s bound. Tests 31 and 35
    never call `classify`. The 61 s was the tests' whole gate time, not the reads'.
- **11. Standing conditions and pass entry** (about 45 s). Make `_stop_already_observed`,
  `_lease_acquisition_already_refused` and `dispatch_once`'s early refusals rules over the last events. Tests: numbers
  9, 10, 19, 20 and 21.
  - **Refuted, not built (SEL-239, measured; docs/evidence/seam11_standing_conditions/prediction.md).** The reads it
    would move (the event-store reads behind the two suppressions, 0.005 s, and the pass-entry reads before the lease,
    0.47 s) are 0.48 s alone across the five tests (6.00 call-seconds), about 1.5 s at SEL-172's gate load, against a
    10 s bound. The commit gate's `ensure_installed` (2.83 s, about 0.25 s a pass) is not a rule over the events and
    would not move. The 45 s was the tests' whole gate time, not the reads'.
- **12. The launch environment** (about 33 s and parts of two more tests). Turn `_run`'s environment (:3209-3214) into
  `session_env(environ, allowlist, child_id, extra)`. Tests: numbers 3 (its second half) and 4.
  - **Refuted, not built (SEL-240, measured; docs/evidence/seam12_launch_environment/prediction.md).** A rule seam:
    it would retire row 4 (`test_a_none_task_never_inherits_an_allowlist`, 5.75 s alone) to in-process tests (under
    0.02 s) and keep row 3 whole as the wiring test, since the half of row 3 that stays still runs the pass. Net
    5.73 s alone (6.35 s if row 3 were the one retired), about 9.1 s at SEL-172's gate ratio, against a 10 s bound
    on seconds alone. The 33 s was row 4's gate time before seams 1 to 3 (21.2 s alone then).

Release and promotion, and the check-in (`core/stations.py`), were not measured by SEL-183. They will be ordered when
the items above have landed.

**Measured by SEL-242** (task 98a44881; `docs/evidence/unmeasured_seams_release_checkin/prediction.md`), with
`hooks.ensure_installed` and the launch pass, against the 10 s bound alone:
- Release and promotion is refuted as a rule seam: 8.2 s alone, even if all 11 of its decision tests retire.
- The release step inside a pass is refuted: its 25 ms is the pass's first ask of the git common directory, which the
  next `config_path` would pay, so a stand-in moves it and saves about 0.002 s a pass.
- The check-in is refuted: its stand-in-able time in passes is 5 to 6 s alone. The rest is `run_check`, the Parts'
  own declared commands.

Two candidates are above the bound and are ordered below as items 13 and 14.

### 13. and 14. Added by SEL-242 from its measurement

- **13. The commit gate's check in every pass** (about 220 gate s; 163 to 970 at the per-file extremes).
  `hooks.ensure_installed` costs 0.249 s a pass alone: about eight git calls in `hooks.status`, asked before the
  lease on every pass. It is 11.45 s alone in `test_dispatch_launch.py` by itself, and a change to it selects 78 files
  and 6,481 s. Change (port: hooks, in seam 1's form): the pass receives `ensure_installed` through a port. Whole-pass
  tests that are not about the hooks get a stand-in that returns what the real call returns on the scaffold, whose
  hooks `install_commit_gate` installs. `test_hooks.py`, `test_sel052_hook_path.py`,
  `test_desk004r_tool_commits_what_it_writes.py` and every test asserting an install, a missing-hook refusal or a
  hook commit keep the real call. A contract test runs the scaffold through both and asserts the same result. Measure
  first whether `hooks.status` can read its five `git config` values in one call: that would make the real call
  cheaper in production too, and the stand-in might then not be needed.
  - **Hypothesis.** A saving of **163 to 336 gate test-seconds**: the per-file shares 2.6 % to 5.3 % of the 6,307
    gate seconds outside the hook files.
  - **Refuted if** the saving measured in the gate JUnit is under 100 test-seconds, or if any test's outcome differs
    with the stand-in.
  - **Landed (SEL-243, measured; `docs/evidence/seam13_ensure_installed/prediction.md`, `before_after.md`).** Built
    as the one-call read, not the stand-in. Part A measured `ensure_installed` on the scaffold: 11 git calls (0.19 to
    0.24 s), seven of them `git config` reads. One `git config --show-scope --show-origin --list -z` read
    (`hooks.ConfigListing`) makes it 5 calls and 0.09 to 0.10 s. A stand-in on top would then have added 96 to 105
    gate s, at the bound, so the task's step 2 chose the one-call read. It is cheaper in production too (about 0.10 s
    every pass), and every whole-pass test keeps the real hook check. Found: 54 % of the call removed (0.192 s to
    0.088 s); `test_dispatch_launch.py` alone 136.26 s to 130.04 s (6.22 s; predicted 6.0 to 6.5). No test's outcome
    differs (0 of 191 across the eight files run alone). Suite, **estimated**: **119 gate test-seconds (88 to 181)**,
    about **108 net** of the contract test's ~11 gate s. The merge gate's JUnit is the measurement. The include trap
    (`--local --get` does not follow an `include.path`; the listing reports included entries under the including
    scope) is handled by origin and pinned by the contract test.
- **14. The status reads the branch-only sites discard** (about 147 gate s; 88 to 280 at the extremes). Seven call
  sites read only `tree_state(...)["branch"]`: `_reconcile`, `_record_own_lines`, `_record_journals`, `_push`,
  `_commit_shared`, `_merge` and `commit_journal_append`. Each one also runs `git --no-optional-locks status
  --porcelain` and discards it: about 24 ms a call, 136 calls in `test_dispatch_launch.py` (3.21 s alone), and about
  0.2 s of every launching pass in production. SEL-192 measured this and left it (`docs/evidence/sel192/before_after.md`).
  Change (port: workspace, second slice): these sites ask the branch alone, which is `tree_state`'s own first git call.
  No other event, criterion, refusal or read changes.
  - **Hypothesis.** A saving of **88 to 280 gate test-seconds** (median 147), and about nine fewer `git status` calls
    in a stub launching pass.
  - **Refuted if** the saving measured in the gate JUnit is under 50 test-seconds, or if any test's outcome differs.
  - **Landed (SEL-245, measured; `docs/evidence/seam14_branch_only_reads/prediction.md`, `before_after.md`).** Built
    as written. `D.current_branch` is `tree_state`'s own first git call (`_branch_read`, which `tree_state` now calls),
    and the seven sites ask it; `tree_state` and its `dirty` readers are unchanged. Part A re-measured the base: 136
    discarded status calls in `test_dispatch_launch.py` alone (3.56 to 3.83 s; SEL-242 had 3.21 s), 567 calls and
    28.89 s (2.15 % of 1,341 test-s) in the eleven-file share sample, and 9 in one stub launching pass. Predicted 137
    gate s (81 to 259). Found: every discarded call removed (357 to 221 status calls in the launch file, 1,443 to 876
    in the share sample); 22.8 ms saved a site, interleaved (43.6 to 20.9 ms). The files' wall seconds did not resolve
    the saving under load (the launch file's base spread is 11 s). No test's outcome differs (0 of 377 across ten
    files and the share sample). Suite, **estimated**: **137 gate test-seconds (81 to 259)**, about **107 net** of the
    seam's own test (~30 gate s). The merge gate's JUnit is the measurement.

## What the plan predicts in total

Items 1, 2, 4, 5, 6 and 7 are predicted to save **3,700 to 5,900 test-seconds**, 31 % to 49 % of SEL-175's suite.
Items 1 and 2 account for most of it. At six workers this would cut about 10 to 16 minutes from a 45-minute whole-suite
gate, and a similar share from a selected gate, because selection does not change which tests are expensive. This
total is a sum of untested hypotheses. Each seam's measured result replaces its line. Item 1 has landed (SEL-184):
its 1,500 to 3,200 is replaced by an estimated 1,214 to 2,496, from a measured per-file probe share of 0 %. Item 2
has landed (SEL-187): its 1,700 to 1,900 is replaced by an estimated 240 to 750, because `make_project` builds 522
projects, not about 1,360. Item 3 has landed (SEL-192). It was not in the total; it adds an estimated 3.8 % of the
five files, about 44 test-seconds there. Item 13 has landed (SEL-243) as the one-call read: an estimated 119 gate test-seconds,
about 108 net of its contract test. Item 14 has landed (SEL-245): an estimated 137 gate test-seconds, about 107 net of
its test. With it, every item the plan holds has landed or been refuted; no item is left ready.
