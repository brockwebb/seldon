# SEL-183: what the held sources say about the proposed dispatcher architecture

- **Date:** 2026-12-07
- **By:** SEL-183, a subagent of the dispatched session (source-reading half of the research).
- **Held at:** `~/kg-archive/inbox/dispatcher_architecture_2026-12-07/` (`MANIFEST.tsv`, `README.md`).
- **Fetch tool:** `python docs/evidence/sel178/tools/fetch_sources.py <dest> name=url ...`, only to the task's
  allowlisted hosts (abseil.io, martinfowler.com, alistair.cockburn.us, testing.googleblog.com,
  static.googleusercontent.com, dl.acm.org, doi.org, arxiv.org, par.nsf.gov).
- **Text extraction:** HTML by stdlib `html.parser`; PDF by `pdftotext -layout` (poppler). Text went to
  `/tmp/sel183/sources_text/` and is not kept.
- **Quoting rule:** every quote below was read in the extracted text. Locations are section headings (HTML) or page
  and section (PDF). Lines marked **Inference** are this reader's, not the source's.

The design under test, as handed to the reader: (1) Records, plain data. (2) Rules, pure functions from records to
decisions, no git/file/DB/process/clock, time passed in, one module per pass stage. (3) Ports, narrow interfaces
(repo, event store, graph, sessions, files, clock), each with a real adapter and an in-memory stand-in. (4) The pass,
a thin shell: read via ports, call rules, apply decisions via ports. (5) CLI, parse and print only. Tests by layer:
rule tests in process; a few adapter tests against the real thing; one or two whole-pass tests per stage. Migration
one seam at a time, never a rewrite.

## §1 What is held

| file | URL | sha256 |
|---|---|---|
| cockburn2005_hexagonal_architecture.html | https://alistair.cockburn.us/hexagonal-architecture/ | 8632333bb6587cc753faa0e5dc9342cd8bbb779767c78315f7c9e7dc8584800a |
| fowler_test_pyramid_bliki.html | https://martinfowler.com/bliki/TestPyramid.html | c4f5a5b2a56dd294f216067ef924876cc187d79b1cd7186e19bee817e9ee712c |
| vocke_practical_test_pyramid.html | https://martinfowler.com/articles/practical-test-pyramid.html | 5b3a505139d6f48afaa9b90755e0c074d9985b99d8029bf7359f04f735c0359d |
| fowler_strangler_fig.html | https://martinfowler.com/bliki/StranglerFigApplication.html | ac274ebe2a36e7553e9f1923e7fbfbc3ff52504c542eec5353127ffba335989e |
| fowler_legacy_seam.html | https://martinfowler.com/bliki/LegacySeam.html | 9c35d6a8baab7d4a787973444619c2e6fa67e6dff9300bc3ba771ac675937df1 |
| fowler_humble_object.html | https://martinfowler.com/bliki/HumbleObject.html | cc8bcc11e3b228a0511c57cc53eaebf1d82a7396dea9e0636cdd743ce90f3f0c |
| fowler_test_double.html | https://martinfowler.com/bliki/TestDouble.html | df386df096b661a2f070becacf3d513c7bed4045a6d515be91bd2c3d83eb96a2 |
| fowler_mocks_arent_stubs.html | https://martinfowler.com/articles/mocksArentStubs.html | 31bc575b3b166146d899fb0e8a7d6932f704e6688e4541db7201140097fef524 |
| fowler_unit_test.html | https://martinfowler.com/bliki/UnitTest.html | c59832695164ea62807c3ccb0a3ccf5a156fb08e0125948ebfdc1fe0821dfdbf |
| swe_google_ch11_testing_overview.html | https://abseil.io/resources/swe-book/html/ch11.html | 151258d4b1650b36bcdc683530e9c6cc4fbad94886f54c361c0513bc0c33807d |
| swe_google_ch12_unit_testing.html | https://abseil.io/resources/swe-book/html/ch12.html | 94a8202a7b95a8940d95f184bf8b3859e20f374567ed4c6e784a33a7edc43db0 |
| swe_google_ch13_test_doubles.html | https://abseil.io/resources/swe-book/html/ch13.html | d24626b372453297cc9c7c6054c0be02b67835b15c41070f460576b30fc727e4 |
| swe_google_ch14_larger_testing.html | https://abseil.io/resources/swe-book/html/ch14.html | 9621f354b2a9bab32dbc43683e787c0d656229586c44d2668720cd23cc723561 |
| google_testing_blog_2010_test_sizes.html | https://testing.googleblog.com/2010/12/test-sizes.html | a8b7952c1d5f119026197a24700fbde7a804a0f458e250b89b956a43b380ffb1 |
| memon2017_static.pdf | https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/45861.pdf | bf607da9f2ab190ade064620cc6fe68a04a11f97f90d342944c39d34155da48f |
| shi2019_issre_rts_ci.pdf | https://par.nsf.gov/servlets/purl/10175678 | a1f03b1b948488f30d447f7455f7065201b6075c199babede9da83c74a0f1f89 |
| wang2021_pynose_python_test_smells.pdf | https://arxiv.org/pdf/2108.04639 | 259724ca91c9c118576220e7fe43b47cbea60d763e019ec193d056b033c4abc9 |
| 2023_test_smell_parasitic_energy.pdf | https://arxiv.org/pdf/2310.14548 | a9ad5861680c73885b98f79ff29488f34b72e910c29ea91befc0483ff54ba4d1 |
| 2026_test_smells_across_languages_mapping.pdf | https://arxiv.org/pdf/2611.21613 | 5ce54fca7fa6be9ed691108cb1cf45c8c568d8fc72f95520efe8067f407efc49 |
| par_nsf_search_shi2019.html (search page, not a source) | https://par.nsf.gov/search/term:Understanding%20and%20improving%20regression%20test%20selection%20in%20continuous%20integration | de646903045d5552bec39932bcb479badf6a1ab2ea9912956d9d4890a6cb3b5a |

Notes:
- `memon2017_static.pdf` was re-fetched before the held copy was checked. Its sha256 equals that of
  `factory/corpus/inbox/memon2017googletesting.pdf` (the copy on record per `docs/evidence/sel163/papers.md`), so the
  two are the same bytes.
- The Test Sizes blog post body is in the HTML (the size table is present). A generic HTML-to-text pass dropped it; it
  was read from the `post-body` div. It is not a JS shell.
- Checked first, nothing reusable: `~/kg-archive/inbox/gate_research_2026-12-07/` holds one Perplexity note;
  `~/kg-archive/inbox/test_selection_2026-12-06/` holds test-selection material (Fowler/Hammant TIA, Google 2011 blog,
  Machalica, others), none of the targets here.

**Discarded (read, not kept in the folder, not cited):** arXiv and PAR search-result pages in `/tmp/sel183/searchpages/`
(six queries for slow-test / test-smell / fixture-refactoring / hexagonal-testability / RTS-in-CI papers). arXiv
search for "hexagonal architecture testability" returned only physics/biology papers. No arXiv paper found that
measures suite speed-up from moving tests off a whole-system fixture; the three bonus papers held are the nearest.

### Not held

For the operator to drop into `~/kg-archive/inbox/gate_research_2026-12-07/`:

| source | why not held |
|---|---|
| Parnas 1972, "On the criteria to be used in decomposing systems into modules", CACM 15(12), doi 10.1145/361598.361623 | dl.acm.org/doi/pdf/..., dl.acm.org/doi/..., and doi.org/... all answered HTTP 403 to the fetch tool (bot block / paywall). Nothing read; no claim about it is made below. |
| Meszaros, *xUnit Test Patterns* (2007): Slow Tests smell, General Fixture, Humble Object, Test Double | Book. xunitpatterns.com is not on the allowlist. |
| Feathers, *Working Effectively with Legacy Code* (2004): seams, enabling points | Book. Fowler's *Legacy Seam* (held) quotes its definitions; that is the only text read. |
| Leong, Singh, Papadakis, Le Traon, Micco 2019, "Assessing transition-based test selection algorithms at Google", ICSE-SEIP | No copy found on an allowed host. One guessed static.googleusercontent.com path returned 404. research.google pages are off the allowlist. |
| Bernhardt, "Functional Core, Imperative Shell" (Destroy All Software screencast, 2012) | Off the allowlist (destroyallsoftware.com). Not found on martinfowler.com. |

### Struck

None struck for non-existence. Every allowlisted target that was fetched exists and says roughly what the brief
recalled, with these corrections:
- Fowler's *Humble Object* bliki is a short pointer (2020) to Meszaros; it says "the key source is Gerard Meszaros's
  xUnit Test Patterns book". It is not itself a full treatment.
- The "practical test pyramid" article is by Ham Vocke, hosted on martinfowler.com, not by Fowler.
- No martinfowler.com page on "functional core, imperative shell" was found or fetched.

## §2 Per source

Verdict key: **supports / contradicts / silent / tension** (tension = a stated condition the design must meet or it
contradicts). Elements: Records, Rules, Ports, Pass, CLI, Test placement (TP), Migration (Mig).

### Cockburn 2005, "Hexagonal (Ports & Adapters) Architecture" (HaT Technical Report 2005.02, v0.9)

Prescribes: keep application logic inside, reach every outside thing through a port, one adapter per technology per
port, including an in-memory one for tests.
- Intent: "Allow an application to equally be driven by users, programs, automated test or batch scripts, and to be
  developed and tested in isolation from its eventual run-time devices and databases."
- Nature of the Solution: "Additional adapters for the same port thus include an SQL adapter, a flat file adapter, and
  most importantly, an adapter to a "mock" database, one that sits in memory and doesn't depend on the presence of the
  real database at all."
- Known Uses: "Their shift in design was to architect the system's interfaces by purpose rather than by technology".
- How Many Ports?: "My selection tends to favor a small number, two, three or four ports".

Measured: nothing. Known Uses are anecdotes; two are marked "still in trial use".

| element | verdict | reason |
|---|---|---|
| Records | silent | No data-shape prescription. |
| Rules | silent | Says logic stays inside; does not split inside into pure rules vs. orchestration. |
| Ports | supports, **tension** | Ports with real + in-memory adapters is the pattern itself. **But it names ports by purpose, not technology, and favours 2-4.** The design's six ports (repo, event store, graph, sessions, files, clock) are named by technology. |
| Pass | supports | The application drives secondary ports; adapters do the I/O. |
| CLI | supports | The CLI is a primary adapter (Cockburn's FIT harness, GUI, batch driver play this role). |
| TP | supports, differently | Its test is the whole application driven through the primary port with in-memory secondary adapters (Figure 3 steps 1-2), then real DB in integration (step 3). That is the design's whole-pass test, made fast. It does not prescribe tests below the application boundary. |
| Mig | silent | Builds green-field in stages; no legacy migration. |

**Inference:** "a mock database ... in memory" is Cockburn's term for what SWE at Google calls a fake. The design's
stand-ins are fakes in that sense, not mocks.

### Fowler 2012, "Test Pyramid" (bliki)

Prescribes: many more low-level unit tests than broad-stack tests.
- "Its essential point is that you should have many more low-level UnitTests than high level BroadStackTests running
  through a GUI."
- "In short, tests that run end-to-end through the UI are: brittle, expensive to write, and time consuming to run."
- Note 2: "If my high level tests are fast, reliable, and cheap to modify - then lower-level tests aren't needed."
- "I advise that before fixing a bug exposed by a high level test, you should replicate the bug with a unit test."

Measured: nothing.

| element | verdict | reason |
|---|---|---|
| Records, Rules, Ports, Pass, CLI | silent | About test portfolio, not code structure. |
| TP | supports | Many low-level tests, few broad ones. Note 2 is a condition: if the whole-pass test were fast, lower tests would not be needed. |
| Mig | silent | |

### Vocke 2018, "The Practical Test Pyramid" (martinfowler.com)

Prescribes: tests of different granularity, fewer as they go up; narrow integration tests at every I/O boundary
against the real thing run locally; contract tests against doubles and the real implementation; push tests down.
- (opening section) "Write lots of small and fast unit tests. Write some more coarse-grained tests and very few
  high-level tests that test your application from end to end. Watch out that you don't end up with a test ice-cream
  cone that will be a nightmare to maintain and takes way too long to run."
- Integration Tests: "Write integration tests for all pieces of code where you either serialize or deserialize data."
  and "you should aim to run your external dependencies locally: spin up a local MySQL database, test against a local
  ext4 filesystem."
- Avoid Test Duplication: "If a higher-level test spots an error and there's no lower-level test failing, you need to
  write a lower-level test" / "Push your tests as far down the test pyramid as you can" / "If you have tested all
  conditions confidently on a lower-level test, there's no need to keep a higher-level test in your test suite."

Measured: nothing.

| element | verdict | reason |
|---|---|---|
| Records, Rules | silent | |
| Ports | supports | Narrow integration test per boundary = the design's adapter tests against the real thing. Contract tests run "against test doubles as well as the real implementations". |
| Pass, CLI | silent | |
| TP | supports | All three layers, and "push tests as far down ... as you can" is the design's "move the tests down". |
| Mig | silent | |

### Fowler 2024, "Strangler Fig" (bliki)

Prescribes: gradual replacement over a rewrite, through seams.
- "But we've seen this simple-sounding plan go down in flames most of the time."
- "This will involve identifying seams that we can insert into the system to allow it to be split".
- "people often balk at the necessity of building transitional architecture ... the reduced risk and earlier value
  from the gradual approach outweigh its costs."

Measured: nothing ("most of the time" is experience, no counts).

| element | verdict | reason |
|---|---|---|
| Records, Rules, Ports, Pass, CLI, TP | silent | |
| Mig | supports | Gradual, seam by seam, no wholesale replacement. It names transitional code as an expected cost. |

### Fowler 2024, "Legacy Seam" (bliki), quoting Feathers

Prescribes: create seams to break dependencies for testing, then use them to move behaviour.
- "His definition: "a seam is a place where you can alter behavior in your program without editing in that place"."
- "Each seam comes with an enabling point: "a place where you can make the decision to use one behavior or another"
  [WELC]."
- "Effective legacy displacement is founded on introducing seams into the legacy system, and using them to gradually
  move behavior into a more modern environment."

Measured: nothing.

| element | verdict | reason |
|---|---|---|
| Ports | supports | Its worked example passes the slow external call in as a parameter so a test can stub it; that is a port with a stand-in. |
| Mig | supports | Seam first, then move behaviour, gradually. |
| others | silent | |

### Fowler 2020, "Humble Object" (bliki)

Prescribes: move logic out of the hard-to-test element.
- "move as much as logic as possible out of the hard-to-test element and into other more friendly parts of the code
  base. By making untestable objects humble, we reduce the chances that they harbor evil bugs."
- "Even those that do often make it difficult, with complex setup, special frameworks, and slow-running tests."

Measured: nothing.

| element | verdict | reason |
|---|---|---|
| Rules | supports | Logic leaves the hard-to-test element. |
| Pass, CLI | supports | The pass and CLI are the humble parts. **Inference:** the design applies Humble Object to the pass and CLI, and Ports to the I/O. |
| others | silent | |

### Fowler 2006, "Test Double" (bliki) and Fowler 2007, "Mocks Aren't Stubs"

Prescribes vocabulary (Meszaros): dummy, fake, stub, spy, mock. Classical style uses real objects unless awkward.
- Test Double: "Fake objects actually have working implementations, but usually take some shortcut which makes them
  not suitable for production (an InMemoryTestDatabase is a good example)."
- Mocks Aren't Stubs, Classical and Mockist Testing: "The classical TDD style is to use real objects if possible and a
  double if it's awkward to use the real thing."

Measured: nothing.

| element | verdict | reason |
|---|---|---|
| Ports | supports | The design's in-memory stand-ins are fakes in this vocabulary. |
| TP | supports | Classical style: double only where the real thing is awkward. git + Neo4j + child processes at ~6 s/test is awkward. |
| others | silent | |

### Fowler 2014, "Unit Test" (bliki)

- "Indeed some classicist xunit testers also argue that any collaboration with external resources, such as a database
  or filesystem, should use doubles. Partly this is due to non-determinism risk, partly due to speed. While I think
  this is a useful guideline, I don't treat using doubles for external resources as an absolute rule. If talking to
  the resource is stable and fast enough for you then there's no reason not to do it in your unit tests."

Measured: nothing (quotes other people's suite-time preferences, e.g. "a compile suite of around 300ms").

| element | verdict | reason |
|---|---|---|
| Ports | supports, conditional | Doubles for external resources are justified by speed or non-determinism. The measured 6 s/test meets that condition. |
| TP | supports | Fast unit tests run constantly; slow tests go later in a deployment pipeline. |
| others | silent | |

### Winters, Manshreck, Wright (eds.) 2020, *Software Engineering at Google*, ch. 11 "Testing Overview"

Prescribes: classify tests by **size** (resources) and **scope** (code verified), separately; write the smallest test
possible; aim for about 80/15/5 unit/integration/e2e by count; avoid ice cream cone and hourglass.
- Test Size: "Small tests, regardless of the scope, are almost always faster and more deterministic than tests that
  involve more infrastructure or consume more resources."
- Small tests: "The primary constraint is that small tests must run in a single process." and "small tests aren't
  allowed to sleep, perform I/O operations, or make any other blocking calls."
- Test Scope: "it's possible to write a narrow-scoped test of a single method that must be medium sized."
- Test Scope: "Two antipatterns to be aware of are the "ice cream cone" and the "hourglass"" ... "The hourglass pattern
  occurs when tight coupling makes it difficult to instantiate individual dependencies in isolation."
- The Pitfalls of a Large Test Suite: "Set appropriate performance goals and refactor slow or marginal tests."

Measured: the GWS case: "more than 80% of production pushes contained user-affecting bugs"; after the testing policy,
"Within a year of instituting this policy, the number of emergency pushes dropped by half." The 80/15/5 mix is "a very
rough guideline", not a measurement. No measurement of suite time against architecture.

| element | verdict | reason |
|---|---|---|
| Records | silent | |
| Rules | supports | A pure rule test is a small test: single process, no I/O, no sleep. |
| Ports | supports | Small tests "require the use of test doubles" to replace I/O; footnote 5 allows "a hermetic, in-memory implementation" of a filesystem. |
| Pass, CLI | silent | |
| TP | supports | Smallest possible test per behaviour; few large ones. |
| Mig | silent | |

### *Software Engineering at Google*, ch. 12 "Unit Testing"

Prescribes: test via public APIs; test state, not interactions; prefer real objects when fast and deterministic.
- Pure refactorings: "Tests that need to be changed during a refactoring indicate that either the change is affecting
  the system's behavior and isn't a pure refactoring, or that the tests were not written at an appropriate level of
  abstraction."
- Test via Public APIs: "If a method or class exists only to support one or two other classes (i.e., it is a "helper
  class"), it probably shouldn't be considered its own unit, and its functionality should be tested through those
  classes instead of directly."
- Test State, Not Interactions: "we tend to prefer the use of real objects in favor of mocked objects, as long as the
  real objects are fast and deterministic."

Measured: nothing.

| element | verdict | reason |
|---|---|---|
| Rules | **tension (possible contradiction)** | **If a rule module exists only to serve its pass stage, ch. 12 calls it a helper and says test it through the stage, not directly.** The design is consistent with ch. 12 only if each stage's rule module is declared the stage's public API (its own unit, per ch. 12's "Units can be as small as an individual function or as broad as a set of several related packages/modules"), and rule tests assert on returned decisions (state), not on port calls. |
| Ports | supports, conditional | Real objects preferred only when "fast and deterministic"; git + Neo4j + processes are not. Stand-ins should be checked by state, not by recorded calls. |
| TP | supports | |
| Mig | tension | Moving scaffold tests down changes tests during a refactoring. ch. 12 reads that as tests at the wrong level of abstraction. **Inference:** that agrees with the design's cause statement; it also means the new rule-level tests must sit on an API meant to be stable, or the next refactor repeats the churn. |
| Records, Pass, CLI | silent | |

### *Software Engineering at Google*, ch. 13 "Test Doubles"

Prescribes: seams via dependency injection; first choice real implementations; if not feasible, a fake; fakes owned
by the owner of the real thing, placed at the root, and tested by contract tests against both.
- Seams: "Dependency injection is a common technique for introducing seams."
- Real Implementations: "our first choice for tests is to use the real implementations of the system under test's
  dependencies".
- Execution time: "one second extra per test case may be reasonable if there are five test cases, but not if there are
  500".
- When Should Fakes Be Written?: "a fake should typically be created only at the root of the code that isn't feasible
  for use in tests. For example, if a database can't be used in tests, a fake should exist for the database API itself
  rather than for each class that calls the database API."
- Fakes Should Be Tested: "A fake must have its own tests to ensure that it conforms to the API of its corresponding
  real implementation." ... "running those tests against both the real implementation and the fake (these are known
  as contract tests)."

Measured: nothing.

| element | verdict | reason |
|---|---|---|
| Ports | supports, **with an addition** | Fakes at the root (one per port, not per caller) matches the design. **The design says adapters get "a few tests against the real thing"; ch. 13 requires the same contract tests to run against the in-memory stand-in too.** Without that, stand-ins drift. |
| Rules | silent | |
| TP | supports, conditional | Real first; fake when real is slow. 6 s/test across hundreds of tests is the "not if there are 500" case. |
| Records, Pass, CLI, Mig | silent | |

### *Software Engineering at Google*, ch. 14 "Larger Testing"

Prescribes: keep some larger tests for fidelity; unit tests miss unfaithful doubles and configuration; make the SUT
smaller.
- Unfaithful doubles: "when those dependencies are replaced, it becomes possible that the replacement and the doubled
  thing do not agree." ... "if teams provide fakes for their own services, this concern is mostly alleviated."
- Configuration issues: "Unit tests alone cannot verify this compatibility."
- "Even for integration tests, smaller is better—a handful of large tests is preferable to an enormous one."

Measured: "At Google, configuration changes are the number one reason for our major outages." (stated, no data shown).

| element | verdict | reason |
|---|---|---|
| Pass | supports | Whole-pass tests against real adapters stay, to catch double/real disagreement and wiring. |
| CLI | supports | Configuration and launch wiring need a larger test; a parse/print-only CLI keeps that test small in number. |
| TP | supports | "a handful of large tests" = one or two whole-pass tests per stage. |
| Records, Rules, Ports, Mig | silent | |

### Stewart 2010, "Test Sizes" (Google Testing Blog)

- Size table: Small = no network, no database, no file system, no external systems, no multiple threads, no sleep;
  "Time limit (seconds) | 60 | 300 | 900+".
- "A Small test equates neatly to a unit test, a Large test to an end-to-end or system test and a Medium test to tests
  that ensure that two tiers in an application can communicate properly".
- "tests can be run in any order (they frequently are!) which in turn means that tests need high isolation".

Measured: nothing.

| element | verdict | reason |
|---|---|---|
| Rules | supports | Pure rule tests meet every Small column. |
| TP | supports | The scaffold tests (git, DB, files, child processes) are Medium by this table. |
| others | silent | |

### Memon et al. 2017, "Taming Google-Scale Continuous Testing" (held copy, same bytes as factory corpus)

Prescribes: skip test targets unlikely to fail; uses change-to-test dependency distance (MinDist) and history.
- Introduction: "of the 5.5 Million affected tests that we analyzed for a time period, only 63K ever failed."
- Section on MinDist: "gave us confidence that we need not execute test targets beyond MinDist = 10."

Measured: yes, on TAP data (affected vs. failed targets, MinDist distributions, simulated savings). Nothing on code
structure or test layering.

| element | verdict | reason |
|---|---|---|
| all seven | silent | Test selection, not architecture. **Inference:** pure rule modules with narrow imports shrink the set of tests a change reaches, which is what selection by dependency distance exploits. Not stated by the paper. |

### Shi, Zhao, Marinov 2019, "Understanding and Improving Regression Test Selection in Continuous Integration" (ISSRE)

- Abstract: "Industry has adopted module-level RTS for their CI environment, while researchers have proposed
  class-level RTS." and "the percentage of time for a full build using RTS (76.0%) is not as low as found in previous
  work, due to the extra overhead in a cloud-based CI environment."
- Abstract: "although we find that RTS techniques can miss to select failed tests, these test failures are almost all
  flaky test failures."

Measured: yes, RTS on real Travis builds (time ratio 76.0%; 38 of 39 missed failures flaky). Nothing on architecture.

| element | verdict | reason |
|---|---|---|
| all seven | silent | **Inference:** selection granularity is bounded by module granularity; one module per pass stage gives module-level RTS more to skip. Not stated by the paper. |

### Bonus: Wang et al. 2021, "PyNose: A Test Smell Detector For Python" (arXiv 2108.04639)

- Section on smells: "General Fixture occurs when a test suite fixture is too general and some test cases only access
  a part of it."

Measured: smell prevalence in Python projects. Not suite time. Silent on all design elements; used only for §3.

### Bonus: Misu et al., "Test Smell: A Parasitic Energy Consumer in Software Testing" (arXiv 2310.14548 v2, 2025)

- Abstract: "refactored test cases tend to consume less energy than their smelly counterparts". Their Figure 1 example is
  a General Fixture: a `setUp()` that "may not be directly relevant to the executed test case ... However, the setUp()
  is invoked before every" test.

Measured: energy of smelly vs. refactored tests in 12 Apache projects (Java). The refactorings measured were mainly
Assertion Roulette and Magic Number Test, not fixture removal. Silent on all design elements. Nearest held measurement
that refactoring test smells reduces run cost; not a measurement of this design.

### Bonus: Silva et al. 2026, "Exploring Test Smells Across Programming Languages: A Systematic Mapping Study" (arXiv 2611.21613)

- Highlights: "Most critical smells: Sleepy Test, Ignored Tests, Resource Optimism, Mystery Guest."
- Refactoring table lists for General Fixture: "Creating a minimal fixture", "Extract method", "Remove fixture".

Measured: counts of studies. Silent on all design elements.

## §3 The anti-pattern's name

Held sources give three names. Each fits part of the seldon case; none fits all of it.

1. **Narrow scope at medium size** (SWE at Google ch. 11, Test Scope). Not a named smell, but the exact description:
   "it's possible to write a narrow-scoped test of a single method that must be medium sized." The scaffold tests check
   one rule (narrow scope) by building git repos, a Neo4j DB and child processes (medium size by the Test Sizes table).
   **This is the closest held description.**
2. **General Fixture** (PyNose, after van Deursen and Meszaros): "General Fixture occurs when a test suite fixture is
   too general and some test cases only access a part of it." `tests/dispatch_scaffold.py` builds the whole machine for
   tests that read one header line. **Inference:** this names the fixture half of the cause.
3. **Hourglass / ice cream cone** (SWE at Google ch. 11; Fowler *Test Pyramid*; Vocke):
   - ch. 11: "With the ice cream cone, engineers write many end-to-end tests but few integration or unit tests. Such
     suites tend to be slow, unreliable, and difficult to work with. This pattern often appears in projects that start
     as prototypes and are quickly rushed to production, never stopping to address testing debt."
   - ch. 11: "The hourglass pattern occurs when tight coupling makes it difficult to instantiate individual
     dependencies in isolation."
   - Fowler: "But this kind of approach quickly runs into trouble, becoming an ice-cream cone."
   **Inference:** by count seldon is not a cone (28% scaffold tests, 72% plain). By seconds it is cone-shaped (~78% of
   test-seconds). ch. 11's percentages are "by test case count", so the cone name fits the time profile only.
   The hourglass's stated cause, "tight coupling makes it difficult to instantiate individual dependencies in
   isolation", matches the design's cause statement ("no cheap entry point existed").

Meszaros's **Slow Tests** smell and his **Humble Object** pattern are the canonical names but the book is not held;
Fowler's *Humble Object* names the remedy, not the smell. **No held source names the copying mechanism** ("each new
rule tested by copying the nearest test"). That part of the cause is the design's own observation.

## §4 Summary: source × element

S = supports, C = contradicts, T = tension (condition to meet), – = silent.

| source | Records | Rules | Ports | Pass | CLI | Test placement | Migration |
|---|---|---|---|---|---|---|---|
| Cockburn 2005 hexagonal | – | – | S, **T** (by purpose, 2-4 ports) | S | S | S (whole app on in-memory adapters) | – |
| Fowler Test Pyramid | – | – | – | – | – | S | – |
| Vocke Practical Test Pyramid | – | – | S | – | – | S (push down) | – |
| Fowler Strangler Fig | – | – | – | – | – | – | S |
| Fowler Legacy Seam (Feathers) | – | – | S | – | – | – | S |
| Fowler Humble Object | – | S | – | S | S | – | – |
| Fowler Test Double / Mocks Aren't Stubs | – | – | S | – | – | S | – |
| Fowler Unit Test | – | – | S (conditional on speed) | – | – | S | – |
| SWE Google ch. 11 | – | S | S | – | – | S | – |
| SWE Google ch. 12 | – | **T** (helper vs unit) | S (conditional) | – | – | S | T |
| SWE Google ch. 13 | – | – | S, **T** (contract tests on fakes) | – | – | S | – |
| SWE Google ch. 14 | – | – | – | S | S | S | – |
| Stewart 2010 Test Sizes | – | S | – | – | – | S | – |
| Memon 2017 | – | – | – | – | – | – | – |
| Shi 2019 | – | – | – | – | – | – | – |
| PyNose / energy / mapping (bonus) | – | – | – | – | – | – | – |

No held source contradicts the design outright. Three tensions are conditions the design must state:
1. **Cockburn:** ports by purpose, few of them. Six technology-named ports is outside his stated preference (he adds
   "It doesn't appear that there is any particular damage in choosing the "wrong" number of ports").
2. **SWE ch. 12:** rule modules must be units with a stable public API, tested by returned decisions, or they are
   helpers that should be tested through the stage.
3. **SWE ch. 13:** each in-memory stand-in runs the same contract tests as its real adapter.

None of the held sources measured suite time before and after a ports/rules refactor. Memon and Shi measured test
selection; the energy paper measured smell refactoring on energy. The design's speed-up remains to be measured here.
