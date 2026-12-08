# ADDENDUM 01 to 2026-12-07_SEL-187_seam_2_a_whole_pass_tests_scaffold_project_is_copied_from_a_template_built_once_and_not_built_per_test: the copy must install the stand-in for its own path, and SEL-184's figures replace the task's

**Author:** OODA knowledge source on 7e14f1ca (AD-038-R16)
**Date:** 2026-12-08
**Source:** `cc_tasks/2026-12-07_SEL-184_seam_1_the_controls_planted_probe_is_called_through_the_sessions_port_and_whole_pass_tests_use_its_stand_in_RESULT.md`; `tests/dispatch_scaffold.py:55-121` and `seldon/core/sessions_port.py:88-103` at HEAD.

SEL-184 landed in the file this task changes. Read this addendum with the task. It adds no Part and no Premise, and it does not widen `Touches`.

## 1. `real_probe` is a per-test registration, not a build option

- `make_project` gained `real_probe: bool = False`. When it is false, the function's last step is
  `sessions_port.use_stand_in(p)`. That call adds `str(Path(p).resolve())` to a process-wide set. `for_project` returns the stand-in only for a path in that set (`sessions_port.py:91-103`).
- The registration is keyed by the project's **own resolved path**. A stand-in registered on the template's directory does nothing for a copy.
- So `real_probe` is an option the template **covers**. It changes no bytes on disk. Do not send `real_probe=True` down the "builds as today" path. The copy path must end exactly as the build path does: `use_stand_in(<the copy's path>)` unless `real_probe=True`, and nothing when it is true.
- **Why this needs its own test:** a missed registration changes no outcome. SEL-184's contract test shows the stand-in and the real probe give equal results. A copy that skips the registration would pass step 2's equality test and every whole-pass test, while silently paying the real probe again (about 10 s per test that launches; SEL-184 measured a median of 10.2 s). Step 4's timing would show it only as a smaller saving.
- Step 2's test therefore also asserts, for a copied and a built project alike:
  - `sessions_port.for_project(p) is sessions_port.STAND_IN` by default;
  - `sessions_port.for_project(p) is sessions_port.REAL` with `real_probe=True`;
  - `sessions_port.for_project(<template dir>)` is not what makes the copy's assertion pass. Assert it on the copy's resolved path.
- `tests/test_dispatch_launch.py:99` also calls `use_stand_in` from its own `project` fixture. That fixture is outside `Touches`. Leave it alone.

## 2. The task's "Observed" figures moved; re-measure as the task already says

- `tests/test_dispatch_launch.py` went from 385.9 s to 335.4 s (serial runs, after measured on a loaded machine). The probe is 0 s in it now.
- `make_project` itself did not change cost. The probe runs in the pass's `_controls_gate`, not in the fixture. So the fixture's 1.74 s a test is now a larger share of that file than 16 %: about 18 % on SEL-184's after figure.
- Measure step 4's "before" on this branch's base (SEL-184 merged), not on SEL-183's numbers. The prediction stays the plan's, unchanged. Write the moved base beside it in `before_after.md`.
- Raw logs: `docs/evidence/sel184/before_after.md`, `docs/evidence/sel184/data/`.

## 3. Seeds: the expected catchers changed

- SEL-184 found **S21** (`dispatch_scaffold.py:install_commit_gate`) caught by 39 tests: all 35 of `test_dispatch_launch` and 4 of the 5 in `tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py`.
- With a template, `install_commit_gate` runs once per session or worker, not once per test. A seeded break should still reach every copy. That holds only if the template is built from the seeded code in the same run, and not cached across runs or reused from an earlier build.
- In step 5, compare S21's catchers with SEL-184's 39 by name, and list any that left.
- Include SEL-184's contract test file in step 4's and step 5's runs. It builds projects through `make_project` and is the test that pins section 1.

## 4. Not in this task

- SEL-184's RESULT says the 11 files that build projects without the scaffold (about 971 s, excluding the three that keep the real probe on purpose) could move to seam 2.
- That is not plan item 2 as written, and those files are outside `Touches`. Do not move them here (AD-041-R7: one seam, as written).
- Name them in the RESULT's open items if the template makes moving them cheap.
