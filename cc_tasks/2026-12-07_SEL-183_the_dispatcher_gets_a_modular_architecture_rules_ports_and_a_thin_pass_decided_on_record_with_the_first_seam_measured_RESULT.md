# RESULT: SEL-183, the dispatcher gets a modular architecture (rules, ports and a thin pass), decided on record, with the first seam measured

**What was wrong:** 78 % of the suite's test-seconds are tests that drive a whole dispatcher pass to check one rule, and the rule takes under 1 % of such a test; the rest is the controls' probe, git, a fixture and a register read.
**What the architecture now is:** AD-041: records, pure rules (time passed in), four purpose-named ports (queue, record, workspace, sessions) each with a real adapter and an in-memory stand-in, a thin pass, and a command line that only parses and prints; a test lives at the layer of its claim.
**What the trial measured:** three scaffold tests rewritten to call their rules ran in 0.11 s together against 46 to 48 s, and caught 3 of 3 hand-made breaks where the scaffold tests caught 2.
**What the first seam is:** the controls' planted probe answered by a stand-in through the sessions port in whole-pass tests (plan item 1; it is 40 % of the five costliest scaffold files' time); the first rule seam is launch planning (item 4).
**What it is predicted to save:** 1,500 to 3,200 test-seconds (12 % to 26 % of the suite), refuted under 1,000; launch planning 99 to 180.

**Date:** 2026-12-07. **Task:** `cc_tasks/2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured.md`
(`b9de5e0e`); no addenda. **Decision:** `docs/design/AD-041_the_dispatcher_is_layered_into_rules_ports_and_a_thin_pass_and_a_rule_is_tested_where_it_lives.md`
(AD-041-R1 to R8; register records pending in `docs/decisions/register/pending/`). **Architecture:**
`docs/architecture/dispatcher_architecture.md`. **Plan:** `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`.
**Evidence:** `docs/evidence/sel183/README.md` indexes it.

Recall used: seldon:2026-12-06_SEL-169_a_code_change_runs_the_tests_that_reach_the_code_it_changed_and_not_the_whole_suite_RESULT, seldon:2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current_RESULT, seldon:2026-12-01_SEL-092_where_the_event_store_lives_is_decided_from_sel079s_table_the_record_of_fourteen_fixes_and_held_prior_art_and_the_change_is_planned_RESULT

- SEL-169's RESULT: the seeds and the hub-function finding this task answers with structure.
- SEL-175's RESULT: the whole-suite JUnit (12,095 test-seconds) and the current reach table every share here is read from.
- SEL-092's RESULT: AD-040's form and how its register records were filed, which AD-041 copies.

## Part A: the science, held and read (committed `dde8ee10`)

- Six `seldon prior-art search --arm both` queries: the internal arm found nothing in any of the eleven repositories;
  the library arm returned rows unrelated to the queries. Receipts are pasted into AD-041 section 11 and
  `docs/evidence/sel183/prior_art_searches.txt`.
- 20 files held at `~/kg-archive/inbox/dispatcher_architecture_2026-12-07/` (`MANIFEST.tsv` with sha256), all from the
  allowlisted hosts, read in full: Cockburn's hexagonal architecture; Fowler's Humble Object, Test Pyramid, Strangler
  Fig, Legacy Seam and Test Double; Vocke's practical test pyramid; *Software Engineering at Google* chapters 11 to 14;
  the Google Testing Blog on test sizes (2010); Memon 2017; Shi 2019; PyNose. `docs/evidence/sel183/sources_read.md`
  gives, per source, what it prescribes, what it measured (none measured suite time before and after such a
  restructuring) and its stand on each layer.
- **The anti-pattern, named by held sources:** a narrow-scoped test of medium size, the *hourglass* caused by tight
  coupling (SWE ch. 11), with a *General Fixture* (PyNose); by test-seconds the suite is the *ice-cream cone*. The
  mechanism, copying the nearest test, has no name in a held source.
- **Stop condition 2 applied; the sources changed the proposal:** six technology-named ports became four purpose-named
  ones with the clock an argument (Cockburn); a rule module is its stage's public API, tested on returned decisions
  (SWE ch. 12); each stand-in runs its real adapter's contract tests (SWE ch. 13). No held source contradicts a layer.

### For the operator: books and papers not held

The allowlist did not reach these, so they are cited nowhere. To hold them, drop a copy into
`~/kg-archive/inbox/gate_research_2026-12-07/`:
1. D. L. Parnas, "On the criteria to be used in decomposing systems into modules", CACM 15(12), 1972 (dl.acm.org
   answered 403).
2. G. Meszaros, *xUnit Test Patterns* (2007): Slow Tests, General Fixture, Humble Object, Test Double.
3. M. Feathers, *Working Effectively with Legacy Code* (2004): seams.
4. C. Leong et al., "Assessing transition-based test selection algorithms at Google", ICSE-SEIP 2019.
5. G. Bernhardt, "Boundaries" (2012 talk; functional core, imperative shell); no allowlisted host serves it.

## Part B: the first seam, measured (committed `febe8f8f`, extended in this part's commit)

- **The file has 35 tests, not 31** (the task's Observed item 3). Alone, three runs: 362.1, 417.0, 378.6 s.
- **Where the seconds go** (`profile.md`, instrumented run 377.3 s): the controls' planted probe 131 s (35 %; 49 % of
  each launching test, 13 `dispatch tool-gate` children per new fingerprint), the test process 120 s (32 %, of which
  Neo4j 8.6 s, 2.3 %), git 103 s (27 %, 4,059 processes), the hooks 20 s (5 %). Under cProfile the rules
  (`parse_network`, `static_checks`, `evaluate`) are below 1 % of a test. **Stop condition 1 is not met: the profile
  confirms the cause.** The status test spends 4.2 s of 6.9 s reading seldon's own register (2.1 s a read, from the
  source checkout).
- **The next four files** (`data/instrumented_next4.md`): across the five, 108 tests and 1,556 s, the probe is 617 s
  (40 %), git 365 s (23 %, 12,965 processes), the test process 363 s (23 %, Neo4j 37.8 s), the hooks 106 s (7 %).
  `make_project` alone takes 1.64 s (`data/make_project_seconds.txt`).
- **Classification** (`classification_launch.md`, `classification_next4.md`): each test as R1 (rule already pure,
  function named), R2 (rule inside a command, lines named) or W (wiring). The stage with the most seconds in R1 tests
  is launch planning: four tests, 228 s in SEL-175's gate and 340 s in SEL-172's, while
  `tests/test_dispatch_concurrency.py` already holds 50 in-process tests of the same rule at 0.0 s.
- **Correction to Observed item 4:** by a stricter marker set, 68 of `core/dispatch.py`'s 121 definitions touch no file,
  git, process, database or clock (the coordinator's crude count gave 89).
- **Prediction** (`prediction.md`): H1 a saving of 99 to 180 test-seconds (SEL-175 terms), H2 the selection share of
  `plan_launches` from 22.5 % to about 21.0 % (refuted below 17 % or above 23 %), H3 every break and seed still caught.
- **Protocol departure:** the trial ran before `prediction.md` was written, against the task's step 3. H1's per-test
  bound is informed by the trial; H1's saving, H2 and H3 predict the seam's own build and remain untested. AD-041
  section 8 lesson 6 records it.
- **The trial** (`trial/test_sel183_trial.py`, `trial/runs.txt`; run on a `/tmp` copy, nothing under `tests/`):
  three rule tests 0.11 s together against 46.0 to 48.2 s for the three scaffold tests, three runs each. Hand-made
  breaks: the rule tests caught 3 of 3; the scaffold tests 2 of 3 (the `status` test passed with `evaluate` giving a
  non-candidate a criteria vector).

## Part C: the decision, the architecture and the plan

- **AD-041**, in AD-040's form: observation, anti-pattern and growth (new scaffold-importing test files by month:
  4 of 45, 25 of 81, 34 of 76, 39 of 80), cause, held sources, R1 to R8, hypothesis and trial, lessons, what is not
  decided, refutation and reversal, and the prior-art receipts. Its eight register records are filed as AD-040's were
  (`seldon decision accept --decided-by cc:b9de5e0e`), pending, committed with the note.
- **`docs/architecture/dispatcher_architecture.md`**: the layers in a text diagram, the stages and their rule today,
  where each kind of test lives, each module today and its seam, and the two sensors.
- **The plan** orders twelve seams by predicted saving from SEL-183's measurements, each with its functions, the test
  files that move, the seeds to re-run, the predicted saving with a refutation, and a size. Item 1 (the probe's
  stand-in, size S: one port function, a scaffold option, one contract test) is small enough to gate in one task.
  Items 1, 2, 4 to 7 are predicted to save 3,700 to 5,900 test-seconds together, a sum of untested hypotheses.
  **Why item 1 is not launch planning:** Part B defined the first seam as the costliest *rule* seam; the profile found
  the port seams an order of magnitude larger, so the plan orders by measured seconds as Part C asks and launch planning
  is item 4, with `prediction.md` as its hypothesis. No seam task is filed.
- **Prior-art verify of AD-041: PASS** (sha256 `8c4c8802dcb1`, 97 receipts passed; ledger event
  `71dee78dd0b746fdb7aa405e84ecdb08`, recorded by commit `1f744dcd`). The first run failed (`ad96a4bd`, event
  `22708373…`): the internal receipts sat under `### External`, leaving `### Internal` with none (AD-036-R1). They were
  moved under `### Internal`, as in AD-040, and nothing else in the note changed.
- **The commit gate's two refusals on the first commit attempt**, fixed in the note: two cited rulings (AD-038-R45,
  AD-037-R28) were in bold list position and read as declarations; they are now cited in plain text.

## Checks

- `test -f` on each acceptance path of Parts A, B and C: all present.
- No file under `seldon/` or `tests/` changed (`git diff --stat main...HEAD -- seldon tests` is empty). No stop, alert
  or check-in added. The whole suite was not run.

- The stop gate's scoped gate (round 1) failed with 4 collection errors. The cause was
  `docs/evidence/sel183/tools/per_test.py`: its name matches pytest's `*_test.py` pattern, so the gate imported it as a
  test, and its module-level `sys.argv[1]` raised IndexError. It was renamed `per_test_seconds.py`. After the rename,
  `pytest docs/evidence/sel183` collects only the trial's three rule tests, and all three pass in 0.10 s.

## Spend

The tools made no model calls (tokens 0). The session's own tokens are as the dispatcher records them; at Part B's
part-complete the session had used about 0.64M, and at Part C's 818,081 tokens (wall 4,416 s), 17 % over the 0.7M
estimate, chiefly
on instrumenting four more files than the task asked for and on the source reading.
