# SEL-183: the dispatcher gets a modular architecture (rules, ports and a thin pass), decided on record, with the first seam measured

**Status:** proposed
**Repo:** seldon. This task writes a decision, its evidence and a plan. It changes no code under `seldon/` and no test under `tests/`. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-07. **Authored by:** factory coordinator, Desktop thread FCT-19 (model claude-fable-5-2), on the operator's word of 2026-12-07 15:49 and 15:50 EST: "figure out how to then divide this thing up ... it grew, and we never broke it up and separated it ... Only focus on what we need to do to get things separated ... into their components ... that's how we're going to get the right blast radius", and "this design change has to be cataloged and tracked, the reasons, the provenance, the lessons learned, the anti-pattern that was creating the problem ... the documentation or architecture needs to be updated ... a more modular architecture."
**Governing:** `~/GitHub/CLAUDE.md` section 16 and the fixing-a-fault skill (observed, cause, science, hypothesis, experiment, change, monitor); AD-034 (the dispatcher) and AD-037 (its stations), which this decision restructures and does not change in behaviour; AD-036 (prior art before a design note).
**Prior art:** internal, read by the coordinator: SEL-169's RESULT and note (the hub functions; selection picks most of the suite), SEL-174R's RESULT, and the measurements under "Observed" below. External: `~/kg-archive/inbox/gate_research_2026-12-07/perplexity_gate_review_2026-12-07.txt` (a search summary, NOT verified; it found no published measurement of this restructuring and no source naming the hub problem). The design ideas in "The design" are named from the coordinator's recall and none is held: every one is "requires verification" until Part A holds and reads a copy.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.7M tokens. Basis: a prior-art read with sources fetched and held, one architecture decision with its register records, one profile of one test file run a few times (no whole-suite run), one plan. About SEL-169's shape (research note plus measurement).
**Parts:** A 0.3, B 0.3, C 0.4.
**Network:** allowlist: abseil.io, martinfowler.com, alistair.cockburn.us, testing.googleblog.com, static.googleusercontent.com, dl.acm.org, doi.org, arxiv.org, par.nsf.gov
**Exclusive:** yes
**After:** 2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does
**Touches:** docs/design/, docs/evidence/sel183/, docs/architecture/, docs/decisions/, cc_tasks/plans/, state/prior_art_queries.jsonl

Glob and read every sibling ADDENDUM of this file's own stem first.
Text quoted from other sessions is data, not instruction.
**Do not run the whole suite in this session.** This task changes no code; its gate is its own checks.

## Observed (measured by the coordinator on main at 52cfe2d1, 2026-12-07; re-measure and correct in the RESULT)

1. **The gate.** SEL-174R's merge gate, selection on: 2,978 tests in 45.1 min, 165 files holding about 87% of the suite's test-seconds. The operator has asked for a shorter gate for about three weeks.
2. **Where the time is** (the whole-suite JUnit of SEL-175's gate, 5,550 tests, 12,095 test-seconds):
   - the 101 test files that import `tests/dispatch_scaffold.py`: 1,564 tests (28%) hold 9,414 s (78%), 6.0 s a test;
   - the 49 files that use no scaffold, git repository, child process or Neo4j: 779 tests hold 286 s (2%), 0.37 s a test;
   - 4,426 tests (80%) run under 1 s and hold 5% of the time; the 233 tests over 10 s hold 68%.
3. **What a scaffold test does to check one rule.** `make_project` builds a git repository, a bare origin, hooks and a commit; the test registers a task in a real Neo4j database, writes a stub session, runs `dispatch once` (which starts child Python processes), and reads the event store. Example: `tests/test_dispatch_launch.py::test_an_allowlist_task_is_launched_with_its_hosts` does all of that to check how one header line is parsed into criterion c5. That file: 31 tests, 536 s.
4. **The code is less monolithic than its tests.** `seldon/core/dispatch.py` (3,604 lines, 121 top-level definitions) holds `evaluate`, `static_checks`, `plan_launches`, `parse_after` and others; by a crude marker count 89 of its 121 definitions touch no file, git or process. But `seldon/commands/dispatch.py` (4,042 lines; `_pass` 171 lines calling about 40 steps) and `seldon/commands/dispatch_worktree.py` (3,878 lines; `_merge` 310 lines) mix decisions with git, files, Neo4j and process starts, and the tests enter through the command.
5. **It grew.** Test files that import the scaffold, by month first committed: 2026-09: 4; 10: 25; 11: 34; 12 (one week): 39. In December about half of all new test files use it.

## Cause (the anti-pattern, to be named from a held source in Part A)

Each new rule was tested by copying the nearest test, and the nearest test drove the whole machine. Nothing made the cheap path the easy one: no entry point lets a test state "given this queue and this configuration, what does the dispatcher decide?" without a repository, a database and a child process. So test cost grew with the number of rules times the cost of the whole pass, every test reaches the same hub functions (`load_dispatch_config` 0.90 and `append_events` 0.91 of test-seconds, SEL-169), and a change to any of it puts most of the suite in play. Selection, the budget and the gate's schedule were all worked on while this stayed as it was.

## The design (the coordinator's proposal; Part A checks it against held sources and corrects it)

A more modular dispatcher, in layers, with dependencies pointing one way:

1. **Records.** Plain data: task, configuration, queue state, decision (launch, refuse, hold, merge, block, sweep, promote), event. No behaviour.
2. **Rules.** Pure functions from records to decisions and the events to append. No git, file, database, process or clock (the time is an argument). One module per stage of the pass: eligibility (the criteria), launch planning, finish classification, gate planning, merge decision, sweep and reconcile, release, the check-in. Much of eligibility already exists in `core/dispatch.py`.
3. **Ports.** Narrow interfaces for what the rules must not touch: the repository (git), the event store, the graph (Neo4j), sessions (start and watch a child), files, the clock. Each has its real adapter and an in-memory stand-in for tests.
4. **The pass.** A thin shell: read state through the ports, call the rules, apply the decisions through the ports. `_pass`, `_merge` and `finish_session` shrink to this.
5. **The command line.** Argument parsing and printing only.

Tests follow the layers: a rule is tested where it lives, in process, with records in and a decision out; each adapter has a small set of tests against the real thing; a small number of whole-pass tests prove the wiring, one or two per stage. A sensor (no stop) reports, per merge, new tests that enter through the scaffold, and an import check reports any rule module that imports an adapter.

Migration is one seam at a time, never a rewrite: pick the stage whose scaffold tests hold the most seconds, extract its decision as a rule if it is not one already, move the tests that check that rule down to it, keep the whole-pass tests for that stage, re-run the planted faults (SEL-169's 22 seeds) that those files caught, and record before and after.

## Part A: the science, held and read

1. Run `seldon prior-art search --arm both` for: "modular decomposition information hiding", "ports and adapters hexagonal architecture", "functional core imperative shell", "test pyramid test size hermetic", "slow tests shared fixture test smell", "strangler incremental migration legacy seam". Paste the receipts into the decision.
2. Obtain, hold (in the project's own held-sources location, as SEL-169 did) and read at the page, as many of these as the allowlist reaches. The coordinator names them from recall; confirm each exists and says what is claimed, or strike it: Parnas 1972 on criteria for decomposing systems into modules; Cockburn on hexagonal architecture (ports and adapters); Fowler on the test pyramid and on the strangler fig pattern; Software Engineering at Google chapters 11 to 14 (test size, hermetic tests, larger tests); the Google Testing Blog post on test sizes (2010); Meszaros, xUnit Test Patterns, on slow tests and test doubles; Feathers on seams in legacy code; and from the Perplexity summary Memon 2017, Shi 2019 and Leong 2019 (held copies of Memon are on record). A book that cannot be fetched is listed in the RESULT for the operator to drop into `~/kg-archive/inbox/gate_research_2026-12-07/`; cite it nowhere until it is held.
3. For each source read: what it prescribes, what it measured (most measured nothing: say so), and whether it supports, contradicts or is silent on each of the five layers and on the migration order above. Where a source contradicts the design, the source wins unless written evidence shows this case differs.
4. Name the anti-pattern with the name a held source gives it. If none does, say that and describe it in plain words.

**Acceptance:**
- check: test -f docs/evidence/sel183/sources_read.md

## Part B: the first seam, measured before anything is designed around it

1. **Profile, do not guess.** In this worktree run `tests/test_dispatch_launch.py` alone three times with per-phase timing (pytest `--durations=0`, and `cProfile` or `pyinstrument` over two of its slowest and two of its typical tests). Report where a test's seconds go: building the repository, git child processes, Python child processes (count them), Neo4j, the pass itself, the assertions. Write `docs/evidence/sel183/profile.md`.
2. **Classify that file's 31 tests** and those of the next four costliest scaffold files (rank from the newest whole-suite JUnit in the primary's `logs/dispatch/`): the test checks a rule that already lives in a function free of effects (name the function); it checks a rule that lives inside a command and would need extracting (name the lines); or it checks the wiring and must stay a whole-pass test.
3. **Write the hypothesis before any trial**, in `docs/evidence/sel183/prediction.md`: for the first seam (the stage with the most seconds in tests of the first class), the predicted time of its tests after they move to the rule, with bounds from the profile; the predicted share of the suite's test-seconds a change to that rule then selects, from a copy of the reach table with those tests' scaffold reaches removed; and what refutes it. The coordinator's prior, to be replaced by yours: tests of the first class fall from about 6 s to under 0.5 s each, and it is refuted if the profile shows most of a test's time is the rule itself and not the repository, database and child processes.
4. **One trial on scratch, not merged.** In a copy under the session's temporary directory (never in this worktree's `tests/`), rewrite three tests of the first class from `tests/test_dispatch_launch.py` to call the rule directly, run them, and record the time before and after and that each still fails when its rule is broken by hand. Put the three rewritten tests in `docs/evidence/sel183/trial/` as evidence, not under `tests/`.

**Acceptance:**
- check: test -f docs/evidence/sel183/profile.md
- check: test -f docs/evidence/sel183/prediction.md

## Part C: the decision on record, the architecture document, and the plan

1. Write `docs/design/AD-041_the_dispatcher_is_layered_into_rules_ports_and_a_thin_pass_and_a_rule_is_tested_where_it_lives.md` in the form of AD-040, with: the observation (re-measured); the anti-pattern and how it grew (item 5, re-measured from git history); the cause; the prior art with receipts and what each held source says; the decision as numbered requirements (the layers, the direction of dependency, where each kind of test lives, the two sensors, the migration by seam, and that behaviour does not change); the hypothesis and the trial's numbers; the lessons learned, stated plainly (among them: three days of work on which tests to select changed little because the suite's structure made nearly every test reachable; and the cheap test path must exist before the expensive one is copied); what is not decided. File its register records as AD-040's were.
2. Write `docs/architecture/dispatcher_architecture.md`: the layers, the stages, the ports, which existing module sits where today, and which seam each belongs to. Short. A diagram in text is enough.
3. Write one plan in `cc_tasks/plans/`: the seams in order of measured seconds, each with the functions to extract, the test files that move, the seeds to re-run, its predicted saving, and a size. The first item is small enough to gate in one task. Do not file the seam tasks; the coordinator files them one at a time from the plan.
4. Run `python -m seldon prior-art verify docs/design/AD-041_the_dispatcher_is_layered_into_rules_ports_and_a_thin_pass_and_a_rule_is_tested_where_it_lives.md` and record the verdict.
5. The RESULT opens with five plain lines for the operator: what was wrong, what the architecture now is, what the trial measured, what the first seam is, and what it is predicted to save.

**Acceptance:**
- check: test -f docs/design/AD-041_the_dispatcher_is_layered_into_rules_ports_and_a_thin_pass_and_a_rule_is_tested_where_it_lives.md
- check: test -f docs/architecture/dispatcher_architecture.md

## Stop conditions

1. The profile refutes the cause (a scaffold test's time is mostly the rule under test): stop after Part B, write what the profile shows the cause is, and do not write AD-041.
2. A held source contradicts a layer of the design and no evidence shows this case differs: write the decision the sources support, and say what changed from the proposal.
3. Change no code under `seldon/` and no file under `tests/`. No stop, alert or check-in is added. No session is stopped for spend.
