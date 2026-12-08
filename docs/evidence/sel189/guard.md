# SEL-189 guard: what would have shown the testing bottleneck early, from records that already exist

**Proposed, not built.** No stop, alert or check-in is proposed (task stop condition 2). Each sensor is a reading
shown where the gate's record is already read (`seldon go`, the coordinator's check-in), as AD-041-R6's two sensors
are for seldon. Every one reads a record each repository already writes. The prior art is AD-041 (R5: a test lives
at the layer of its claim; R6: per-merge sensors that report and stop nothing), `~/GitHub/CLAUDE.md` section 16
("a change adds a sensor by default"), and the individuals (XmR) chart seldon already uses for its gate budget
(`seldon/core/gate_budget.py` `monitor_rows`, `seldon/core/stations.py` `xmr_limits`).

## The sensors

| # | sensor | record it reads | when it would have shown, by the record |
|---|---|---|---|
| G1 | **Heavy share of new test files, per merge.** The test files a merge adds, and how many match the repository's declared heavy-fixture markers. This generalises AD-041-R6(a) from "enters through seldon's scaffold" to a list each project declares (`tools/heavy_markers.json` is a first draft for four). | the merge's diff (git); the project's marker list | **book:** 71 % in its first week (W48), 17 of 24 files. **hazbrief:** 46 % in W46, the week before HB-223 had to build a store. **seldon:** 31 % in October, when 25 of 81 new files took the scaffold. **factory:** 41 % falling to 31 % at 0.2–0.4 s a test, a reading that clears it. |
| G2 | **Seconds per test of the new tests, per merge,** against the suite's median test. | the gate's JUnit, which seldon's gate runner already writes beside each gate (`logs/dispatch/*.junit.xml`, `*.meta.json`) | **book:** new heavy files at 1.5–3.0 s a test against a 0.026 s median, from W48. **hazbrief:** heavy files at 4.2–4.6 s a test in W45–W46 against 0.009 s. |
| G3 | **Gate wall time, per gate, on an individuals chart** with limits from its own history and the latest window beside it (section 16's long-run and recent record). | `gate_run` events (`seconds`, `tier`) in each repository's store; squiddy's kit-pass gate logs | **book:** 215 s at CTAI-024 (11-28, 54 tests) to a 1,461 s median by 12-05, a sevenfold rise in eight days. **squiddy:** 2,081 s (11-27) to 5,052 s (12-05). **hazbrief:** full gates at 3,000–5,300 s and a 7,200 s timeout on 12-02. |
| G4 | **Concentration, per scheduled full run:** the share of test-seconds in the costliest 10 % of tests, and the ten costliest files named. | the scheduled or newest whole-suite JUnit | 97 % hazbrief, 94 % book, 92 % squiddy, 69 % factory. The named files are the first reading list. That list is how this task found every seam. |
| G5 | **The same check run from many test files:** a generator's `--check` (or any child command line) started by tests in more than one file. | test sources (a regex per project, as `tools/heavy_markers.json`); or the argv the gate recorder already records (SEL-094, SEL-107) | **book:** four generators re-checked from four files, about 13 ledger replays a gate, 572 s. |
| G6 | **Task-named test files, per merge:** new test files whose name carries the task id (`test_ctai067.py`, `test_review009f1.py`), the residue indicator. | the merge's diff | **book:** nearly every file. 23 test files (173 s) and 256 scripts are residue by reading. |
| G7 | **squiddy: a per-test record from the kit pass.** The kit pass writes totals only, so G2, G4 and G5 cannot be read for squiddy. Its newest per-test record (SQ-141, 11-15) predates 829 of 3,712 tests. Proposing that `record-pass` keeps its JUnit beside `checkpoint.jsonl` is a squiddy change, for squiddy to decide. | none today | it would have shown when the 0.70 to 1.38 s per test rise of 11-27 to 12-05 came from tests and when from host contention |

G1 and G2 together are the early signal. A rising share of new files that build the heavy fixture, at
orders of magnitude above the median test, appeared in the book's first week, in hazbrief's third, and in seldon's
second month. G3 is the late signal: it rises only after the tests that cause it have merged. G4 is how to act on
it.

## Where a project's instructions should say that a rule's first test calls the rule

1. **`~/GitHub/CLAUDE.md` section 5 ("Test What Matters").** Every session reads it, and every repository's suite
   grew under its "Every feature has tests". It does not say at which layer. AD-041-R5's sentence would go there:
   *a rule's first test calls the rule; a test that drives the whole machine names in its docstring the wiring
   claim no rule test can make.* Section 15 item 8 (the kill test) would gain: the kill-and-resume test is run once
   per loop form, in the unit that owns the loop, not copied per driver.
2. **Section 11 (CC task standards), the success criteria.** A task's checks are what its session writes as tests.
   "Every feature has tests", read inside a product, became a task-named test file per task (G6).
3. **The product repositories' own `CLAUDE.md`, as `seldon project new` scaffolds it.** It would say that a product
   is checked at merge against shared standards by the machinery: conformance, manifest, release, generated files
   current. It would also say that code any project would need belongs in its unit (squiddy, seldon, factory, the
   Library) and is tested there (`critical-thinking-ai.md` section 8).
4. **AD-034-R26's gate command.** It is required of every merging repository and has no stated content. The first
   product's form (the whole local `tests/`) was copied by the rest (`critical-thinking-ai.md` section 7). Whatever
   the operator decides a product's gate is, it should be written where `dispatch adopt` and `project new` ask for
   the command.

Items 1 and 2 change the constitution and items 3 and 4 change seldon's decisions. Each is the operator's to rule
on, so this task builds none of them.
