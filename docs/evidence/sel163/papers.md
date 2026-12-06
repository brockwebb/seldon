# SEL-169: what the held copies say (the reading report)

Read 2026-12-06 by a subagent of the SEL-169 session (model: Sonnet), from the held PDFs in
`factory/corpus/inbox/<id>.pdf`, text extracted to `/tmp/sel169/papers/` (not kept). It was told to quote only text it
read, and to mark its own inferences. Page numbers are PDF page indexes unless marked "printed". This is its report,
lightly cut. Every quote the design note uses comes from here. The lines under "Inference" are the subagent's.

## pyrts2026names
- **Paper:** "Names Are All You Need: Effective and Safe Regression Test Selection for Python." Wang, Pradel, Liu.
  2026. arXiv:2605.25356 [cs.SE]; an ACM preprint with no venue yet.
- **(a) Granularity.** "NameRTS models a Python program as a bipartite graph of code element nodes (e.g., classes,
  functions, global variables) and name nodes ... a test is selected if any modified code element is reachable from
  the names used in that test." (p.1). Partly dynamic: "Accessed Names ... the set of names it accesses at runtime,
  including those obtained indirectly (e.g., via reflection)." (p.6)
- **(a) Why not file level on Python.** "when a submodule is imported ... the Python interpreter implicitly imports and
  executes the __init__.py files of all parent packages" (p.2). "a single test file imports 83.27% of source files, and
  80.92% of source files are imported by every test file." (p.15)
- **(a) Why not coverage-based.** "Because eager importing executes substantial global code during test
  initialization, many tests exhibit broad coverage even without semantic dependence. As a result, changes to the
  global code force the re-execution of most tests." (p.2)
- **(a) File-level baseline (EkstaP).** "7.42% test reduction and 3.10% time reduction. For 3 of the 10 projects,
  EkstaP cannot skip any test." (p.15)
- **(b) What forces everything.** A change to a function executed at import time of a shared module: "NameRTS
  eventually selects all tests." (p.14). Names accessed during import are recorded under a shared key "*" and "treated
  as reachable to all test files." (p.10). Widest names are marked "critical" and are followed only if the test
  invoked them in a prior run: "negligible impact on safety in practice." (p.2)
- **(c) Full runs.** "a one-time initialization run is required. This run ... executes the full test suite" (p.6).
  "Commits that only touch test files or non-Python files are filtered out" (Sec. 4.1). The paper does not say how
  often a full run recurs.
- **(d) Misses.** Safe on "99.6% of all commits, i.e., it is unsafe for only two commits." (p.14). One: "shared state
  left in the global astroid.MANAGER cache by an earlier test ... This test interference occurs only because our
  isolator cannot be applied to pylint." (p.14). Two: "NameRTS does not analyze library code, the callback cannot be
  inferred." (p.14). "NameRTS does not model fully dynamic code execution mechanisms such as eval and exec." (p.18).
  Isolation: "each test file runs in a separate process" (p.13). The word "subprocess" does not occur in the text.
- **(e) Cost and savings.** "skips 69.90% of test files ... reduces end-to-end testing time by 45.59%" (p.1).
  Overhead "10.04% ... 2.38% initialization overhead, 3.22% selection overhead, and 4.45% runtime overhead." (p.16).
  "Enabling NameRTS pays off after five commits" (p.16). Static file-level BabelRTS is "safe for 76.6% of commits."
  (p.1)

## gligoric2015phd (Ekstazi)
- **Paper:** "Regression Test Selection: Theory and Practice." Milos Gligoric. PhD dissertation, University of Illinois
  at Urbana-Champaign, 2015.
- **(a)** "Ekstazi computes for each test entity ... what files it depends on; the files can be either executable code
  (e.g., .class files in Java) or external resources (e.g., configuration files). A test need not be rerun in the new
  revision if none of its dependent files changed." (p.20). Default class granularity with a "smart checksum".
- **(b)** "Ekstazi treats an entire database as one file: if any record in the database changes, then every test that
  accesses anything in the database will be selected to be rerun." (p.106, Sec. 5.4)
- **(d)** "Ekstazi is unsafe if tests execute unmanaged code or access network. In other words, Ekstazi does not
  collect dependencies outside of a JVM process. Ekstazi with method selection granularity is also unsafe when there
  are enforced test-order dependencies." (printed p.~42, Sec. 3.2.4). It "collects dependencies for a single run".
  Safety: RTS "is safe if it guarantees that selected tests exclude only tests whose behavior cannot be affected by the
  changes." (p.~2)
- **(c)** "TAP performs RTS only across projects ... TAP provides no benefit within a project." (p.15)
- **(e)** "Considering only the projects with long-running test suites, Ekstazi reduces the AEC time to 46% of
  RetestAll" (p.65). "Ekstazi appears useful for projects whose test suites take over a minute: Ekstazi on average
  roughly halves their testing time." (p.65)

## memon2017googletesting (TAP)
- **Paper:** "Taming Google-Scale Continuous Testing." Memon, Gao, Nguyen, Dhanda, Nickell, Siemborski, Micco. 2017.
  Venue not in the extracted text (ICSE-SEIP is the subagent's inference).
- **(a)** "TAP uses ... rules to create a reverse dependency structure that eventually outputs all test targets that
  directly or indirectly depend on the modified files; these are called AFFECTED test targets." (p.3). "Because our
  level of granularity is at the file level, and we use reverse dependencies ..." (p.9)
- **(c)** "TAP postpones running test targets until it determines a time to cut a milestone ... All affected test
  targets that remained unexecuted since the previous milestone are run together." (p.3). "A milestone is typically
  cut every 45 minutes during peak development time." (p.1)
- **(d)/(e)** "We could not run a code instrumenter at each milestone on the massive codebase and collect code coverage
  numbers because this would impose too large an overhead to be practical." (p.2). 1.23% of test executions found a
  breakage (p.1).

## elbaum2014cirts
- **Paper:** "Techniques for Improving Regression Testing in Continuous Integration Development Environments."
  Elbaum, Rothermel, Penix. FSE 2014.
- `SelectPRETests` "selects ... all test suites that (1) have been observed to fail within window Wf, (2) have not been
  executed within window We, or (3) are new." (p.5). Post-submit: "The dependence analysis relied on in this step is
  coarse, and the dependencies calculated often form an over-approximation" (p.3). Selection can "shift the execution
  of failing test suites from pre-submit testing to postsubmit testing ... can cause delays in failure finding." (p.5)

## legunsen2016staticrts
- **Paper:** "An Extensive Study of Static Regression Test Selection in Modern Software Evolution." Legunsen, Hariri,
  Shi, Lu, Zhang, Marinov. FSE 2016.
- "the class-level static RTS technique is comparable to Ekstazi, with similar performance benefits, but at the risk of
  being unsafe sometimes. In contrast, the method-level static RTS technique performs rather poorly." (p.1).
  Unsafe in 0.2% and 10.6% of revisions; "the safety issues are usually due to reflection and library exclusion"
  (p.7). Selected: Ekstazi 20.6%, ClassSRTS 29.4%, MethSRTS 43.8% (p.5).

## yoo2010rtsurvey
- **Paper:** "Regression Testing Minimisation, Selection and Prioritisation: A Survey." Yoo and Harman. The held copy is
  an early draft (header "2007; 00:1–7").
- "Definition 2. Test Case Selection Problem. Given: The program, P, the modified version of P, P′, and a test suite,
  T. Problem: Find a subset of T, T′, with which to test P′." (p.4). "if there exists a modification-traversing test
  case in the test suite, it will definitely be selected." (p.15). "Controlled-Regression-Testing Assumption: ... all
  factors that might influence the output of P′, except for the code in P′, are kept constant" (p.14). "as intervals
  between tests grow, changes are accumulated and RTS techniques tend to select more and more test cases." (p.35)

## Secondary
- **ananthanarayanan2019green** ("Keeping Master Green at Scale", EuroSys 2019): pre-submit testing "solely focuses on
  individual changes, and does not consider concurrent changes".
- **zhang2014testindependence** (ISSTA 2014): "If the suite contains an order-dependent test, then prioritization or
  selection can introduce test failures, which violates the design requirement." (p.1)
- **bell2015electrictest** (ESEC/FSE 2015): "Without knowledge of which tests are dependent on others, we cannot safely
  parallelize the execution of the tests, nor can we perform incremental testing." (p.1)
- **lam2015testscollide**: "For test selection, our enhanced algorithm increased the size of the selected subset by 2%
  or less for all 31 results." (p.2)
- **gyori2015pollution** (ISSTA 2015): "PolDet reported 324 tests (out of 6105 tests) as potential polluting tests"
  (p.2).
- **luo2014flakytests** (FSE 2014): "73K out of 1.6M (4.56%) test failures were caused by flaky tests" (p.1).
- **juloori2025ci** and **kim2025scaling**: no test-selection content (the second is about LLM agent systems).
