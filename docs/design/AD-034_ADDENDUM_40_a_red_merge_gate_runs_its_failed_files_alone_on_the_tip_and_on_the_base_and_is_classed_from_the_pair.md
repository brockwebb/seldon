# AD-034 ADDENDUM 40: a red merge gate runs its failed files alone on the merged tip and on main's base, and is classed from the pair

**Date:** 2026-12-10. **Status:** Accepted. Decided in the task that builds it, SEL-214
(`cc_tasks/2026-12-10_SEL-214_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an.md`, task
`fa7e3217`, filed by seldon DIAG-006). Its step 3 says "Record the rule as an AD-034 addendum with its prior art and
each parameter's reason". The operator may override it afterwards.
**Amends:** AD-034-R42 as amended by ADDENDUM 38 (Amendment 38.1). Its once-only rule is not touched.
**Reads, does not amend:** AD-034-R26 (a merge lands only on a gate that passed on the tip it merges), R33 (the
`gate_run` record), R34 (a passing record of a clean tree is evidence), R39 (the closure).
**Numbering:** ADDENDUM 39 is SEL-220's (test ceilings), filed before this one; this takes 40.
**Code:** `seldon/core/gate_plan.py`:
- `load_red_alone`, `alone_class`, `alone_plan`, `run_alone`, `alone_pair`, `class_from_alone`, `flake_payloads`,
  `emit_flakes`;
- `runs(alone=...)`, `red_class`'s base reading, `R42_CLASSES`.

`seldon/commands/dispatch_worktree.py`: `_merge`'s `red_shared` and `red_alone`. `seldon/commands/gate.py`:
`seldon gate alone`.
**Tests:** `tests/test_a_red_merge_gate_runs_its_failed_files_alone_on_the_tip_and_on_the_base.py`.
**Evidence:** `docs/evidence/red_run_alone/` (`observed.md`, `replay.md`, `replay.jsonl`, `tools/replay.py`).

## 1. Why

DIAG-006 read 52 `regate_red` blocks. SEL-163's `red_class` classes a red from the records alone: which files the
branch changed, and whether another task went red on the same file inside a day. That leaves three errors on record:

1. A red the branch caused in a file it did not change is classed `unshared`, and R42 re-gates it for a whole gate
   before it parks. SEL-168R and SEL-204 are both this case.
2. A test that fails a bound in seconds once looks the same as a red main. 23 of the 52 blocks were this.
3. A main's red is found only if a second task met it first. All 15 main classes in SEL-163's replay came from another
   task's red. No store holds a run on any block's base.

DIAG-008 and SEL-154 ran single red tests alone, in seconds. factory DIAG-001 called that run "the one observation
that would settle the rest".

## 2. Prior art

These are the held copies in factory `corpus/inbox/` (read for this addendum) and what ADDENDUM 38 quotes. The task's
Network line is `none`, so nothing was fetched.

- **Rerun the failing test on the same code; a pass on rerun is a flake, never a pass.** Luo and others, "An
  Empirical Analysis of Flaky Tests", FSE 2014 (`luo2014flakytests`), section 1: "at Google, a failing test is rerun 10
  times against the same code version on which it previously failed, and if it passes in any of those 10 reruns, it is
  labeled as a flaky test". Section 4: "the most common approach is to rerun the failing test multiple times on the
  same code". *Followed:* the tip run reruns the failed files on the tip they failed on, and a pass there is recorded
  as a flake (`gate_red_flake`), never as a pass. *Departed:* one rerun, not ten. Each run has a ceiling, and the
  replay found one rerun agreed with a second in 11 of 11 blocks. Luo section 4 also states the limit this keeps: "when the
  probability for a flaky test to change its outcome is low, rerunning it a few times may not be enough".
- **The run is alone, so a pass alone also covers an order dependence.** Luo section 3: tests become flaky when "new
  tests ... violate the isolation between tests". ADDENDUM 38 quotes Gruber and others 2021: order dependence is 59%
  of Python flaky tests. A red that passes alone did not come from the failing file's own behaviour at the tip. It
  came from timing, load or order, and the per-file record is what a register uses to tell which.
- **Culprit finding needs a PASSED and a FAILED either side of the change.** Memon and others, ICSE-SEIP 2017
  (`memon2017googletesting`), section II: "we know for sure the culprit CL for a breakage" only where there is no
  ambiguity between the PASSED and FAILED runs. A merge round has exactly one change between base and tip, so the two
  runs are the whole bisection. The same paper warns that "rerun tests that failed recently" mostly reruns flaky
  tests, which is why a recent red elsewhere (SEL-163's other-task reading) is weaker evidence than a run on the base.
- **A change is never charged for main's red.** Ananthanarayanan and others, EuroSys 2019
  (`ananthanarayanan2019green`): a red that also fails alone on the base is main's.
- **Named, not verified:** the Chromium commit queue's rerun of a failed test "with patch", then "without patch",
  is this design's procedure. DIAG-006 named it from memory; it is not held and was not fetched. DeFlaker (Bell and
  others 2018) is not held either (factory holds `bell2015electrictest`, a different paper), and its coverage signal
  needs data the gate does not record.

## 3. Ruling, as amended

<a id="AD-034-R42-SEL-214"></a>Amendment 40.1, of AD-034-R42: Where a project declares `dispatch.gate.red_alone`, a red at the merge gate that names failed test files first runs those files alone, once at the merged tip and once at the base the round rebased onto, each in a throwaway checkout the round makes and removes, never the primary and never the session's kept worktree, each under `red_alone.timeout_s`; each run is a `gate_run` record at call site `red_alone`, which is never merge evidence and is read only by `red_class`'s base reading. The red is then classed from the pair: `branch` when a file fails alone at the tip and passes alone at the base or the base does not hold it, whatever the branch changed; `main` when it fails alone at both, the base run being the evidence `red_class` names and `merge.main_red`; `flake` when it passes alone at the tip, with one `gate_red_flake` record per such test file. The block records the two runs (`merge.red_alone`) and the class from the records beside it (`records_class`). A run past its ceiling, a run that names none of the files it ran, or a commit git will not check out leaves the class as `red_class` gives it from the records; a red that names no failed file runs nothing and stays `unclassed`. A task whose newest finish is such a block classed `main`, `unshared` or `flake` is re-gated by the pass once main is green, once, as Amendment 38.1 states; `branch` and `unclassed` blocks wait for a person; a project without the key behaves as before.

### What the round does with a flake (the task's step 2, decided here)

The block stands and the flake is re-gated by R42 once main is green, as `unshared` blocks are. The rule is applied
once and is not retried in the round. Reasons:

- **The merge evidence rule holds as written.** Under AD-034-R26 a merge lands only on a gate that passed on the tip it merges. A pass of the failed
  files alone is not a gate of the tip. `gate_plan.runs` leaves `red_alone` records out of every evidence reader
  (`passing_record`, `last_failed_files`, `scoped_seconds`, `escapes`, `by_week`).
- **The task forbids retrying a red until it passes.** factory F-027 item 2 says red twice parks. A re-gate inside
  the round would be a second draw of the same gate on the same main. ADDENDUM 38's departure (a) is that a re-gate
  runs only after a later green main, so it is not the same draw.
- **This keeps today's treatment.** Before this addendum, a flake was classed `unshared` or `main`, and both are
  re-gated by R42. Classing it `flake` changes what is recorded and counted, not when it moves. What does change is
  that a `branch` red is no longer re-gated.

### Each parameter's reason

- **`red_alone` is off by default.** A project without the key records exactly what it did. A running release
  refuses an unknown `dispatch.gate` key and every pass dies (SEL-174R, ADDENDUM 34 section 5), so the key is set
  in a project's `seldon.yaml` only after a release that knows it is promoted. The switch-on is its own change.
- **`timeout_s`, each run's ceiling: no default; the project states it.** The replay
  (`docs/evidence/red_run_alone/replay.md`) ran under load 60 to 85:
  - single runs that finished took 8 to 247 s, and pairs 19 to 453 s (median 162 s);
  - the 52 files of SEL-136's red passed a 600 s ceiling on both tries.

  The task's refutation bound is that the pair costs less than a quarter of the red gate's own seconds at the
  median. seldon's red gates in the window ran 1,929 to 3,700 s (median 2,648 s), so a quarter is 662 s. For seldon
  the value to switch on with is 300 s per run: 21% above the slowest finished run, and a worst pair of 600 s, inside
  662 s.
- **`test_command` defaults to `dispatch.gate.test_command`.** The scoped tier already runs named files that way.
  A project with no slices has none, and must state one.
- **Both runs use throwaway checkouts, not the kept worktree for the tip.** The runs then differ only in the commit,
  which Memon's PASSED/FAILED pair needs.

## 4. What this does not do

- No test's own wait or ceiling is changed (SEL-215/SEL-220 own those).
- R42's once-only rule is unchanged.
- No whole suite runs on the base. Only the failed files run, and only once per tree.
- The red is not retried until it passes. One run per tree, and a flake is recorded as such.
- No reordering, hold or lift. The block goes through `_merge`'s `blocked` as before.
