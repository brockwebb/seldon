# RESULT: SEL-196, seam 6: the gate record is extracted as a rule and tested in process

## The migration so far (Part A, `docs/evidence/sel196/migration_so_far.md`)

| seam | plan predicted, test-s | measured or estimated, test-s | whole-pass tests retired / kept |
|---|---:|---:|---|
| 1, SEL-184 (port) | 1,500 to 3,200 | 1,214 to 2,496 | none decided |
| 2, SEL-187 (port) | 1,700 to 1,900 | 240 to 750 | none decided |
| 3, SEL-192 (port) | at least 7 % of five files (about 82) | 44 (39 to 58) | none decided |
| 4, SEL-193 (rule) | 99 to 180 | about 25 | 1 / 3 |
| 5, SEL-195 (rule) | 150 to 220 | about 16 | 1 / 3 |
| **1 to 5** | **3,531 to 5,582** | **about 1,534 to 3,345** | **2 / 6** |
| 6, SEL-196 (rule, this task) | 150 to 200 (SEL-172's terms) | about 41 (SEL-186's terms); about 120 in SEL-172's | 2 / 2 |

- **The whole suite now: about 27.1 to 28.6 minutes, estimated.** That is 29.5 minutes, measured after seam 1 by
  SEL-186's gate, less seams 2 to 5. No whole-suite run has happened since.
- **The gate for one rule change: about 2.8 minutes at the median, against the plan's 1 to 2.**
  - It varies widely by stage. Launch planning costs about 5.0 minutes and the merge rule about 12.9.
  - The gate record cost 0.4 to 0.8 minutes before this seam, and costs 0.3 to 0.7 after it.
  - At the end, re-estimated, the median is about 1.9 minutes. The plan's 1 to 2 minutes holds only at its upper end.
- **Where the suite ends after all 20 seams, re-estimated** from SEL-188R's classification and the retirement rate
  actually seen:
  - after seams 4 and 5: **about 22 minutes (17 to 26)**, from 2 retired of 8 decided;
  - with this seam's decisions added (4 retired of 12): **about 21 minutes (17 to 25.5)**
    (`migration_estimate_after_seam6.txt`).
- **The plan's 15 to 25 minutes does not stand as written.** The low end needs about three-quarters of the 340
  two-claim tests to give up their pass, and the seams so far retired one in three. The non-scaffold tests alone
  set a floor of about 8.7 minutes.

## This seam

**Tests moved and kept:**
- **The rule claims now run in process,** in `tests/test_gate_record_rule.py`: 22 tests over the new
  `seldon/core/gate_record_rule.py`.
- **The nine load tests now load their declarations in process,** with `load_dispatch_config(config=...)` in place of
  a scaffold project. They are the eight `test_a_malformed_declaration_refuses_at_load` cases and
  `test_a_declaration_loads_and_parses_again_unchanged`.
- **Of the four whole-pass tests with a rule claim, 2 were retired and 2 kept.** Each was decided by hand-made breaks
  of its wiring:
  - `test_fixture_a_tip_without_a_record_is_refused[none-no_line]`, **retired.** No break was caught by it alone. Its
    wiring break (WB1b) is also caught by `[fail]` and by the huddle test.
  - `test_no_declaration_merges_as_today`, **retired.** WB5 and WB6 are caught by both cases of
    `test_dispatch_serial_transcript.py`.
  - `[fail-recorded_fail]`, **kept.** It is the only test that catches WB3, a failing run's line left uncommitted.
  - `test_fixture_a_gate_with_ruff_absent_is_gate_unrunnable_and_opens_a_huddle`, **kept.** It is the only test that
    catches WB4 (no huddle) and WB1 (the refusal ignored at its first site).
- The three wiring tests (`tip_with_a_record_merges`, `branch_line_discard`, the regate-lock test) stay, as AD-041-R5
  allows. They were not decided.

**Seconds before and after:** about **41 test-s saved in SEL-186's terms**, about 7 s of a six-worker gate's wall.
- The retired tests held 25.1 s and the load tests 17.2 s. The load tests now take 0.04 s, and the rule file 1.1 s,
  which is xdist setup.
- In this session's base run the same tests held 59.1 s, and the file went from 152.0 to 102.3 test-s.

**Predicted against actual** (`prediction.md`, committed `225c6864` before the first change):
- **H2 holds.** The predicted two tests were retired and the predicted two kept.
  - One reason was incomplete. WB1 is caught by the huddle test alone, not by `[fail]` and `[none]` as I predicted.
    The round checks the coverage a second time, inside the lease, and that check blocks a dropped refusal again with
    the same reason. The two-site break WB1b is what `[fail]`, `[none]` and the huddle test all catch.
- **H3 holds.** The saving is 41 s, against a predicted 42 s and a band of 17 to 66 s. The plan's 150 to 200 s
  (SEL-172's terms) is refuted: the same tests come to about 120 s in those terms, because two of the four R2
  whole-pass tests stay.
- **H4 holds.** Every rule break (RB1 to RB5) is caught on the branch by a rule test. On the base, RB3, RB4 and RB5
  were caught by no test. RB4 was masked by the lease's re-check, which I did not foresee: I had predicted `[fail]`
  and `[none]` would catch it.
- **H5 holds.** On the base, 190 of 190 tests passed; on the branch, 210 of 210. The seeds behaved as predicted, S11
  included (it reaches none of these files).
- **H6 holds.** A change to `coverage_decision` now selects 249 s and a change to the step's rules 94 s, both as
  predicted.
- **H1 holds in total and is refuted per test under load.**
  - The call times summed to 0.26 s, against a bound of 0.5 s.
  - Two calls in the loaded run took 0.11 s and 0.08 s, against a bound of 0.05 s. Each was the first test on its
    xdist worker.
  - Run alone and quietly, every call takes under 0.005 s.

**Date:** 2026-12-08. **Task:**
`cc_tasks/2026-12-08_SEL-196_seam_6_the_gate_record_is_extracted_as_a_rule_and_tested_in_process.md` (no addenda;
globbed). **Governing:** AD-041-R1, R2, R5, R7, R8; plan item 6; SEL-188R `plan_extension.md` R7.
**Evidence:** `docs/evidence/sel196/`:
- `prediction.md` and `migration_so_far.md`, both committed before the first change (`225c6864`);
- `migration_estimate.txt` and `migration_estimate_after_seam6.txt`;
- `before_after.md` and `hand_made_breaks.txt`;
- `data/`: the JUnit of every run (failure text trimmed), `timing.txt`, `gate_junit_seconds.txt`,
  `selection_share.txt`, `retired.txt`, `moved.txt`, `rule_file_quiet.txt`;
- `tools/`.

Recall used: seldon:2026-12-08_SEL-195_seam_5_the_merge_decision_is_extracted_as_a_rule_and_tested_in_process_RESULT, seldon:2026-12-08_SEL-193_seam_4_launch_plannings_rule_claims_move_to_in_process_tests_RESULT, seldon:2026-12-08_SEL-188R_every_scaffold_test_is_classed_as_rule_or_wiring_and_the_whole_migration_is_sized_writing_only_its_own_evidence_RESULT, seldon:2026-12-07_SEL-187_seam_2_a_whole_pass_tests_scaffold_project_is_copied_from_a_template_built_once_and_not_built_per_test_RESULT, seldon:2026-12-08_SEL-192_seam_3_the_tree_is_read_once_per_pass_state_measured_first_RESULT

- **SEL-195:** I reused its harness: breaks over `git archive` copies, `BRANCH_BREAKS`, and reading the saving from
  the retired tests' own seconds. I took two of its findings as working assumptions:
  - SEL-188R's one-claim "moves" whole-pass tests can be sole carriers, so all four tests were decided as two-claim
    (one of the two "moves" tests stayed, again);
  - the H1 bound should be on call time, not on JUnit seconds.
- **SEL-193:** the method of deciding each test by a wiring break over the reach-table files.
- **SEL-188R:** the classification, `size.py`'s model (re-based in `tools/migration_estimate.py`) and the R7 seed
  list.
- **SEL-187 and SEL-192:** their measured savings replaced SEL-188R's assumed seam-2 figure in the end-state
  re-estimate. SEL-187's lesson that a parametrized `dispatch_extra` builds its own template is why the load tests
  were each still about 1.9 s after seam 2.

## What was done

1. **Part A** (`225c6864`, the branch's first commit):
   - counted the gate record's tests in two gate JUnits;
   - wrote `prediction.md` (H1 to H6, each with its refutation);
   - wrote `migration_so_far.md` for the operator. `seldon dispatch part-complete --part A` was recorded.
2. **The rule** (`03ce223b`): `seldon/core/gate_record_rule.py`, which imports only the standard library
   (AD-041-R1). It holds:
   - `coverage_decision`, the newest-line-decides loop that was inline in `GR.coverage`. `GR.coverage` now reads the
     ledger and passes git's answers in.
   - `must_run`, `without_running` and `after_running`, the decisions `_ensure_record` took inline. `_ensure_record`
     now reads each fact only where the rule needs it, as before, and returns the rule's decision.
   - `refusal`, which replaces `dispatch_worktree._refusal` (removed).
   - The refusal names: `GR.PASS_UNRECORDED` and `GR.GATE_UNRUNNABLE` now alias the rule's.
3. **One departure from AD-041-R1's "rules take records":** `coverage_decision` takes its two readers,
   `difference(commit)` and `housekeeping(paths)`, as arguments and asks them lazily, newest line first.
   - Reading every line's tree difference first would add two git calls per ledger line to every merge round, and a
     squiddy ledger holds hundreds.
   - The rule tests pass dictionaries.
   - The module docstring records the departure.
4. **Tests:**
   - `tests/test_gate_record_rule.py`, 22 tests.
   - The nine load tests rewritten in process.
   - The two retirements, each with a comment where it stood. The comment names the rule test that took its rule
     claim and the tests that carry its wiring.
   - The kept tests' docstrings each name their wiring claim, the break only they catch, and their rule test
     (AD-041-R5).
5. **Breaks and seeds:**
   - WB1 to WB8 and RB1 to RB5 on the base. WB7 was not repeated on the branch, where its carriers are unchanged.
   - WB1 to WB6, WB8 and RB1 to RB5 on the branch.
   - Seeds S04, S06, S11, S13, S14, S15, S17 and S21, each alone, on the branch.
   - The results are in `before_after.md` and `hand_made_breaks.txt`.
6. `seldon dispatch part-complete --part B` was recorded. This RESULT is the last commit.

**No event, refusal, exit code or merge outcome changed (AD-041-R8).** The kept whole-pass tests and both
serial-transcript cases pass unedited on the branch, apart from docstrings, and the transcript was not re-recorded.

## What was not done, and why

- **`docs/architecture/dispatcher_architecture.md` is not updated.** Its gate-record rows still describe the decisions
  as inline in `_ensure_record` and `GR.coverage`. The file is outside this task's `Touches`. The next filing that
  touches `docs/architecture/` should point those rows at `core/gate_record_rule.py`. SEL-195 left its merge-rule rows
  for the same filing.
- **The rest of SEL-188R's R7 stage was not migrated:**
  - `test_sel076_part_a`'s 83 tests and the gate plan (`test_sel041_*`);
  - the scheduled gate and the computed limit;
  - 32 two-claim tests outside `test_sel024_gate_record.py`.

  This task did plan item 6 as written, as SEL-193 and SEL-195 did items 4 and 5. The gate plan is the stage's other
  half, and the rule module's docstring says so.
- **The whole suite was not run,** as the task says. The suite's "now" figure in Part A is an estimate for that
  reason.
- **The reach table was not re-recorded.** That needs a whole-suite run.

## For the coordinator

- **A coverage gap: WB8 is caught by no test, on the base or the branch.** WB8 removes the block at `_merge`'s second
  coverage check, the one inside the lease after main moved. Every test that reaches that check either had its first
  check refuse or merged a covered tip. A round whose record covered the tip before the lease, and then failed to
  cover it after main moved inside the lease, relies on the second check alone, and nothing tests that.
  - This is the same shape as SEL-195's WB3 for the union check.
  - It is not a behaviour fault, so no Issue was filed (R8 asks for one only for a behaviour believed wrong).
  - A wiring test would need main to move inside the lease by a commit that changes the recorded tree outside
    `tree_paths`.
- **Three rule claims had no test before this seam:**
  - RB3: an unrunnable last run is named `gate_unrunnable` under the filing lock;
  - RB4: the coverage is checked after a run (it was masked by the lease's re-check);
  - RB5: the `filing_lock` deferral is named.

  This is the third seam where the rule tests are stronger than the scaffold tests (AD-041 section 8, lesson 5).
- **SEL-188R's classification needs one correction.** It classed the huddle test as one-claim "moves". It is a
  two-claim test and the only carrier of WB1 and WB4. The no-declaration test, also classed "moves", was retired.
  Across seams 5 and 6, two of the four "moves" whole-pass tests turned out to be sole carriers.

## Spend

`seldon dispatch part-complete` recorded:
- **Part A:** 195,412 tokens so far, 669 s of wall time;
- **Part B:** 284,591 tokens so far, 3,319 s of wall time.

That is about 0.28M tokens against the 0.8M estimate. `part-complete` does not write spend into the RESULT.
