# RESULT: SEL-195, seam 5: the merge decision is extracted as a rule and tested in process

**Tests moved and kept:**
- The rule claims of plan item 5's four whole-pass tests are now in process: `tests/test_merge_decision.py`, 11
  tests, each on its scaffold test's own facts.
- Of the four whole-pass tests, **1 was retired and 3 were kept**. Each was decided by a hand-made break of its
  wiring:
  - `test_a_busy_shared_ledger_does_not_cost_a_merge_attempt` was **retired**. Its wiring break (WB4) also fails five
    other whole-pass tests.
  - `test_main_moving_under_the_write_set_reruns_the_gate[green]` is **kept**. It is the only test that catches WB5,
    a green re-gate that blocks.
  - `[red]` is **kept**. It is the only test that catches WB2, a red re-gate that does not block.
  - `test_a_duplicate_event_id_in_a_union_file_is_merge_blocked` is **kept**. It is the only test that catches WB3b,
    the union verdict never read.

**Seconds before and after:** about **16 test-s saved in SEL-186's terms**. That is the retired test's 16.27 s less
about 0.3 s of new in-process tests, about 2.8 s of a six-worker gate's wall. The file A/B cannot resolve it: two runs
of the same base files differed by 415 test-s.

**Predicted against actual:**
- H2, H3, H4, H5 and H6 hold.
  - H2: the predicted one test was retired and the other three kept.
  - H3: 16 s, under 60 s, as predicted. The task said to extract the rule anyway, and the rule was extracted.
  - H4: every rule break is caught in process.
  - H5: no outcome changed.
  - H6: the selection share stays above 40 %.
- **H1 is refuted as written:**
  - The new file took 3.1 test-s in the loaded branch run, against a bound of 0.5 s. The call times were all
    0.005 s or less. The 3.1 s was setup charged to each xdist worker's first test.
  - The file alone at `-n 4` on a quiet machine took 0.32 s.
- One reason in H2 was incomplete. WB4 is caught by five other tests, not only by `test_sel078_store_lock.py`'s.
- The plan's 150 to 220 s (SEL-172's terms) is refuted. Those four tests hold 75 s in SEL-186's terms, after
  seams 1 and 2, and three of them must keep their pass.

**Gate minutes a merge-decision change now costs:** a change to `merge_rule.regate_decision` or `housekeeping_only`
selects **4,447 test-s (43.7 %)**, down from 4,463. That is **about 12.9 minutes** at SEL-186's parallelism of 5.75.
A change to `union_verdict` or `check_union_text` selects 4,594 s (45.1 %), about 13.3 minutes.
- This seam cannot shrink that, and `prediction.md` H6 said so beforehand. Reach is recorded per file, and every
  whole-pass merge test reaches the rule through `_merge`.
- The merge gate's own run is capped by SEL-186's budget of 1,000 unit-s, not by this seam.

**Seams 1 to 5, the running total against the plan:**

| seam | plan predicted | measured or estimated |
|---|---:|---:|
| 1, SEL-184 | 1,500 to 3,200 | 1,214 to 2,496 |
| 2, SEL-187 | 1,700 to 1,900 | 240 to 750 |
| 3, SEL-192 | ≥ 7 % of the five files (not in the plan's total) | 44 (39 to 58) |
| 4, SEL-193 | 99 to 180 | about 25 |
| 5, SEL-195 | 150 to 220 | about 16 |
| **seams 1 to 5** | **3,449 to 5,500** (items 1, 2, 4 and 5) | **about 1,534 to 3,345** |

All figures are test-seconds.
- The measured column mixes terms: seams 1 and 2 are whole-suite estimates, seam 3 is on its five files, and seams 4
  and 5 are SEL-186's.
- The plan's whole total is 3,700 to 5,900 for items 1, 2, 4, 5, 6 and 7. Seams 1 to 5 have delivered 1,534 to
  3,345 of it, which is 41 % to 90 % of that total's low end.
- Seams 4 and 5 together are 41 s against the 249 to 400 s that plan items 4 and 5 predicted. Both rule seams
  retired only the whole-pass tests whose wiring another test already made. This matches SEL-188R's point that rule
  seams pay only when their two-claim tests give up the pass.

**Date:** 2026-12-08. **Task:**
`cc_tasks/2026-12-08_SEL-195_seam_5_the_merge_decision_is_extracted_as_a_rule_and_tested_in_process.md` (no
addenda). **Governing:** AD-041-R1, R2, R5, R7, R8; plan item 5; SEL-188R `plan_extension.md` R5.
**Evidence:** `docs/evidence/sel195/`:
- `prediction.md`, committed (`92fe7710`) before the first change;
- `before_after.md`;
- `hand_made_breaks.txt`;
- `data/` (the JUnit of every run, `timing.txt`, `selection_share.txt`, `retired.txt`);
- `tools/`.

Recall used: seldon:2026-12-08_SEL-193_seam_4_launch_plannings_rule_claims_move_to_in_process_tests_RESULT, seldon:2026-12-08_SEL-188R_every_scaffold_test_is_classed_as_rule_or_wiring_and_the_whole_migration_is_sized_writing_only_its_own_evidence_RESULT, seldon:2026-12-08_SEL-192_seam_3_the_tree_is_read_once_per_pass_state_measured_first_RESULT, seldon:2026-12-07_SEL-187_seam_2_a_whole_pass_tests_scaffold_project_is_copied_from_a_template_built_once_and_not_built_per_test_RESULT

- **SEL-193:** I reused its method and harness: decide each test by a hand-made wiring break over the reach-table
  files, and read the saving from the retired test's own seconds. I expected most tests to stay, and three did.
- **SEL-188R:** I treated its two one-claim tests as two-claim. The duplicate-id test turned out to be a sole wiring
  carrier.
- **SEL-187 and SEL-192:** I counted the tests and their seconds before predicting. Before writing the bounds, I
  found that the four tests hold 75 s, not the plan's 246 s.

## What was done

1. **Prediction** (`92fe7710`, the branch's first commit). It counted plan item 5's four tests in three gate JUnits,
   recorded each test's claims, and stated H1 to H6 with their refutation clauses.
2. **The rule** (`7d029961`): `seldon/core/merge_rule.py`.
   - `regate_decision(moved, writes, union, gate_declared)` returns `{action: none | regate | regate_unavailable,
     overlap}`.
   - `housekeeping_only(arrived, union_of_arrived, shared_paths)`.
   - `union_verdict(texts, key)`, over `check_union_text`. `check_union_text` moved here unchanged, and
     `worktree.check_union_text` is now an alias of it.
   - `_merge` calls all three, and `_regate_unchanged` calls `housekeeping_only`. The copy of the housekeeping rule in
     both places is gone.
   - The module imports only the standard library (AD-041-R1).
3. **The rule tests:** `tests/test_merge_decision.py`, 11 tests.
4. **Whole-pass tests decided** (AD-041-R5):
   - The busy-ledger test was removed. A comment where it stood names its rule test and the five tests that carry
     its wiring.
   - The kept tests' docstrings each name the wiring claim, the break that only they catch, and the rule test.
5. **Breaks and seeds:**
   - WB1 to WB5 ran on the base. WB1, WB3b and WB4 ran on the branch.
   - RB1 to RB3 ran on the base and on the branch.
   - Seeds S04, S13, S14, S15, S21, S01, S02, S03 and S08 each ran alone on the branch.
   - See `before_after.md` sections 1 to 4.

**No event, refusal, exit code or merge outcome changed (AD-041-R8).** On the base, 16 of 16 tests passed in the two
touched files. On the branch, 26 of 26 passed: the same 15, unedited except for docstrings, and the 11 new tests. The
four WB4 files (`test_dispatch_parallel`, `test_sel038`, `test_sel042`, `test_sel078`) passed 46 of 46 on the branch
with no break (`hk_branch_none`). The union-check
callers in `test_worktree_shared_state.py` and `test_attr001_union_attribute.py` passed (32 of 32).

## What was not done, and why

- **The plan's item 5 says it "also builds the second sensor (R6 (b))". I did not build it.**
  - AD-041-R6 says the sensor is counted at the gate and shown where `seldon go` reads the gate record. That is
    `seldon/commands/go.py` and the gate's command modules, which are outside this task's `Touches`
    (`seldon/commands/dispatch_worktree.py`, `seldon/core/`, `tests/`, `docs/evidence/sel195/`). Sensor (a) was
    deferred by SEL-193 for the same reason.
  - **For the coordinator:** sensors (a) and (b) need one filing that touches the gate record's reader and `go.py`.
- **`docs/architecture/dispatcher_architecture.md` is not updated.** Its "merge decision" row in section 2 and the
  `worktree.py` row in section 4 still describe the rules as inline in `_merge`. The file is outside `Touches`. The
  next filing that touches `docs/architecture/` should point both rows at `core/merge_rule.py`.
- **The rest of SEL-188R's R5 stage was not migrated:** 205 tests, among them the evidence gate, the gate record and
  the kept hold. This task did plan item 5 as written, as SEL-193 did item 4.
- **The reach table was not re-recorded.** That needs a whole-suite run, which this session must not run.

## For the coordinator

- **A coverage gap: WB3 is caught by no test.** WB3 removes the block at `_merge`'s first union check. Every test
  that reaches the check also has main move inside the lease, and the second check there catches the duplicate. A
  round whose main does not move in the lease relies on the first check alone, and nothing tests that. It is not a
  behaviour fault, so no Issue was filed (R8 asks for one only for a behaviour believed wrong). A one-line fix would
  be a rule-wiring test that pins `merge_attempts` and has no journal lines. It is noted here for the next R5 filing.
- **SEL-188R's classification of two tests needs correcting.** It classed the duplicate-id test (R1) and the
  busy-ledger test (R2) as one-claim, "moves". The duplicate-id test is a two-claim test and the only carrier of its
  wiring. The busy-ledger test was retired.
- **RB1 shows a rule claim no whole-pass test made:** union files left out of the overlap. Only the new rule tests
  catch its break. This is the second seam where the rule test is stronger than the scaffold tests (AD-041 section 8,
  lesson 5).

## Spend

Part A was recorded by `seldon dispatch part-complete` at 197,743 tokens and 4,425 s of wall time. Part B's figure is
on its own `part_complete` event. `part-complete` does not write spend into the RESULT.
