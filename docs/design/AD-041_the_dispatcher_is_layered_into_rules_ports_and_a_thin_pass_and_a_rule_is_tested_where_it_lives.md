# AD-041: the dispatcher is layered into rules, ports and a thin pass, and a rule is tested where it lives

**Date:** 2026-12-07. **Status:** Accepted; not built. Decided by SEL-183
(`cc_tasks/2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured.md`,
task `b9de5e0e`), on the operator's word of 2026-12-07 ("divide this thing up ... into their components ... that's how
we're going to get the right blast radius"; "this design change has to be cataloged and tracked"). The operator
overrides it if he disagrees; nothing in it needed anything only he holds.
**Evidence:** `docs/evidence/sel183/` (`README.md` indexes it): `profile.md`, `classification_launch.md`,
`classification_next4.md`, `prediction.md`, `trial/`, `sources_read.md`, `data/`.
**Restructures, without changing behaviour:** the code of AD-034 (the dispatcher) and AD-037 (its stations). No
criterion, event, refusal, exit code or merge rule of either changes (R8).
**Architecture document:** `docs/architecture/dispatcher_architecture.md`.
**Plan:** `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`. Each seam is its own
task, filed one at a time by the coordinator.

## 1. The question

The merge gate takes about 45 minutes, and the operator has asked for a shorter one for about three weeks. Three
tasks worked on which tests a change selects (SEL-169, SEL-171, SEL-174R; SEL-175 keeps the table current). The median
code change still selects 78 % of the suite's test-seconds (SEL-169's note, section 6), because most dispatcher tests
drive a whole pass. This note asks how the dispatcher and its tests should be divided so that a rule's change reaches
the tests of that rule, and a test of a rule costs what the rule costs.

## 2. What was observed (re-measured by SEL-183)

1. **Where the time is** (SEL-175's whole-suite JUnit, 5,550 tests, 12,095 test-seconds; reproduced exactly by
   `tools/junit_rank.py`, `data/junit_rankings.txt`). The 101 test files that import `tests/dispatch_scaffold.py`
   hold 1,564 tests (28 %) and 9,414 s (78 %), 6.0 s a test. 4,426 tests (80 %) run under 1 s and hold 5 % of the
   time. SEL-172's later whole-suite gate, under more load: 102 files, 1,573 tests, 14,119 s (75 %), 9.0 s a test.
2. **Where a scaffold test's seconds go** (`profile.md`; `tests/test_dispatch_launch.py` alone, 35 tests, 377 s,
   instrumented). The controls' planted probe (AD-038-R45: 13 `seldon dispatch tool-gate` child processes on every
   new fingerprint, and every test makes a new project) is 35 % of the file and 49 % of each launching test. The test
   process itself is 32 %, of which Neo4j calls are 2.3 %. git is 27 %: 4,059 processes, a median of 106 a test. The
   commit hooks are 5 %. A `status` or parallel check reads seldon's own decision register twice, 2.1 s a read, from
   the source checkout, not from the test's project. **The rule a test is named for takes milliseconds**: under
   cProfile `parse_network`, `static_checks` and `evaluate` together are below 1 % of each profiled test.
   Across the five costliest scaffold files (108 tests, 1,556 s, `data/instrumented_next4.md`) the probe is 617 s
   (40 %; 32 % leaving out the controls' own file), git 365 s (23 %, 12,965 processes), the test process 363 s (23 %,
   of which Neo4j 37.8 s), the hooks 106 s (7 %). Building one scaffold project (`make_project`) takes 1.64 s alone
   (`data/make_project_seconds.txt`).
3. **The three trial tests** (`trial/`): rewritten to call `static_checks`, `advance_stuck` and `evaluate` with records
   in and decisions out, they ran in **0.11 s together** against **46 to 48 s** for the three scaffold tests they stand
   for. Each failed when its rule was broken by hand; the scaffold tests caught two of the three breaks (the `status`
   test passed with `evaluate` giving a non-candidate a criteria vector).
4. **The code is less monolithic than its tests** (`data/growth_and_modules.txt`). `core/dispatch.py` (3,604 lines, 121
   top-level definitions) holds the eligibility and planning rules; 68 of its definitions name no file, git, process,
   database or clock call (a stricter marker set than the coordinator's 89; crude either way). `commands/dispatch.py`
   (4,042 lines; `_pass` 171 lines, `dispatch_once` 158) and `commands/dispatch_worktree.py` (3,878 lines; `_merge`
   310, `finish_session` 161) mix decisions with git, files, Neo4j and child processes, and the tests enter there.
5. **One stage already has its rule layer and it was not used.** `plan_launches` (SEL-004) has 50 in-process tests in
   `tests/test_dispatch_concurrency.py` that take 0.0 s in the gate. Four later scaffold tests check the same rule
   through whole passes for 228 to 340 s, three of them under the same names.

## 3. The anti-pattern, and how it grew

**Named by a held source:** *Software Engineering at Google*, chapter 11, separates a test's **scope** (the code it
verifies) from its **size** (the resources it uses) and says "it's possible to write a narrow-scoped test of a single
method that must be medium sized". That is the scaffold test exactly: a one-rule scope at a size of a git repository,
a database and child processes. The same chapter names the cause: "The hourglass pattern occurs when tight coupling
makes it difficult to instantiate individual dependencies in isolation." The fixture's half has a name too, **General
Fixture**: "a test suite fixture is too general and some test cases only access a part of it" (PyNose, after van
Deursen and Meszaros). By test-seconds the suite is the **ice-cream cone** (ch. 11, Fowler, Vocke): 78 % of the time in
tests that drive the whole system, though only 28 % of the tests by count.

**Not named by any held source:** the mechanism by which it grew, each new rule tested by copying the nearest test.
Meszaros's *Slow Tests* is the canonical name for the symptom; the book is not held, so it is not relied on.

**How it grew** (re-measured from git history, `data/growth_and_modules.txt`): new test files importing the scaffold,
by the month each was first committed: 2026-09: 4 of 45 (9 %); 10: 25 of 81 (31 %); 11: 34 of 76 (45 %); 12 (one
week): 39 of 80 (49 %). Half of all new test files now drive a whole pass.

## 4. The cause

Each new rule was tested by copying the nearest test, and the nearest test drove the whole machine. Nothing made the
cheap path the easy one. For most stages no entry point lets a test state "given this queue and this configuration,
what does the dispatcher decide?" without a repository, a database and a child process, because the decision is made
inline in `_pass`, `_merge` or `finish_session`. Where the entry point did exist (`plan_launches`), the scaffold copies
were written anyway, so an entry point alone is not enough: the convention and a sensor must make it the default.

So test cost grew as the number of rules times the cost of a pass. Every whole-pass test reaches the hub functions,
so a change to any of them selects most of the suite: moving `plan_launches`' four scaffold tests down changes the
share a change to it selects only from 22.5 % to 21.0 % (`data/reach_shares.txt`), because each of the 21 files that
reach it keeps a whole-pass test. **The gate gets shorter by making the tests that stay cheap, and by having fewer of
them, not by selecting harder.** Selection, the budget and the gate's schedule were worked on while this stayed.

## 5. What the held sources say (`docs/evidence/sel183/sources_read.md`)

Held at `~/kg-archive/inbox/dispatcher_architecture_2026-12-07/` (`MANIFEST.tsv` with sha256), fetched only from the
task's allowlisted hosts, read in full.

- **Ports and adapters** (Cockburn 2005): reach every outside thing through a port, with adapters including "an
  adapter to a "mock" database, one that sits in memory and doesn't depend on the presence of the real database at
  all". His test is the whole application driven through its port on in-memory adapters. **He names ports "by purpose
  rather than by technology" and favours "a small number, two, three or four ports".**
- **Humble Object** (Fowler 2020, pointing to Meszaros): "move as much as logic as possible out of the hard-to-test
  element". The pass and the command line are the humble parts.
- **Test sizes** (SWE at Google ch. 11; Google Testing Blog 2010): a small test runs in one process with no I/O, no
  sleep and no network. A rule test is small; a scaffold test is medium. "Set appropriate performance goals and
  refactor slow or marginal tests."
- **Unit tests through public APIs** (SWE ch. 12): a helper that "exists only to support one or two other classes"
  is tested through them. **So a rule module must be its stage's public API, tested by the decisions it returns.**
  Also: tests that change in a refactoring "were not written at an appropriate level of abstraction".
- **Test doubles** (SWE ch. 13; Fowler, Test Double): real implementations first; a fake when the real one is too
  slow ("one second extra per test case may be reasonable if there are five test cases, but not if there are 500");
  a fake at the root of the dependency, owned with it; and **"A fake must have its own tests", contract tests run
  "against both the real implementation and the fake"**.
- **Larger tests** (SWE ch. 14): keep some, because doubles can disagree with the real thing and configuration is
  "the number one reason for our major outages" at Google; "a handful of large tests is preferable to an enormous one".
- **The pyramid** (Fowler 2012; Vocke 2018): many low-level tests, few broad ones; "Push your tests as far down the
  test pyramid as you can"; a narrow integration test at each boundary against the real thing; contract tests on both.
- **Migration** (Fowler, Strangler Fig 2024; Legacy Seam 2024 quoting Feathers): a rewrite goes "down in flames most of
  the time"; replace gradually through seams, "a place where you can alter behavior in your program without editing in
  that place".
- **Selection** (Memon 2017, Shi 2019): measured on test selection only; silent on architecture.

**Measured:** none of these measured suite time before and after such a restructuring; the arXiv searches found no such
measurement (`sources_read.md` section 1). The speed-up has to be measured here, seam by seam (R7).

**Where the sources changed the proposal** (stop condition 2): (a) the proposal's six ports named by technology (git,
event store, graph, sessions, files, clock) become four named by purpose, and the clock becomes an argument (R3,
Cockburn); (b) a rule module is declared its stage's public API and is tested on the decisions it returns, not on port
calls (R2, SWE ch. 12); (c) each stand-in runs the same contract tests as its real adapter (R3, SWE ch. 13). No held
source contradicts a layer.

## 6. The decision

- **AD-041-R1. The dispatcher is five layers with dependencies pointing one way: records, rules, ports, the pass, the command line; a rule imports only records, other rules and the standard library, and takes the time as an argument.**
  Records are plain data (a task row, the loaded configuration, the queue's state, a decision: launch, refuse, hold,
  merge, block, sweep, promote; an event to append). Rules are functions from records to decisions and the events to
  append; they touch no git, file, database, child process or clock, and import no port, adapter, `subprocess`,
  `click` or Neo4j module. The pass imports rules and ports; the command line imports the pass. Ports import records.
- **AD-041-R2. Each stage of the pass has one rule module, and that module is the stage's public API, tested in process by the decisions it returns.**
  The stages: eligibility (the criteria and the static checks), launch planning, the launch (the session's command and
  environment), finish classification, the gate's plan and record, the merge decision, sweep and reconcile, standing
  conditions and streaks (stuck, held, a refusal recorded once), release and promotion, controls and limits, and the
  check-in. A rule test asserts on the decision and the events returned (state), never on which port was called
  (SWE ch. 12). Much of eligibility and all of launch planning already sit in `core/dispatch.py`.
- **AD-041-R3. The rules reach the world through four ports named by purpose, each with one real adapter and one in-memory stand-in owned beside it, and the same contract tests run against both.**
  The ports: **the queue** (tasks, claims and their states: today the graph), **the record** (the event store and its
  journals), **the workspace** (the repository, its worktrees and the files in them, including any register or
  configuration the pass reads), **the sessions** (start, watch, stop and probe child processes: a dispatched session,
  a gate run, the controls' planted requests). The clock is not a port: the pass reads it once and passes it. A port is
  no wider than the pass needs (Cockburn's two to four; SWE ch. 13's fake at the root).
- **AD-041-R4. The pass is a thin shell: it reads state through the ports, calls the rules and applies their decisions through the ports, and makes no decision inline; the command line parses arguments and prints, and does nothing else.**
  `_pass`, `dispatch_once`, `_merge` and `finish_session` shrink to this, one seam at a time (R7). Humble Object.
- **AD-041-R5. A test lives at the layer of the claim it makes: a rule's claim in a rule test, an adapter's in its contract test against the real thing, and wiring in one or two whole-pass tests per stage on the real adapters; a new rule's first test is a rule test.**
  A test that enters through the scaffold names in its docstring the wiring claim no rule test can make (a child sees
  an environment variable; a commit lands; two passes leave the store byte-identical). A whole-pass test whose
  wiring claim is already made by another of its stage may use the stand-ins (Cockburn's own test), so it pays for
  the pass and not for the probe, the register or git.
- **AD-041-R6. Two sensors report, and neither stops anything: per merge, the new tests that enter through the scaffold; and any rule module that imports an adapter or an effect.**
  Both are counted at the gate and shown where the gate's record is read (`seldon go`), with the test or the import
  named. They are readings for the coordinator, not refusals: no stop, alert or check-in is added (the task's stop
  condition 3; `~/GitHub/CLAUDE.md` section 16, "a change adds a sensor by default").
- **AD-041-R7. The dispatcher is migrated one seam at a time, never rewritten, in the plan's order of measured seconds, and each seam records its before and after.**
  A seam task names its stage or port; extracts the decision as a rule if it is not one; maps each scaffold test's
  claims to rule or contract tests, adding the missing ones; keeps the whole-pass tests R5 allows; re-runs the SEL-169
  seeds that failed the files it changes and one hand-made break per moved claim; and records, from the gate's JUnit
  and `docs/evidence/sel183/tools/reach_share.py`, the test-seconds and the selection share before and after, against
  the hypothesis it wrote first. Strangler Fig; Legacy Seam.
- **AD-041-R8. No seam changes behaviour: every event, criterion, refusal, exit code and merge outcome is the same before and after, and the whole-pass tests kept, with the serial transcript, are the evidence.**
  A seam that finds a behaviour it believes wrong files it as its own Issue and leaves it.

## 7. The hypothesis and the trial

The first seam, by the task's definition (the stage with the most seconds in tests whose rule is already pure), is
**launch planning** (`prediction.md`): four scaffold tests, 228 s in SEL-175's gate and 340 s in SEL-172's.
- **H1 (time):** each moved claim is checked in 0.02 to 0.5 s; the stage keeps one or two whole-pass tests; the saving
  is 99 to 180 test-seconds in SEL-175's terms and 134 to 286 in SEL-172's, 0.7 to 1.5 % of the suite.
- **H2 (selection):** a change to `plan_launches` selects 22.5 % of test-seconds now and about 21.0 % after; refuted
  below 17 % or above 23 %.
- **H3 (safety):** every hand-made break the four tests catch today, and every SEL-169 seed that fails their files, is
  still caught.

The trial (`trial/runs.txt`): three rule tests, 0.11 s together, against 46.0 to 48.2 s for the three scaffold tests,
three runs each; the rule tests caught 3 of 3 hand-made breaks, the scaffold tests 2 of 3. **Protocol departure:** the
trial ran before `prediction.md` was written, so H1's per-test bound is informed by it; H1's saving, H2 and H3 predict
the seam's own build and remain untested.

The larger savings are port seams, not rule seams: the probe (40 % of the five costliest files' time, about half of
each launching test), the scaffold project's build (1.64 s), git's process per question (23 %) and the register read
(2.1 s a read). The plan orders all seams by predicted saving from these measurements, so its item 1 is the probe
answered by a stand-in through the sessions port (predicted 1,500 to 3,200 test-seconds, refuted under 1,000), and
launch planning, the first *rule* seam that H1 to H3 are about, is item 4.

## 8. Lessons learned

1. **Selection cannot cut what structure keeps reachable.** Three tasks on which tests to select changed little,
   because nearly every test reached the pass. Selection is a property of the suite's structure; the structure came
   first and was not looked at until now.
2. **The cheap path must exist before the expensive one is copied, and must be the one copied.** `plan_launches` had
   its rule layer and its 50 fast tests from SEL-004; the scaffold copies came later anyway. R5's docstring rule and
   R6's sensor exist for this.
3. **Measure before naming the cause.** The database was the assumed cost; it is 2.3 %. The probe, a register read and
   git are most of it, and no test is about any of them.
4. **A test of a scratch project read the real repository.** `qc.parallel_records` reads seldon's own register from
   the source checkout in every test that checks `status` or a parallel opt-in, so the test's cost grows with
   seldon's history. A small test has no such input (Test Sizes: "no file system"); R3's workspace port names it.
5. **A rule test can be stronger than the scaffold test it replaces.** In the trial it caught a break the scaffold test
   passed, because the whole-pass test asserted only what the pass printed.
6. **Write the prediction before the trial, as the task said.** This session did not; the RESULT says so.

## 9. What is not decided

- The module names and paths of the rule modules, ports and stand-ins, and whether a port is a `Protocol` or a set of
  functions passed in. Each seam decides for its own stage and the next reuses it.
- How the stand-ins are injected into the scaffold (a parameter to the pass, or a scaffold option); the first port
  seam decides.
- Whether `evaluate` is split per criterion or keeps one function with its git reads moved to the pass.
- A target time for the gate. The seams' measured savings will set it.
- Any change to AD-038-R45's probe itself. The sessions port lets a test answer it; the dispatcher still runs it.

## 10. What would show this wrong, and how it is reversed

- **Wrong if** a seam's measured saving falls outside its predicted bounds by more than half, twice in a row; if a
  moved claim misses a hand-made break or a SEL-169 seed its scaffold test caught; or if a seam changes an event,
  criterion or exit code (R8).
- **Wrong in direction if** after three seams the gate's wall time on a typical change has not fallen.
- **Reversed** per seam by restoring the scaffold tests it moved (they are in git) and inlining the rule back. Nothing
  outside seldon's code and tests changes, so no repository needs a cut-over.

## 11. Prior art

Searched before this note was written, by SEL-183 Part A: six queries on both arms (`docs/evidence/sel183/prior_art_searches.txt`).
The internal arm returned no hit in any repository for any of the six, and no earlier note in seldon or its consumers
proposes layering the dispatcher. The library arm returned 40 to 52 rows a query from seldon-biblio and the shared
library, none of them on software architecture or test design (RFCs, SysML, PREMIS, LLM papers): neither graph holds
a source on modular decomposition, ports and adapters or test sizes. The held sources were therefore fetched for this
note (section 5).

### External

- **Adopted: ports and adapters, with in-memory adapters for tests, few ports named by purpose.** A. Cockburn,
  "Hexagonal Architecture" (2005). R3, R5.
- **Adopted: humble object.** M. Fowler, "Humble Object" (2020), after G. Meszaros. R4.
- **Adopted: test size separate from scope; small tests; the hourglass and ice-cream cone as the anti-patterns.**
  T. Winters, T. Manshreck, H. Wright (eds.), *Software Engineering at Google* (2020), ch. 11; S. Stewart, "Test Sizes"
  (Google Testing Blog, 2010). Section 3, R5.
- **Adopted: test through the unit's public API, on state.** *Software Engineering at Google* ch. 12. R2.
- **Adopted: fakes at the root, owned with the real thing, with contract tests on both.** *Software Engineering at
  Google* ch. 13; M. Fowler, "Test Double" (2006), "Mocks Aren't Stubs" (2007), "Unit Test" (2014). R3.
- **Adopted: keep a handful of larger tests for fidelity and configuration.** *Software Engineering at Google* ch. 14.
  R5.
- **Adopted: push tests down the pyramid; contract tests.** M. Fowler, "Test Pyramid" (2012); H. Vocke, "The Practical
  Test Pyramid" (2018). R5.
- **Adopted: gradual replacement through seams, never a rewrite.** M. Fowler, "Strangler Fig" (2024) and "Legacy Seam"
  (2024), quoting M. Feathers. R7.
- **Read for the anti-pattern's name, not relied on for a design element:** Wang et al., "PyNose" (2021,
  arXiv 2108.04639), General Fixture; Misu et al., "Test Smell: A Parasitic Energy Consumer" (arXiv 2310.14548);
  Silva et al., "Exploring Test Smells Across Programming Languages" (arXiv 2611.21613).
- **Read; silent on architecture:** A. Memon et al., "Taming Google-Scale Continuous Testing" (2017); A. Shi, P. Zhao,
  D. Marinov, "Understanding and Improving Regression Test Selection in Continuous Integration" (ISSRE 2019).
- **Named from recall and not held; not relied on** (listed for the operator to drop into
  `~/kg-archive/inbox/gate_research_2026-12-07/`): D. L. Parnas, "On the Criteria To Be Used in Decomposing Systems
  into Modules" (CACM 1972; dl.acm.org and doi.org answered 403); G. Meszaros, *xUnit Test Patterns* (2007: Slow Tests,
  General Fixture, Humble Object); M. Feathers, *Working Effectively with Legacy Code* (2004); G. Bernhardt, "Functional
  Core, Imperative Shell" (off the allowlist); Leong et al., "Assessing Transition-Based Test Selection Algorithms at
  Google" (ICSE-SEIP 2019; no copy on an allowed host).

- web receipt: url https://alistair.cockburn.us/hexagonal-architecture/ | retrieved 2026-12-07
- web receipt: url https://martinfowler.com/bliki/HumbleObject.html | retrieved 2026-12-07
- web receipt: url https://martinfowler.com/bliki/TestPyramid.html | retrieved 2026-12-07
- web receipt: url https://martinfowler.com/articles/practical-test-pyramid.html | retrieved 2026-12-07
- web receipt: url https://martinfowler.com/bliki/StranglerFigApplication.html | retrieved 2026-12-07
- web receipt: url https://martinfowler.com/bliki/LegacySeam.html | retrieved 2026-12-07
- web receipt: url https://martinfowler.com/bliki/TestDouble.html | retrieved 2026-12-07
- web receipt: url https://martinfowler.com/articles/mocksArentStubs.html | retrieved 2026-12-07
- web receipt: url https://martinfowler.com/bliki/UnitTest.html | retrieved 2026-12-07
- web receipt: url https://abseil.io/resources/swe-book/html/ch11.html | retrieved 2026-12-07
- web receipt: url https://abseil.io/resources/swe-book/html/ch12.html | retrieved 2026-12-07
- web receipt: url https://abseil.io/resources/swe-book/html/ch13.html | retrieved 2026-12-07
- web receipt: url https://abseil.io/resources/swe-book/html/ch14.html | retrieved 2026-12-07
- web receipt: url https://testing.googleblog.com/2010/12/test-sizes.html | retrieved 2026-12-07
- web receipt: url https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/45861.pdf | retrieved 2026-12-07
- web receipt: url https://par.nsf.gov/servlets/purl/10175678 | retrieved 2026-12-07
- web receipt: url https://arxiv.org/pdf/2108.04639 | retrieved 2026-12-07
- web receipt: url https://arxiv.org/pdf/2310.14548 | retrieved 2026-12-07
- web receipt: url https://arxiv.org/pdf/2611.21613 | retrieved 2026-12-07
- library receipt: query "modular decomposition information hiding" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows zhang2026rlm#b181:98326-98447, zhang2026rlm#b178:97300-97724, zhang2026rlm#b73:33983-35253, xiong2026alma#b216:87417-87590, xiong2026alma#b402:125871-126477, xiong2026alma#b343:107079-107745, doc_sw_sphinx_needs_1#b2254:43040-43452, arxiv_2406_14325#b64:35384-36970, arxiv_2406_14325#b206:84054-84253, arxiv_2406_14325#b152:72920-73039, doc_rfc8493_1#b214:35727-35766, doc_sw_openfasttrace_ug_reference_oft_command_line#b46:2658-2695, aaai_v40i44_41105#b66:22050-22859, doc_rfc9162_1#b675:125863-126059, doc_rfc9162_1#b420:75705-75927, doc_rfc9162_1#b300:51813-52278, liang2026skillnet#b271:113091-113226, liang2026skillnet#b349:130796-131155, liang2026skillnet#b26:8397-8644, li2024selfroute#b82:28083-28590, li2024selfroute#b29:9289-9925, li2024selfroute#b73:25040-25783, doc_omg_kerml_1#b248:149672-150175, doc_omg_kerml_1#b3679:700759-701390, doc_omg_kerml_1#b6097:883243-883598, zhuge2024agentjudge#b130:41748-41985, zhuge2024agentjudge#b308:84545-85275, zhuge2024agentjudge#b94:26294-26524, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b21:4857-5105, doc_premis_3_0_1#b248:83967-84898, doc_premis_3_0_1#b788:363108-363597, doc_premis_3_0_1#b337:104806-105441, doc_omg_sysml_v2_1#b182:188373-188628, doc_omg_sysml_v2_1#b4375:967250-967713, doc_omg_sysml_v2_1#b4389:970487-970976, gotel1994traceability#b44:11322-11377, gotel1994traceability#b107:34728-35754, gotel1994traceability#b88:30291-30468, arxiv_2104_03986#b148:57321-57622, arxiv_2104_03986#b58:23414-24057, arxiv_2104_03986#b47:19143-19572, doc_who_trs1033_annex4_1#b1684:454684-455782, doc_who_trs1033_annex4_1#b434:111440-111530, doc_who_trs1033_annex4_1#b688:250764-251103, doc_nasa_swe_072_1#b708:123020-123042, doc_nasa_swe_072_1#b624:107287-107624, doc_nasa_swe_072_1#b363:57527-57684, doc_omg_reqif_1_2_1#b1014:107236-107258, doc_omg_reqif_1_2_1#b309:71973-72430, doc_omg_reqif_1_2_1#b96:28549-28666
- library receipt: query "modular decomposition information hiding" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-02-22_arXiv_2408_06292#p168:2465:1588-2072, lesson:2026-02-22_arXiv_2408_06292#p167:2444:129-471, lesson:2026-02-22_arXiv_2408_06292#p157:2280:1189-1271, lesson:2026-05-09_arXiv_2601_03543#p12:225:174-265, lesson:2026-02-22_arXiv_2410_07553#p19:250:0-476, lesson:2026-02-22_arXiv_2505_24332#p4:59:24-86, lesson:2026-02-22_arXiv_2504_15585#p39:936:1929-2129, lesson:2026-02-22_arXiv_2504_15585#p22:558:0-958, lesson:2026-02-22_arXiv_2504_15585#p51:1183:4961-5214, lesson:2026-04-12_arXiv_2303_08774#p55:843:1905-2042, lesson:2026-06-17_arXiv_2310_04835#p16:327:1385-1597, lesson:2026-06-17_arXiv_2310_04835#p12:256:4294-5776, lesson:2026-06-17_arXiv_2310_04835#p16:311:132-158, lesson:2026-02-04_arXiv_2503_16233#p14:336:1837-2790, lesson:2026-02-04_arXiv_2503_16233#p20:503:847-1713, lesson:2026-02-04_arXiv_2503_16233#p3:36:2628-3750, lesson:2026-02-22_arXiv_2508_07407#p49:637:0-534, lesson:2026-05-23_arXiv_2503_01642#p3:43:20-28, lesson:2026-05-23_arXiv_2503_01642#p3:52:252-271, lesson:2026-04-16_arXiv_2602_22790#p3:20:1677-2123, lesson:2026-04-16_arXiv_2602_22790#p4:29:426-995, lesson:2026-04-16_arXiv_2602_22790#p10:92:0-721, lesson:2026-02-22_arXiv_2504_21024#p17:388:601-680, lesson:2026-03-17_arXiv_2303_18223#p111:1915:281-537, lesson:2026-03-17_arXiv_2303_18223#p19:472:642-1125, lesson:2026-03-17_arXiv_2303_18223#p45:944:1165-1351, lesson:2026-02-22_arXiv_2506_13131#p11:209:3330-3516, lesson:2026-02-22_arXiv_2506_13131#p35:515:1360-1380, lesson:2026-02-22_arXiv_2506_13131#p11:204:3109-3228, lesson:2026-04-05_arXiv_2602_20021#p31:256:536-1500, lesson:2026-04-05_arXiv_2602_20021#p26:204:1220-1895, lesson:2026-02-21_arXiv_2510_09517#p18:307:1396-1409, lesson:2026-02-11_arXiv_2504_14765#p59:542:0-545, lesson:2026-02-11_arXiv_2504_14765#p41:341:791-1882, lesson:2026-02-11_arXiv_2504_14765#p14:120:506-1080, lesson:2026-02-22_10_1038_s41586_021_04086_x#p4:167:3305-3318, lesson:2026-02-22_arXiv_2205_10625#p37:523:3304-3318, lesson:2026-02-22_arXiv_2205_10625#p38:540:2841-2855, lesson:2026-02-22_arXiv_2205_10625#p39:555:1640-1654, lesson:2025-12-30_arXiv_2504_02441#p28:320:2103-2868, lesson:2025-12-30_arXiv_2504_02441#p30:343:138-486, lesson:2025-12-30_arXiv_2504_02441#p25:287:1238-1797
- library receipt: query "ports and adapters hexagonal architecture" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_omg_sysml_v2_1#b3783:824629-824650, doc_omg_sysml_v2_1#b306:203785-203881, doc_omg_sysml_v2_1#b3799:828106-828293, ilyas2022saga#b89:30109-30159, ilyas2022saga#b38:13019-13271, ilyas2022saga#b118:41673-41991, doc_sw_openfasttrace_ug_reference_xml_tracing_report#b17:2293-2739, nygard2011adr#b22:431-444, doc_sw_openfasttrace_ug_use_cases_distributing_the_detailing_work#b6:1123-1630, fuchss2025lissa#b144:60014-60243, fuchss2025lissa#b119:37868-38268, fuchss2025lissa#b30:8038-8244, doc_omg_reqif_1_2_1#b183:60999-61022, doc_omg_reqif_1_2_1#b32:19791-20397, doc_omg_reqif_1_2_1#b115:33431-34178, doc_nasa_swe_072_1#b39:1389-1414, doc_nasa_swe_072_1#b433:74071-74096, doc_nasa_swe_072_1#b435:74548-74578, doc_omg_kerml_1#b151:135313-135338, doc_omg_kerml_1#b20:10715-11325, doc_omg_kerml_1#b6180:896423-896670, liu2024lostmiddle#b76:23909-23941, liu2024lostmiddle#b23:7034-7301, liu2024lostmiddle#b77:23943-24216, yu2026multiagentmemory#b37:4571-4614, yu2026multiagentmemory#b38:4616-4873, yu2026multiagentmemory#b42:5623-5898, doc_who_trs1033_annex4_1#b2354:642904-642949, doc_who_trs1033_annex4_1#b1478:403886-404059, doc_who_trs1033_annex4_1#b620:210433-210876, xiong2026alma#b308:101918-102009, xiong2026alma#b171:69235-69423, xiong2026alma#b127:57089-57266, jansen2005decisions#meta, doc_rfc9162_1#b640:119032-119240, doc_sw_openfasttrace_ug_use_cases_partial_tracing_by_responsibility#b12:2063-2181, arxiv_2406_14325#b209:84698-85006, arxiv_2104_03986#b187:69765-70257, arxiv_2104_03986#b84:32986-33395, arxiv_2104_03986#b166:63170-63611, doc_sw_openfasttrace_ug_use_cases_use_cases#b8:1197-1352, lehman2020creativity#b307:117864-118026, lehman2020creativity#b220:103873-104074, lehman2020creativity#b51:11931-12470
- library receipt: query "ports and adapters hexagonal architecture" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-02-22_arXiv_2506_10943#p18:287:2055-2157, lesson:2026-02-22_arXiv_2506_10943#p22:350:1974-2007, lesson:2026-02-22_arXiv_2506_10943#p22:348:935-971, lesson:2026-02-22_arXiv_2401_17244#p8:171:1544-1567, lesson:2026-02-22_arXiv_2410_05080#p40:652:4212-4349, lesson:2026-02-22_arXiv_2408_06292#p119:1698:639-1043, lesson:2026-02-22_arXiv_2408_06292#p118:1685:1026-1310, lesson:2026-02-22_arXiv_2408_06292#p115:1632:1349-1474, lesson:2026-02-22_arXiv_2305_16504#p14:266:586-1010, lesson:2026-02-22_arXiv_2305_16504#p18:316:0-169, lesson:2026-02-22_arXiv_2504_08066#p38:514:628-696, lesson:2026-04-12_arXiv_2303_08774#p9:136:32-487, lesson:2026-04-12_arXiv_2303_08774#p9:137:489-946, lesson:2026-05-09_arXiv_2602_22302#p22:390:1571-1673, lesson:2026-05-09_arXiv_2602_22302#p22:385:923-951, lesson:2026-04-06_arXiv_2410_21680#p3:47:266-2129, lesson:2026-04-06_arXiv_2410_21680#p15:521:1000-1567, lesson:2026-02-22_arXiv_2405_14767#p5:171:3278-3335, lesson:2026-02-22_arXiv_2405_14767#p5:170:3246-3276, lesson:2026-02-22_arXiv_2405_14767#p5:165:3080-3107, lesson:2026-02-22_arXiv_2505_16938#p16:233:738-891, lesson:2026-02-22_arXiv_2505_16938#p4:41:217-470, lesson:2026-02-22_arXiv_2505_16938#p29:483:2588-2820, lesson:2026-02-22_arXiv_2411_04468#p27:296:1691-1904, lesson:2026-02-22_arXiv_2508_07407#p4:46:276-492, lesson:2026-02-22_arXiv_2508_07407#p8:132:0-25, lesson:2026-02-22_arXiv_2502_17506#p17:316:3387-3580, lesson:2026-02-22_arXiv_2503_15558#p7:123:1069-1255, lesson:2026-02-22_arXiv_2503_15558#p7:125:1425-1978, lesson:2026-02-22_arXiv_2503_15558#p8:149:289-997, lesson:2026-02-22_arXiv_2504_08806#p30:219:2410-2565, lesson:2026-02-22_arXiv_2504_08806#p7:42:1472-1804, lesson:2026-02-22_arXiv_2302_12927#p9:97:1748-1919, lesson:2026-02-22_arXiv_2302_12927#p13:143:1376-1880, lesson:2026-06-20_arXiv_2603_27277#p4:90:4202-4239, lesson:2026-06-20_arXiv_2603_27277#p4:95:4347-4621, lesson:2026-06-20_arXiv_2603_27277#p3:35:2254-2469, lesson:2026-02-22_arXiv_2502_18439#p20:499:1207-2206, lesson:2026-02-22_arXiv_2505_14996#p17:333:1547-1924, lesson:2026-02-22_arXiv_2505_14996#p17:329:995-1179, lesson:2026-02-22_arXiv_2505_14996#p16:300:2044-2291
- library receipt: query "functional core imperative shell" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_omg_kerml_1#b3200:582638-582827, doc_omg_kerml_1#b3221:588826-589601, doc_omg_kerml_1#b3327:610044-611037, arxiv_2104_03986#b230:83502-84189, arxiv_2104_03986#b238:86411-86732, doc_omg_sysml_v2_1#b7300:1071192-1071238, doc_omg_sysml_v2_1#b3681:806446-806834, doc_omg_sysml_v2_1#b4060:893587-893980, doc_premis_3_0_1#b232:78912-80013, doc_premis_3_0_1#b492:208611-209678, doc_premis_3_0_1#b51:22530-23192, doc_sw_openfasttrace_ug_use_cases_writing_a_specification#b29:4237-4420, doc_sw_openfasttrace_2#b15:4313-4372, doc_sw_openfasttrace_ug_reference_input_format_support#b48:3288-3332, doc_argondigital_verification_methods_1#b108:13060-13071, doc_sw_sphinx_needs_2#b80:3697-3797, ilyas2022saga#b24:7712-8123, ilyas2022saga#b248:86712-86930, ilyas2022saga#b152:61235-62135, doc_sw_openfasttrace_ug_oft_api_using_oft_from_java#b38:3222-3357, doc_omg_reqif_1_2_1#b1318:116929-116946, doc_omg_reqif_1_2_1#b907:101742-101818, doc_omg_reqif_1_2_1#b197:67095-67395, doc_sw_requiem_1#b45:2967-3011, liang2026skillnet#b81:24129-24241, liang2026skillnet#b68:20130-20232, liang2026skillnet#b49:15013-15400, arxiv_2406_14325#b31:18516-18556, arxiv_2406_14325#b28:15998-16992, doc_nasa_swe_072_1#b601:101206-101339, doc_nasa_swe_072_1#b213:29463-29975, doc_nasa_swe_072_1#b65:2275-2843, doc_sw_openfasttrace_ug_oft_api_oft_api#b4:475-730, zhuge2024agentjudge#b13:1755-1825, zhuge2024agentjudge#b308:84545-85275, zhuge2024agentjudge#b281:71270-72430, lehman2020creativity#b149:77186-77530, lehman2020creativity#b277:113013-113178, lehman2020creativity#b127:65293-65759, nygard2011adr#b34:2314-2514
- library receipt: query "functional core imperative shell" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-02-22_arXiv_2501_13299#p10:206:4918-5171, lesson:2026-02-22_arXiv_2501_13299#p25:421:369-575, lesson:2026-02-22_arXiv_2501_13299#p25:423:587-806, lesson:2026-02-22_arXiv_2505_02484#p180:2393:927-1022, lesson:2026-02-22_arXiv_2505_02484#p144:1755:1181-1512, lesson:2026-02-22_arXiv_2505_02484#p191:2580:471-956, lesson:2026-02-22_arXiv_2402_10980#p12:191:2079-2157, lesson:2026-02-22_arXiv_2402_10980#p12:190:1602-2077, lesson:2026-02-22_arXiv_2408_06292#p50:671:1231-1272, lesson:2026-02-22_arXiv_2408_06292#p50:672:1274-2324, lesson:2026-02-22_arXiv_2408_06292#p50:670:1186-1229, lesson:2026-02-22_arXiv_2412_16075#p31:313:3634-3705, lesson:2026-02-22_arXiv_2412_16075#p25:243:3618-3660, lesson:2026-02-22_arXiv_2503_09263#p22:486:1475-2553, lesson:2026-02-22_arXiv_2503_09263#p20:429:1386-2517, lesson:2026-02-22_arXiv_2503_09263#p21:457:1420-2551, lesson:2026-02-22_arXiv_2502_05453#p372:5707:1766-1783, lesson:2026-02-22_arXiv_2407_16741#p3:55:1814-1824, lesson:2026-02-22_arXiv_2407_16741#p26:469:1564-1663, lesson:2026-02-22_arXiv_2407_16741#p20:350:1137-1347, lesson:2026-03-17_arXiv_2601_10338#p2:56:4184-4199, lesson:2026-03-17_arXiv_2601_10338#p8:207:586-615, lesson:2026-03-17_arXiv_2601_10338#p22:588:2233-2303, lesson:2026-02-22_arXiv_2407_19056#p4:81:312-333, lesson:2026-02-22_arXiv_2407_19056#p16:251:772-915, lesson:2026-02-22_arXiv_2407_19056#p13:206:2557-3061, lesson:2026-02-22_arXiv_2508_03341#p23:518:230-259, lesson:2026-04-16_arXiv_2602_22790#p4:39:3557-4229, lesson:2026-04-16_arXiv_2602_22790#p5:40:0-453, lesson:2026-04-16_arXiv_2602_22790#p4:26:0-231, lesson:2026-05-09_arXiv_2604_01707#p20:582:606-635, lesson:2026-03-17_arXiv_2602_12670#p35:636:204-267, lesson:2026-03-17_arXiv_2602_12670#p16:345:292-575, lesson:2026-03-17_arXiv_2602_12670#p19:395:0-706, lesson:2026-03-22_arXiv_2512_10696#p11:231:1677-3536, lesson:2026-03-22_arXiv_2512_10696#p10:214:1236-1682, lesson:2026-05-23_arXiv_2412_02035#p15:270:9408-9495, lesson:2026-05-23_arXiv_2412_02035#p16:608:8680-8787, lesson:2026-05-23_arXiv_2412_02035#p16:605:8495-8630, lesson:2026-02-22_arXiv_2307_13854#p2:32:368-379, lesson:2026-02-22_arXiv_2307_13854#p2:34:390-401, lesson:2026-02-22_arXiv_2307_13854#p9:184:127-137, lesson:2026-02-22_arXiv_2405_20309#p12:210:791-1170, lesson:2026-02-22_arXiv_2405_20309#p8:165:0-22, lesson:2026-02-22_arXiv_2405_20309#p6:126:267-299, lesson:2024-05-17_arXiv_1209_5145#p4:48:818-1174, lesson:2024-05-17_arXiv_1209_5145#p4:41:0-26, lesson:2026-02-22_arXiv_2411_04872#p8:132:1564-1575, lesson:2026-02-22_arXiv_2411_04872#p8:130:1461-1512
- library receipt: query "test pyramid test size hermetic" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_omg_sysml_v2_1#b7220:1069405-1069463, doc_omg_sysml_v2_1#b7151:1067699-1067975, doc_omg_sysml_v2_1#b8618:1128348-1129060, han2017checklists#b47:19977-20450, han2017checklists#b71:27524-28300, han2017checklists#b70:26078-27522, fuchss2025lissa#b110:33238-34039, fuchss2025lissa#b136:52522-53662, fuchss2025lissa#b127:46746-47339, doc_omg_kerml_1#b3135:577076-577116, arxiv_2104_03986#b157:59775-59850, arxiv_2104_03986#b53:21494-22039, arxiv_2104_03986#b45:17959-18708, doc_who_trs1033_annex4_1#b1684:454684-455782, doc_who_trs1033_annex4_1#b217:51929-52250, doc_who_trs1033_annex4_1#b1572:425220-426083, doc_rfc9162_1#b286:50059-50104, doc_rfc9162_1#b85:16939-17105, xiong2026alma#b34:21372-21859, xiong2026alma#b31:19906-20601, xiong2026alma#b419:133590-133749, zhang2026rlm#b41:14683-14991, zhang2026rlm#b180:98109-98324, zhang2026rlm#b231:119482-120040, doc_sw_sphinx_needs_1#b2268:44110-44120, chen2023chatgpt#b210:66014-66444, chen2023chatgpt#b20:9980-10857, chen2023chatgpt#b19:9389-9978, doc_premis_3_0_1#b455:159089-160342, doc_premis_3_0_1#b382:109836-109872, zhao2024expel#b60:24881-26067, zhao2024expel#b189:61184-61793, zhao2024expel#b87:38679-39117, doc_sw_sphinx_needs_2#b380:23966-24002, li2024kgllm#b67:18900-19384, li2024kgllm#b44:12965-14768, li2024kgllm#b107:31672-31897, liang2026skillnet#b76:22391-23009, liang2026skillnet#b182:73067-73567, liang2026skillnet#b286:116387-116555, arxiv_2406_14325#b183:79472-79702, arxiv_2406_14325#b192:81380-81587, arxiv_2406_14325#b41:21779-22379, doc_nasa_swe_072_1#b150:19336-19505, doc_nasa_swe_072_1#b251:39336-39906, doc_nasa_swe_072_1#b239:34904-35327, liu2024lostmiddle#b176:54648-55115, liu2024lostmiddle#b91:31275-32088, liu2024lostmiddle#b132:43661-43828, li2024selfroute#b74:25785-25917, li2024selfroute#b106:33615-33737, li2024selfroute#b50:17485-17764
- library receipt: query "test pyramid test size hermetic" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-05-23_arXiv_2307_16648#p10:109:453-501, lesson:2026-04-12_arXiv_2406_02069#p31:490:474-982, lesson:2026-04-12_arXiv_2406_02069#p27:466:25-422, lesson:2026-04-12_arXiv_2406_02069#p29:472:25-424, lesson:2026-03-27_arXiv_2306_04528#p5:89:5019-5342, lesson:2026-02-26_arXiv_2409_13731#p23:312:1411-1427, lesson:2026-02-22_arXiv_2410_05080#p47:797:76-165, lesson:2026-02-22_arXiv_2410_05080#p37:545:161-261, lesson:2026-02-22_arXiv_2410_05080#p44:740:1846-1935, lesson:2026-02-22_arXiv_2501_12599#p15:420:2047-2240, lesson:2026-02-22_arXiv_2501_12599#p15:433:2504-2698, lesson:2026-02-22_arXiv_2501_12599#p15:425:2262-2453, lesson:2026-02-11_arXiv_2504_14765#p97:972:701-1007, lesson:2026-02-11_arXiv_2504_14765#p98:978:0-329, lesson:2026-02-22_arXiv_2502_04780#p13:389:2842-2891, lesson:2026-04-05_arXiv_2604_01007#p14:182:961-978, lesson:2026-04-05_arXiv_2604_01007#p5:51:1960-2000, lesson:2026-04-05_arXiv_2604_01007#p8:90:3998-4030, lesson:2026-02-22_arXiv_2502_07202#p15:223:454-479, lesson:2026-02-22_arXiv_2502_07202#p14:210:411-539, lesson:2026-04-12_arXiv_2001_08361#p11:248:70-117, lesson:2026-04-12_arXiv_2001_08361#p24:686:851-1359, lesson:2026-04-12_arXiv_2001_08361#p3:27:0-13, lesson:2026-02-22_arXiv_2504_03160#p12:376:5149-5181, lesson:2026-02-22_arXiv_2504_03160#p12:374:4980-5137, lesson:2026-02-22_arXiv_2504_03160#p12:348:2944-3094, lesson:2026-02-22_arXiv_2410_02958#p39:980:2130-2473, lesson:2026-02-22_arXiv_2410_02958#p40:981:0-474, lesson:2026-02-22_arXiv_2410_02958#p43:1039:0-643, lesson:2026-01-28_10_1007_s11135_017_0533_4#p32:498:1290-1453, lesson:2024-05-17_arXiv_2010_14048#p8:101:3-318, lesson:2024-05-17_arXiv_2010_14048#p8:109:806-939, lesson:2026-02-22_arXiv_2409_12959#p13:314:0-207, lesson:2026-02-22_arXiv_2409_12959#p12:313:3552-4038, lesson:2026-04-12_arXiv_2502_02617#p12:367:0-423, lesson:2026-04-12_arXiv_2502_02617#p13:377:371-422, lesson:2026-04-12_arXiv_2502_02617#p14:390:268-290, lesson:2026-02-22_arXiv_2310_03302#p33:615:912-1158, lesson:2026-02-22_arXiv_2310_03302#p24:447:122-565, lesson:2026-02-22_arXiv_2310_03302#p33:621:1312-1565, lesson:2026-02-22_arXiv_2503_22732#p14:278:4086-4129, lesson:2026-02-22_arXiv_2503_22732#p41:1086:612-1949, lesson:2026-02-22_arXiv_2503_22732#p8:219:2706-2849, lesson:2026-05-09_arXiv_2602_22302#p32:527:451-1229, lesson:2026-05-09_arXiv_2602_22302#p61:1067:1478-1922
- library receipt: query "slow tests shared fixture test smell" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_who_trs1033_annex4_1#b217:51929-52250, doc_who_trs1033_annex4_1#b1572:425220-426083, doc_who_trs1033_annex4_1#b790:268559-269102, zhang2026rlm#b151:69340-69620, zhang2026rlm#b60:27813-28582, zhang2026rlm#b177:96828-97298, browning2014doorstop#b58:15401-15590, browning2014doorstop#b15:2629-3219, browning2014doorstop#b53:14046-14462, doc_sw_sphinx_needs_2#b380:23966-24002, doc_sw_openfasttrace_ug_use_cases_partial_tracing_by_responsibility#b17:2528-2622, doc_sw_openfasttrace_ug_use_cases_tracing_the_whole_chain_in_the_same_file_system#b8:842-1113, xiong2026alma#b34:21372-21859, xiong2026alma#b91:45767-45961, xiong2026alma#b31:19906-20601, arxiv_2104_03986#b81:32292-32638, arxiv_2104_03986#b16:5392-6326, arxiv_2104_03986#b118:48403-48804, zhao2024expel#b110:44697-44768, zhao2024expel#b86:37857-38677, zhao2024expel#b75:33459-33609, doc_rfc9162_1#b513:89369-89756, doc_rfc9162_1#b300:51813-52278, doc_premis_3_0_1#b226:76254-76271, doc_sw_openfasttrace_2#b10:1465-4035, doc_sw_doorstop_2#b1:190-1486, doc_sw_strictdoc_1#b47:1417-1424, doc_sw_sphinx_needs_1#b1193:21960-21973, li2024selfroute#b106:33615-33737, li2024selfroute#b73:25040-25783, li2024selfroute#b31:9953-10315, li2024kgllm#b96:29951-30374, li2024kgllm#b58:17500-17896, li2024kgllm#b44:12965-14768, zhuge2024agentjudge#b102:32311-32970, zhuge2024agentjudge#b106:33901-34326, zhuge2024agentjudge#b109:34688-34892, chen2023chatgpt#b104:40809-41111, chen2023chatgpt#b97:38089-38312, chen2023chatgpt#b90:35143-35685, arxiv_2406_14325#b41:21779-22379, arxiv_2406_14325#b39:21064-21416
- library receipt: query "slow tests shared fixture test smell" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-05-09_arXiv_2601_18278#p10:134:970-1249, lesson:2026-06-20_arXiv_2603_27277#p5:105:2429-2557, lesson:2026-06-20_arXiv_2603_27277#p6:126:2422-2797, lesson:2026-02-22_arXiv_2510_02387#p24:490:1116-2705, lesson:2026-02-22_arXiv_2510_02387#p53:1081:1107-1161, lesson:2026-02-22_arXiv_2510_02387#p53:1082:1163-1352, lesson:2026-02-22_arXiv_2405_12819#p27:414:526-927, lesson:2026-04-05_arXiv_2603_03823#p4:92:647-728, lesson:2026-04-05_arXiv_2603_03823#p6:130:488-843, lesson:2026-04-05_arXiv_2603_03823#p5:100:48-151, lesson:2026-03-15_arXiv_2403_00578#p5:160:63-148, lesson:2026-02-22_arXiv_2502_18449#p24:350:161-282, lesson:2026-02-22_arXiv_2502_18449#p24:349:110-159, lesson:2026-02-22_arXiv_2502_18449#p24:364:3564-4173, lesson:2026-02-22_arXiv_2509_09498#p9:209:1765-2352, lesson:2026-02-22_arXiv_2509_09498#p10:212:0-389, lesson:2026-02-22_arXiv_2508_04652#p15:627:3120-3141, lesson:2026-02-22_arXiv_2508_04652#p14:582:5426-5813, lesson:2026-02-22_arXiv_2508_04652#p11:444:2768-2902, lesson:2026-02-22_arXiv_2509_01813#p12:240:2109-3082, lesson:2026-02-22_arXiv_2509_01813#p12:230:1044-1689, lesson:2026-04-12_arXiv_2303_08774#p68:991:796-809, lesson:2026-04-12_arXiv_2303_08774#p64:943:2179-2380, lesson:2026-04-12_arXiv_2303_08774#p68:995:847-1052, lesson:2026-06-13_arXiv_2410_21155#p15:227:912-1294, lesson:2026-02-22_arXiv_2406_09187#p18:206:0-282, lesson:2026-02-22_arXiv_2406_09187#p18:215:1651-2287, lesson:2026-02-22_arXiv_2407_14931#p30:577:1183-1906, lesson:2026-02-22_arXiv_2407_14931#p3:69:1675-1685, lesson:2026-02-22_arXiv_2510_04618#p28:412:1639-1736, lesson:2026-02-22_arXiv_2407_02112#p14:243:665-891, lesson:2026-02-22_arXiv_2407_02112#p5:92:1781-3144, lesson:2026-02-22_arXiv_2407_02112#p18:305:0-1074, lesson:2026-02-22_arXiv_2410_20285#p7:115:333-687, lesson:2026-02-22_arXiv_2410_20285#p27:359:1642-1855, lesson:2026-02-22_arXiv_2410_20285#p27:358:1342-1640, lesson:2026-02-22_arXiv_2504_13805#p5:78:5082-5376, lesson:2026-02-22_arXiv_2504_13805#p5:70:0-997, lesson:2026-03-17_arXiv_2602_12670#p18:389:1839-1971, lesson:2026-03-17_arXiv_2602_12670#p17:371:2060-2282, lesson:2026-03-17_arXiv_2602_12670#p37:683:1874-2276, lesson:2026-02-01_arXiv_2601_02451#p6:192:3472-3667, lesson:2026-02-01_arXiv_2601_02451#p5:163:1167-1636
- library receipt: query "strangler incremental migration legacy seam" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows ilyas2022saga#b209:77821-77969, ilyas2022saga#b76:25952-26496, ilyas2022saga#b83:27605-27909, doc_premis_3_0_1#b265:90275-90505, doc_premis_3_0_1#b442:139210-139660, doc_premis_3_0_1#b925:405537-406044, adler2021incremental#meta, doc_rfc8493_1#b242:39675-39704, doc_rfc8493_1#b23:4690-5054, amodei2016concrete#b289:108745-108892, amodei2016concrete#b165:89249-89471, amodei2016concrete#b298:110041-110228, doc_omg_kerml_1#b1175:360493-360854, doc_omg_kerml_1#b4949:787870-788059, doc_omg_kerml_1#b645:248134-248515, liang2026skillnet#b182:73067-73567, liang2026skillnet#b187:80946-81783, liang2026skillnet#b186:80218-80944, doc_sw_sphinx_needs_1#b43:735-753, doc_sw_sphinx_needs_2#b43:732-750, doc_omg_sysml_v2_1#b3908:856669-857180, doc_omg_sysml_v2_1#b4153:912811-912999, doc_omg_sysml_v2_1#b6356:1039109-1039437, doc_sw_madr_1#b37:4635-4682, yu2026multiagentmemory#b79:15185-15385, yu2026multiagentmemory#b73:13846-14106, li2024kgllm#b44:12965-14768, li2024kgllm#b132:37472-37685, li2024kgllm#b27:7457-7980, doc_who_trs1033_annex4_1#b1399:385882-385961, doc_who_trs1033_annex4_1#b1308:363588-363971, doc_who_trs1033_annex4_1#b1277:355605-356117, xiong2026alma#b43:24551-24817, xiong2026alma#b188:73984-74296, xiong2026alma#b97:47582-47938, doc_rfc9162_1#b300:51813-52278, doc_rfc9162_1#b49:12348-12560, doc_rfc9162_1#b465:83040-83290, zhang2026rlm#b115:52054-52170, zhang2026rlm#b138:64395-64856, zhang2026rlm#b56:25328-26082, fuchss2025lissa#b215:82526-82963, fuchss2025lissa#b172:70891-71491, fuchss2025lissa#b166:68735-69455, li2024selfroute#b15:3970-4486, li2024selfroute#b49:16848-17483, li2024selfroute#b9:1696-2417, doc_nasa_swe_072_1#b622:106602-106845, doc_nasa_swe_072_1#b630:109540-109905, doc_nasa_swe_072_1#b115:11431-11980
- library receipt: query "strangler incremental migration legacy seam" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-02-22_arXiv_2508_04903#p8:229:0-1863, lesson:2026-02-22_arXiv_2508_04903#p13:355:1948-2712, lesson:2026-02-22_arXiv_2508_04903#p4:144:3767-4277, lesson:2026-03-17_arXiv_2303_18223#p86:1593:5403-5444, lesson:2026-03-17_arXiv_2303_18223#p86:1590:5107-5381, lesson:2026-02-22_arXiv_2410_05080#p44:719:439-483, lesson:2026-02-22_arXiv_2410_05080#p46:766:480-524, lesson:2026-02-22_arXiv_2410_05080#p31:349:0-1029, lesson:2026-07-25_arXiv_2603_22528#p10:153:1955-3663, lesson:2026-07-25_arXiv_2603_22528#p1:18:2883-3358, lesson:2026-07-25_arXiv_2603_22528#p22:415:3878-5179, lesson:2026-02-22_arXiv_2311_05772#p17:358:4012-4371, lesson:2026-02-22_arXiv_2311_05772#p8:145:63-831, lesson:2026-02-22_arXiv_2311_05772#p9:161:412-1253, lesson:2026-02-22_arXiv_2506_02951#p9:262:1005-1717, lesson:2026-02-22_arXiv_2506_02951#p4:146:3466-3851, lesson:2026-03-17_arXiv_2602_12670#p39:705:224-337, lesson:2026-03-17_arXiv_2602_12670#p25:506:262-725, lesson:2026-03-17_arXiv_2602_12670#p26:525:262-725, lesson:2026-05-09_arXiv_2602_22302#p40:687:461-2174, lesson:2026-05-09_arXiv_2602_22302#p36:585:891-1374, lesson:2026-05-09_arXiv_2602_22302#p13:186:0-340, lesson:2026-02-22_arXiv_2502_07202#p15:230:1421-2805, lesson:2026-02-22_arXiv_2502_07202#p19:293:1420-2310, lesson:2026-02-22_arXiv_2502_07202#p16:242:306-1909, lesson:2026-02-26_arXiv_2602_14740#p30:434:2064-2152, lesson:2026-02-26_arXiv_2602_14740#p10:122:1268-1526, lesson:2026-02-26_arXiv_2602_14740#p19:273:1732-1971, dynsteer2026#p15:290:1875-2174, dynsteer2026#p4:46:1311-1919, dynsteer2026#p5:60:0-670, lesson:2026-03-14_10_1515_forma_2016_0023#p5:139:1394-1495, lesson:2026-02-22_arXiv_2510_06217#p22:418:56-388, lesson:2026-02-22_arXiv_2510_06217#p7:139:2042-2398, lesson:2026-05-23_arXiv_2509_04696#p6:133:2004-2100, lesson:2026-02-01_arXiv_2601_02451#p3:98:2564-3780, lesson:2026-02-01_arXiv_2601_02451#p10:326:1896-3744, lesson:2026-02-01_arXiv_2601_02451#p2:19:1490-2223, lesson:2026-02-22_arXiv_2601_12538#p82:730:1249-1451, lesson:2026-02-22_arXiv_2601_12538#p88:805:2148-2299, lesson:2026-02-22_arXiv_2601_12538#p103:966:977-1224, lesson:2026-03-13_arXiv_2204_07309#p7:246:3098-3189, lesson:2026-03-13_arXiv_2204_07309#p7:226:1713-2921, lesson:2026-03-13_arXiv_2204_07309#p3:108:6194-6463, lesson:2026-03-21_arXiv_2602_16935#p5:59:1045-2031, lesson:2026-03-21_arXiv_2602_16935#p12:172:3502-4190, lesson:2026-03-21_arXiv_2602_16935#p13:180:2910-3951, lesson:2025-12-26_10_1038_s41598_024_56042_0#p5:87:3595-3618, lesson:2025-12-26_10_1038_s41598_024_56042_0#p5:84:3049-3491, lesson:2025-12-26_10_1038_s41598_024_56042_0#p5:94:3885-4541, lesson:2026-06-20_arXiv_2603_27277#p4:96:4623-4654, lesson:2026-06-20_arXiv_2603_27277#p6:145:4061-4088, lesson:2026-06-20_arXiv_2603_27277#p3:55:2738-2975

### Internal

- **SEL-169's note** (`docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`,
  section 6, lines 308 to 323): the median change selects 0.78 of test-seconds, and the functions that select most are
  the pass's: "Most test files of the dispatcher, the stations and the hooks drive a whole pass through a scaffold. So
  any change to the pass reaches most of the suite." This note answers that finding with structure, not selection.
- **SEL-004's `plan_launches`** (`seldon/core/dispatch.py:694`) and its 50 in-process tests
  (`tests/test_dispatch_concurrency.py`): the rule layer of R1 and R2, already built for one stage. Adopted as the
  pattern; section 2 item 5.
- **`advance_stuck`'s docstring** (`seldon/core/dispatch.py:2526`): "Pure, so the whole re-arm rule is testable without
  a clock, a graph or a notifier." The time-as-an-argument rule of R1, already stated in the code.
- The ruling AD-038-R45 (`docs/design/AD-038_ADDENDUM_16_a_coordination_lane_project_premises_a_minted_session_identity_and_tried_limits.md`
  line 104): the controls' planted probe, unchanged here; R3's sessions port lets a whole-pass test answer it.
- The ruling AD-037-R28 and SEL-114 (`seldon/core/qc.py:410`, `SELDON_ROOT`): the register is "the checkout's data", which is
  why a test reads seldon's own register; R3's workspace port carries it.
- **SEL-174R and SEL-175's RESULTs**: the budget and the re-recorded reach table, which this note's measurements use
  (`state/reach_table.json.gz`).

- internal receipt: query "modular decomposition information hiding" | repo seldon@cc735777be1cb16cdf4e4232405d1c1c0de633c5 | hits none
- internal receipt: query "modular decomposition information hiding" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits none
- internal receipt: query "modular decomposition information hiding" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "modular decomposition information hiding" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "modular decomposition information hiding" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "modular decomposition information hiding" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "modular decomposition information hiding" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "modular decomposition information hiding" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "modular decomposition information hiding" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "modular decomposition information hiding" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "modular decomposition information hiding" | repo factory@173a619a0871365cd664a0cda1053bdae3037434 | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo seldon@cc735777be1cb16cdf4e4232405d1c1c0de633c5 | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "ports and adapters hexagonal architecture" | repo factory@173a619a0871365cd664a0cda1053bdae3037434 | hits none
- internal receipt: query "functional core imperative shell" | repo seldon@cc735777be1cb16cdf4e4232405d1c1c0de633c5 | hits none
- internal receipt: query "functional core imperative shell" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits none
- internal receipt: query "functional core imperative shell" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "functional core imperative shell" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "functional core imperative shell" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "functional core imperative shell" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "functional core imperative shell" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "functional core imperative shell" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "functional core imperative shell" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "functional core imperative shell" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "functional core imperative shell" | repo factory@173a619a0871365cd664a0cda1053bdae3037434 | hits none
- internal receipt: query "test pyramid test size hermetic" | repo seldon@cc735777be1cb16cdf4e4232405d1c1c0de633c5 | hits none
- internal receipt: query "test pyramid test size hermetic" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits none
- internal receipt: query "test pyramid test size hermetic" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "test pyramid test size hermetic" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "test pyramid test size hermetic" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "test pyramid test size hermetic" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "test pyramid test size hermetic" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "test pyramid test size hermetic" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "test pyramid test size hermetic" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "test pyramid test size hermetic" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "test pyramid test size hermetic" | repo factory@173a619a0871365cd664a0cda1053bdae3037434 | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo seldon@cc735777be1cb16cdf4e4232405d1c1c0de633c5 | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "slow tests shared fixture test smell" | repo factory@173a619a0871365cd664a0cda1053bdae3037434 | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo seldon@cc735777be1cb16cdf4e4232405d1c1c0de633c5 | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "strangler incremental migration legacy seam" | repo factory@173a619a0871365cd664a0cda1053bdae3037434 | hits none
