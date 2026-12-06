# SEL-157 evidence: what published work says, from copies held on this machine

Made 2026-12-06 for the after-action study's published-work section. Nothing was fetched: no web search, no web
fetch, no download. Every statement in Section A was read from the file at the path given.

## How this was made

- **Library queries.** 154 `library.py find` queries (three lists) were run from factory's directory through a
  read-only wrapper. Every query and its raw output is in `library_find.txt` beside this file. `want` was never run.
- **What `find` can and cannot see.** `find` matches a contiguous phrase inside a held *title*. Authors are not
  searched. A zero for "Shewhart" or "Goldratt The Goal" is a zero for that title phrase only, so shorter title
  phrases were asked too, and the union catalog file was grepped once for the author names (recorded in
  `library_find.txt`).
- **How files were read.** PDFs marked "pages read" were read as page images with the Read tool. PDFs marked
  "text read" were read with `pdftotext` to standard output, page-limited, nothing written. HTML was read by
  stripping tags and printing the blocks that matched a search pattern, so an HTML location is a section heading,
  not a page.
- **Quotes** are verbatim and under 30 words. Where OCR damaged a word the note says so.
- **Bibliographic lines** give only what the held copy or the catalog row shows. A detail supplied from memory is
  marked *requires verification*.
- **Work numbers** (A1 to A41) are labels, grouped by problem and not in sequence. There is no A28. A21 appears
  twice, once under scheduling and once under stopping the line.
- **Problem keys** used below:
  - (i) whole suite for every small change, versus selecting tests by what changed;
  - (ii) batching changes; a submit or merge queue that keeps main green;
  - (iii) flaky tests: prevalence, causes, what to do;
  - (iv) scheduling and queues: priority, what goes first, WIP limits, priority inversion;
  - (v) stopping the line on a defect (jidoka, andon); bottlenecks;
  - (vi) measuring a software process over time; provenance; cause analysis.

## Three findings that change the brief's premises

1. **Shewhart is held.** Both *Economic Control of Quality of Manufactured Product* (1931) and *Statistical Method
   from the Viewpoint of Quality Control* (1939) are held in factory-kg as OCR text (A29, A30). The title query
   "Shewhart" returns zero only because the name is not in either title.
2. **W3C PROV is held.** PROV-DM and PROV-O are held in ai-readiness-kg, squiddy and seldon-biblio (A31, A32).
3. **Five named works are held but in no graph.** Machalica 2019, Herzig 2015, Gruber 2021, Parry 2022 and the
   matklad post sit in `/Users/brock/kg-archive/inbox/unmatched/`. `REASONS.txt` there says no graph's manifest or
   candidate list matched them, and the Library returns zero for each title. They were read from the inbox path.

Nothing held states a recommendation to **quarantine** flaky tests, and nothing held treats **priority inversion**.
Both are in Section B and Section D.

---

## Section A. Held and read

### Test selection, batching and merge queues (i, ii)

**A1. Machalica, M., Samylkin, A., Porth, M., Chandra, S. "Predictive Test Selection." arXiv:1810.05286v2 [cs.SE],
29 May 2019 (Facebook, Inc.).** Conference venue: *requires verification*.
- Held: `/Users/brock/kg-archive/inbox/unmatched/arxiv_1810.05286_machalica_2019_predictive_test_selection.pdf`.
  In no graph (REASONS.txt). Pages 1–2 read; pages 6, 7, 9 text read.
- (i) p. 1, abstract: "make it infeasible to run all potentially-impacted tests on each change".
- (i) p. 1, abstract: "reduces the total infrastructure cost of testing code changes by a factor of two".
  Same sentence: "over 95% of individual test failures and over 99.9% of faulty changes are still reported back to
  developers".
- (i) p. 1, §I, on selecting by build dependencies: "This is despite a vast majority of code changes touching only a
  few files and altering low-hundreds in lines of code."
- (iii) p. 6, §V: "we do not believe eradicating test flakiness entirely is economically viable. Thus it is a
  responsibility of the continuous integration system to operate well in presence of flakiness".
- (iii, i) p. 7, §V: "We thus can expect the fraction of failures identified as flaky to increase significantly if
  all tests are run on each code change".
- (iii) p. 7, §V, the retry rule: "t ∈ FlakedTests(d) if and only if there was both failed and successful attempt".

**A2. Herzig, K., Greiler, M., Czerwonka, J., Murphy, B. "The Art of Testing Less without Sacrificing Quality."
Microsoft Research and Microsoft Corporation.** Venue and year (ICSE 2015, per the file name) are not printed on
the pages read: *requires verification*.
- Held: `/Users/brock/kg-archive/inbox/unmatched/herzig_2015_art_of_testing_less_icse.pdf`. In no graph.
  Pages 1–2 read; pages 3, 8, 10 text read.
- (i) p. 1, abstract: "dynamically skips tests when the expected cost of running the test exceeds the expected cost
  of removing it".
- (i) p. 1, abstract: "resulting in a reduction of 50% of test executions, saving millions of dollars per year,
  while maintaining product quality".
- (i) p. 1, §I, the safeguard: "We designed THEO to ensure that all tests will execute on all code changes at least
  once before shipping the software product."
- (iii) p. 3, §IV: "We call test failures due to test reliability issues false alarms."
- (iii) p. 2, §II: "Most test failures require human effort to inspect and to fix the underlying issue."

**A3. Memon, A., Gao, Z., Nguyen, B., Dhanda, S., Nickell, E., Siemborski, R., Micco, J. "Taming Google-Scale
Continuous Testing." 2017 IEEE/ACM 39th International Conference on Software Engineering: Software Engineering in
Practice Track, pp. 233 ff. DOI 10.1109/ICSE-SEIP.2017.16.**
- Held: `/Users/brock/kg-archive/inbox/routed/memon_2017_taming_google_scale_continuous_testing_icse_seip.pdf`
  (read, pp. 233–234). Also `factory/factory_kg:memon2017googletesting`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/memon2017googletesting.pdf` (a different byte size; not compared).
  `squiddy/library:memon2017tap` is metadata_only.
- (i) p. 233: "it is not cost effective to test each code commit individually".
- (ii) p. 233: "TAPs milestone strategy is to bundle a number of consecutive code commits together, and run (or
  cut) a milestone as frequently as possible given the available compute resources".
- (ii) p. 233, the cost of batching: "we have observed unacceptably large delays of up to 9 hours".
- (i) p. 234: "only 63K ever failed; the rest never failed even once" (of 5.5 million affected tests).
- (i) p. 234: "test targets that are more than a distance of 10 (in terms of number of dependency edges) from the
  changed code hardly ever break".
- (iii) p. 234: "A flaky test may, for example, FAIL because a resource is unavailable/unresponsive at the time of
  its execution." Also: "it is impossible to weed out all flaky tests".
- (iii) p. 234, on rerun-failed-first heuristics: "we would end up mostly re-running flaky tests".

**A4. Ananthanarayanan, S., Ardekani, M. S., Haenikel, D., Varadarajan, B., Soriano, S., Patel, D.,
Adl-Tabatabai, A.-R. "Keeping Master Green at Scale." EuroSys '19, March 25–28, 2019, Dresden, Germany. 15 pages.
DOI 10.1145/3302424.3303970.**
- Held: `/Users/brock/kg-archive/inbox/routed/ananthanarayanan_2019_keeping_master_green_at_scale_eurosys.pdf`
  (pages 1–3 read; page 14 text read). Also `factory/factory_kg:ananthanarayanan2019green`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/ananthanarayanan2019green.pdf` (same byte size).
- (ii) p. 1, abstract: "It guarantees an always green master branch at scale: all build steps (e.g., compilation,
  unit tests, UI tests) successfully execute for every commit point."
- (ii) p. 3, §2.1: "pre-submit tests cannot detect these real conflicts, and they can only be captured
  post-submit". Same page: "there is a 5% chance of a real conflict. This number grows to 40% with only 16".
- (ii) p. 3, §2.2, the single queue: "where each change takes 30 minutes to pass all build steps, the turnaround
  time of the last enqueued change will be over 20 days".
- (ii) p. 3, §2.2, batching: "This leads to batches getting divided and retried frequently. Therefore, SLAs cannot
  be guaranteed".
- (iv) p. 14, §10 "Change Reordering": "small changes that are submitted to the system after a large change with
  long turnaround time".  They "need to wait for the large change to commit/abort".
- (iv) p. 14, §10: "we plan to reorder non-independent changes in order to improve throughput, and provide a better
  balance between starvation and fairness".

**A5. Juloori, D., Lin, Z., Williams, M., Shin, E., Mahajan, S. "CI at Scale: Lean, Green, and Fast."
arXiv:2501.03440v2 [cs.SE], 19 May 2025 (Uber Technologies).**
- Held: `/Users/brock/kg-archive/inbox/routed/arxiv_2501.03440_ci_at_scale_lean_green_fast_uber.pdf` (pages 1–2
  read). Also `factory/factory_kg:juloori2025ci`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/juloori2025ci.pdf` (same byte size).
- (iv) p. 1, §I: "changes with shorter build times that arrive after a large, time-consuming change must wait for
  the larger change to either commit or reject before proceeding".
- (iv) p. 1, abstract: "we expedite the landing of smaller changes blocked by conflicting larger time-consuming
  changes".
- (ii) p. 1, abstract: "a reduction in Continuous Integration (CI) resource usage by approximately 53%, CPU usage
  by 44%, and P95 waiting times by 37%".
- (ii) p. 2, §II.B: "When earlier changes in the queue fail, subsequent changes must be retested without the failed
  ones, which causes delays, especially when the failure rate is high."
- (ii) p. 1, §I: "A mainline is considered green if all build steps—compilation, unit tests, and UI tests—are
  successfully executed for every commit point in the repository history."
- (vi) p. 2, §II.A, **secondhand** (its reference [12], not identified and not held): "deploy code 46 times more
  frequently, have 440 times faster commit-to-deploy times, and recover from downtime 170 times faster".

**A10. Yoo, S., Harman, M. "Regression Testing Minimisation, Selection and Prioritisation: A Survey."** The held
copy is a preprint headed "Softw. Test. Verif. Reliab. 2007; 00:1–7", "Received 23 September 2007". Journal volume,
issue, pages and the 2012 date in the file name: *requires verification*.
- Held: `/Users/brock/kg-archive/inbox/routed/yoo_harman_2012_regression_testing_survey_stvr.pdf` (pages 1–2 read).
  Also `factory/factory_kg:yoo2010rtsurvey`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/yoo2010rtsurvey.pdf` (same byte size).
- (i) p. 1, Summary: "Test suites tend to grow in size as software evolve, often making it too costly to execute
  entire test suites."
- (i) p. 2, §1: "simply execute all the existing test cases in the test suite; this is called a retest-all
  approach".
- (i) p. 1, Summary: "Test case selection seeks to identify the test cases that are relevant to some set of recent
  changes."
- (i, iv) p. 1, Summary: "Test case prioritisation seeks to order test cases in such a way that early fault
  detection is maximised."

**A11. Elbaum, S., Rothermel, G., Penix, J. "Techniques for Improving Regression Testing in Continuous Integration
Development Environments." FSE '14, November 16–22, 2014, Hong Kong, China.**
- Held: `factory/factory_kg:elbaum2014cirts`, state held, `/Users/brock/GitHub/factory/corpus/inbox/elbaum2014cirts.pdf`.
  Page 1 text read.
- (i) p. 1, abstract, before submission: "we use regression test selection techniques to select a subset of the
  test suites for those modules".
- (i, iv) p. 1, abstract, after submission: "we use test case prioritization techniques to ensure that failures are
  reported more quickly".
- (i) p. 1, abstract: "algorithms that are relatively inexpensive and do not rely on code coverage information".

**A12. Gligoric, M. "Regression Test Selection: Theory and Practice." Doctoral dissertation.** Institution and
year (2015, per the entry id) were not read from the title page: *requires verification*.
- Held: `factory/factory_kg:gligoric2015phd`, state held, `/Users/brock/GitHub/factory/corpus/inbox/gligoric2015phd.pdf`.
  Abstract read (pp. ii–iii; PDF pages 3–4).
- (i) p. ii: "RTS is safe if it guarantees that unselected tests cannot be affected by the changes".
- (i) p. ii, on choosing tests by hand: "manual RTS is not safe 74% of the time and not precise 73% of the time".
- (i) p. iii: "A test need not be run in the new project revision if none of its dependent files changed."
- (i) p. iii: "reduced the testing time by 32% on average (and by 54% for longer-running test suites) compared to
  executing all tests".

**A13. Legunsen, O., Hariri, F., Shi, A., Lu, Y., Zhang, L., Marinov, D. "An Extensive Study of Static Regression
Test Selection in Modern Software Evolution." FSE '16, November 13–18, 2016, Seattle, WA, USA.**
- Held: `factory/factory_kg:legunsen2016staticrts`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/legunsen2016staticrts.pdf`. Page 1 text read.
- (i) p. 1, abstract: "a technique is safe if it selects to run all tests that may be affected by code changes".
- (i) p. 1, abstract: "comparable to Ekstazi, with similar performance benefits, but at the risk of being unsafe
  sometimes".
- (i) p. 1, §1: "engineers at Google have observed a quadratic increase in their total test-running times".

**A14. Wang, Y., Pradel, M., Liu, Z. "Names Are All You Need: Effective and Safe Regression Test Selection for
Python." arXiv:2605.25356v1 [cs.SE], 25 May 2026.**
- Held: `factory/factory_kg:pyrts2026names`, state held, `/Users/brock/GitHub/factory/corpus/inbox/pyrts2026names.pdf`.
  Page 1 text read.
- (i) p. 1, §1: "In continuous integration, the full test suite is often executed on every commit."
- (i) p. 1, abstract, why file-level selection is weak in Python: "Python's eager importing mechanism, in contrast,
  renders file-level dependency analysis overly conservative."
- (i) p. 1, abstract: "NameRTS skips 69.90% of test files on average". Also: "reduces end-to-end testing time by
  45.59%".
- (i) p. 1, abstract, safety: "NameRTS selects all affected tests for 99.6% of commits".

### Flaky tests (iii)

**A6. Luo, Q., Hariri, F., Eloussi, L., Marinov, D. "An Empirical Analysis of Flaky Tests." FSE '14,
November 16–22, 2014, Hong Kong, China. DOI 10.1145/2635868.2635920 (catalog row).**
- Held: `/Users/brock/kg-archive/inbox/routed/luo_2014_empirical_analysis_of_flaky_tests_fse.pdf` (pages 1–2 read).
  Also `factory/factory_kg:luo2014flakytests`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/luo2014flakytests.pdf` (same byte size). `squiddy/library:luo2014flaky`
  is metadata_only.
- Prevalence, p. 1, §1 (Google TAP, by personal communication, footnote 2): "73K out of 1.6M (4.56%) test failures
  were caused by flaky tests".
- Causes, p. 2, Table 1, F.1: "The top three categories of flaky tests are Async Wait, Concurrency, and Test Order
  Dependency."
- What is done, p. 1, §1: "The most common approach is to run a flaky test multiple times, and if it passes in any
  run, declare it passing".
- What to do, p. 2, Table 1, I.12: "Flaky tests should not simply be removed or disabled because they can help
  uncover bugs in the CUT."
- Order dependence, p. 2, Table 1, F.10: "Most Test Order Dependency flaky tests (74%) are fixed by cleaning the
  shared state between test runs."

**A7. Gruber, M., Lukasczyk, S., Kroiß, F., Fraser, G. "An Empirical Study of Flaky Tests in Python."
arXiv:2101.09077v1 [cs.SE], 22 Jan 2021.** Conference venue: *requires verification*.
- Held: `/Users/brock/kg-archive/inbox/unmatched/arxiv_2101.09077_gruber_2021_flaky_tests_in_python.pdf`. In no
  graph. Pages 1–2 read.
- Order dependence, p. 1, abstract: "Order dependency is a much more dominant problem in Python, causing 59% of the
  7 571 flaky tests in our dataset."
- Infrastructure, p. 1, abstract: "Another 28% were caused by test infrastructure problems, which represent a
  previously undocumented cause of flakiness."
- Infrastructure defined, p. 2, §II.A: "a test being flaky due to reasons outside the project's code but inside the
  test execution environment".
- Reruns, p. 1, abstract: "A 95% confidence that a passing test case is not flaky on average would require 170
  reruns."
- Reruns, p. 1, §I: "it can only mitigate the problem by making flaky failures less likely, as a flaky test could
  still fail all reruns".

**A8. Parry, O., Kapfhammer, G. M., Hilton, M., McMinn, P. "A Survey of Flaky Tests." ACM Transactions on Software
Engineering and Methodology 31(1), article 17, 2022. DOI 10.1145/3476105.** The held copy is the authors' accepted
version from White Rose Research Online. Its cover sheet is PDF page 1, so manuscript page n is PDF page n+1.
- Held: `/Users/brock/kg-archive/inbox/unmatched/parry_2022_survey_of_flaky_tests_tosem.pdf`. In no graph. PDF
  pages 1–3 read; PDF page 39 text read.
- Prevalence, PDF p. 2, abstract: "A recent survey of software developers found that 59% claimed to deal with flaky
  tests on a monthly, weekly or daily basis."
- Order dependence, PDF p. 3, §1: "one whose outcome depends upon the test execution order, but is otherwise
  deterministic".
- Consequence, PDF p. 3, §1: "developers may be tempted to ignore flaky test failures, which has been demonstrated
  to have potentially detrimental effects on software stability".
- Reruns, PDF p. 39, reporting a study of 24 Java projects: "flaky tests were still being detected after up to
  10,000 reruns. This demonstrated the impracticality of straight-forward rerunning".
- Not found: the word "quarantined" occurs once (PDF p. 37), describing a training set. No page read recommends
  quarantine.

**A9. matklad (Aleksey Kladov, per the page's contact link). "Catch Flakes On Main." Blog post, 14 May 2026,
matklad.github.io/2026/05/14/catch-flakes-on-main.html.**
- Held: `/Users/brock/kg-archive/inbox/unmatched/matklad_2026-05-14_catch_flakes_on_main.html`. In no graph. Whole
  post read (it is about 250 words).
- (iii, ii) The rule: "When using not rocket science rule / merge queue, continue to redundantly run the full test
  suite on main."
- (iii) "Maintain an easily accessible list of recent main failures — these are the flaky tests to eradicate."
- (iii, ii) The reason: "if there's a guarantee that every commit on the main branch passes the tests, then every
  failure on main is a flake, by definition".
- (iii) Causes: "due to a genuine bug (assumptions about scheduling that mostly hold) or due to instability of
  underlying infrastructure".
- (iii) On rerunning a change's failed run: "the temptation to just re-run the test suite is enormous".

**A15. Zhang, S., Jalali, D., Wuttke, J., Muşlu, K., Lam, W., Ernst, M. D., Notkin, D. "Empirically Revisiting the
Test Independence Assumption." ISSTA '14, July 21–25, 2014, San Jose, CA, USA.**
- Held: `factory/factory_kg:zhang2014testindependence`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/zhang2014testindependence.pdf`. Pages 1, 3 text read.
- (iii) p. 1, abstract: "test dependence can cause non-trivial consequences, such as masking program faults and
  leading to spurious bug reports".
- (iii) p. 3, §2: "Most of the dependent tests (94 out of 96) result in false alarms: the test should pass but
  fails after reordering due to the dependence."
- (iii, i) p. 1, §1: "If the suite contains an order-dependent test, then prioritization or selection can introduce
  test failures".

**A16. Lam, W., Zhang, S., Ernst, M. D. "When Tests Collide: Evaluating and Coping with the Impact of Test
Dependence." University of Washington.** Venue or report number is not on page 1; year 2015 is from the entry id:
*requires verification*.
- Held: `factory/factory_kg:lam2015testscollide`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/lam2015testscollide.pdf`. Page 1 text read.
- (iii, i) p. 1, abstract: "many downstream testing techniques, including test prioritization, test selection, and
  test parallelization, assume test independence. However, this critical assumption often does not hold in
  practice."
- (iii) p. 1, abstract: "111 of those tests yield a different test result (success vs. fail) if the suite is
  parallelized to run on 16 CPUs".

**A17. Gyori, A., Shi, A., Hariri, F., Marinov, D. "Reliable Testing: Detecting State-Polluting Tests to Prevent
Test Dependency." ISSTA '15, July 12–17, 2015, Baltimore, MD, USA.**
- Held: `factory/factory_kg:gyori2015pollution`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/gyori2015pollution.pdf`. Page 1 text read.
- (iii) p. 1, abstract: "the main reason for test dependencies is the “pollution” of state shared across tests".
- (iii) p. 1, abstract: "test dependencies that can cause tests to fail unexpectedly, not exposing bugs in the
  code under test but in the test code itself".

**A18. Bell, J., Kaiser, G., Melski, E., Dattatreya, M. "Efficient Dependency Detection for Safe Java Test
Acceleration." ESEC/FSE '15, August 31 – September 4, 2015, Bergamo, Italy.**
- Held: `factory/factory_kg:bell2015electrictest`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/bell2015electrictest.pdf`. Page 1 text read.
- (i, iii) p. 1, §1, on minimization, prioritization, selection and parallelization: "All of these techniques
  involve executing tests out of order". They do so "making the assumption that individual test cases are
  independent".

**A19. Berndt, A., Baltes, S., Bach, T. "Taming Timeout Flakiness: An Empirical Study of SAP HANA." ICSE-SEIP '24,
April 14–20, 2024, Lisbon, Portugal. DOI 10.1145/3639477.3639741. Held as arXiv:2402.05223v3.**
- Held: `factory/factory_kg:berndt2024timeoutflakiness`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/berndt2024timeoutflakiness.pdf`. Page 1 text read.
- Timing, p. 1, abstract: "Test timeouts account for 70% of flaky test failures."
- Prevalence, p. 1, abstract: "The test flakiness rate ranges from 49% to 70%, depending on the number of repeated
  test executions."
- What is done, p. 1, abstract: "manually adjusting timeout values is a tedious and ineffective task".
- Result, p. 1, abstract: "reduces timeout-related flaky failures by 80% and reduces the overall median timeout
  value by 25%".

**A20. Aïdasso, H., Bordeleau, F., Tizghadam, A. "On the Diagnosis of Flaky Job Failures: Understanding and
Prioritizing Failure Categories." arXiv:2501.04976v1 [cs.SE], 9 Jan 2025.**
- Held: `factory/factory_kg:aidasso2025flakyjobs`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/aidasso2025flakyjobs.pdf`. Page 1 text read.
- (iii) p. 1, abstract: "flaky job failures are one of the main issues hindering CD".
- (iii) p. 1, abstract: "This study examines 4,511 flaky job failures at TELUS".
- (iii, iv) p. 1, abstract: "We identified 46 flaky failure categories". Clustering and recency, frequency and
  monetary measures then give "14 priority categories".

### Scheduling and queues (iv)

**A21. Sugimori, Y., Kusunoki, K., Cho, F., Uchikawa, S. "Toyota production system and Kanban system:
materialization of just-in-time and respect-for-human system." International Journal of Production Research 15(6),
553–564, 1977. DOI 10.1080/00207547708943149.**
- Held: `factory/factory_kg:sugimori1977tps`, state held, `/Users/brock/GitHub/factory/corpus/inbox/sugimori1977tps.pdf`.
  Journal pages 557–559 read (PDF pages 6–8); page 555 text read. This is the scheduling work FAC-286 found held.
- (iv) p. 555, the pull rule: "the following process withdrawing the parts from the preceding process".
- (iv) p. 558: "only as much as the subsequent process has withdrawn is produced".
- (iv) p. 557, on inventory: "it hides the causes of waste that should be remedied".
- (iv) p. 559: "the workers are informed of the priority order of the parts to be processed and the state of
  production advancement".
- (v) statements from this paper are under "Stopping the line" below.

**A23. Reinertsen, D. "Towards Developing Accelerators in Half the Time." Proceedings of IPAC2011, San Sebastián,
Spain, paper WEIB02, pp. 1978 ff.**
- Held: `factory/factory_kg:reinertsen2011ipac`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/reinertsen2011ipac.pdf`. Pages 1978–1979 read; third page text read.
- (iv) p. 1979: "a process with variability will experience geometrically larger queues as we approach 100 percent
  resource utilization".
- (iv) p. 1979: "In a traditional process it is not unusual to see work products spend 80 percent of their
  lifetimes waiting idle in queues."
- (ii, iv) p. 1978, abstract: "These small batches accelerate valuable feedback and reduce the size of in-process
  queues."
- (iv) p. 1979: "COD is the economic value of a one month delay in the delivery of a project."
- (ii) third page, "Small batch size": "The key to enabling work in small batch sizes is to reduce the transaction
  costs associated with each batch."

**A24. Reinertsen, D. G. "Understanding the Magic of Lean Product Development." Slides, QCon 2011,
November 16, 2011. 35 slides.**
- Held: `factory/factory_kg:reinertsen2011qcon`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/reinertsen2011qcon.pdf`. Slides 13–14 read; slides 4, 9, 16, 23 text
  read. Slides carry no spoken argument, so they support only what is printed.
- (iv) slide 23, "Queueing Disciplines", a list with no ranking: "FIFO", "High Cost of Delay First (HDCF)",
  "Minimum Slack Time First (MSTF)", "Weighted Shortest Job First (WSJF)".
- (iv) slide 16, "Visual WIP Boards": "WIP Constraint = 10 units".
- (iv) slide 4, "The TPS Emergency Room", a thought-example: "We will stop admitting work when we reach our preset
  WIP limit."
- (ii) slide 13, "Benefits of Small Batch Testing", a diagram: "Smaller Changes" lead to "Less Debug Complexity"
  and "Cheaper Debug".
- (iv) slide 9: "Queue Size vs. Capacity Utilization", with the note "Assumes M/M/1/Infinite Queue".

**A25. Little, J. D. C. "A Proof for the Queuing Formula: L = λW." Operations Research 9(3), 383 ff., 1961.
DOI 10.1287/opre.9.3.383 (catalog row).**
- Held: `factory/factory_kg:little1961proof`, state held, `/Users/brock/GitHub/factory/corpus/inbox/little1961proof.pdf`.
  Page 383 text read. The text layer is noisy OCR, so only short runs are quoted.
- (iv) p. 383, the quantities: "the mean number of units in the system". And: "the mean time spent by a unit in the
  system".
- (iv) p. 383: the formula L = λW is shown to hold when the three means are finite and the processes strictly
  stationary (paraphrase; the OCR of that sentence is damaged). This is the relation that ties work in process to
  time in system at a given arrival rate.

**A26. Kelley, J. E., Jr., Walker, M. R. "Critical-Path Planning and Scheduling." 1959 Proceedings of the Eastern
Joint Computer Conference, pp. 160 ff. DOI 10.1145/1460299.1460318 (catalog row).**
- Held: `factory/factory_kg:kelley1959critical`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/kelley1959critical.pdf`. `seldon/seldon_biblio:kelley1959critical` is
  metadata_only. Page 160 and PDF pages 4, 6 text read.
- (iv) PDF p. 4: "it also contains at least one contiguous path of critical jobs through the project diagram from
  origin to terminus".
- (iv) PDF p. 6, what to expedite: "those jobs that control project completion time".

**A27. Zaharia, M., Borthakur, D., Sen Sarma, J., Elmeleegy, K., Shenker, S., Stoica, I. "Delay Scheduling: A
Simple Technique for Achieving Locality and Fairness in Cluster Scheduling." EuroSys '10, April 13–16, 2010, Paris,
France. DOI 10.1145/1755913.1755940 (catalog row).**
- Held: `factory/factory_kg:zaharia2010delay`, state held, `/Users/brock/GitHub/factory/corpus/inbox/zaharia2010delay.pdf`.
  Pages 1–2 text read.
- (iv) p. 1, §1: "job response times started to suffer due to Hadoop's FIFO scheduler. This was unacceptable for
  production jobs and made interactive queries impossible."
- (iv) p. 2: "Hadoop's default scheduler runs jobs in FIFO order, with five priority levels."

**A41. Tan, K. H. "The Verification Bottleneck in AI-Accelerated Knowledge Work: Queueing Epistemics, Verification
Capacity and Adaptive Human Oversight." Open Access Journal of Multidisciplinary Research 2(9), 1–17,
September 2026. DOI 10.47760/OAJMR.2026.v02i09.001.**
- Held: `critical-thinking-ai/critical_thinking_evidence:c29_W7207677819`, state held,
  `/Users/brock/kg-archive/critical-thinking-evidence/oa/c29_W7207677819.pdf`. Page 1 text read.
- Weight: a model with a synthetic Monte Carlo test. Its own abstract says: "These results are model-conditional
  rather than empirical estimates."
- (iv, v) p. 1, abstract: "verification delay is convex in load".
- (v) p. 1, abstract: "AI productivity should be governed by verification capacity, not generation capacity alone".

### Stopping the line (v)

**A21 (continued). Sugimori et al. 1977.**
- (v) p. 557, jidoka defined: "to make the equipment or operation stop whenever an abnormal or defective condition
  arises".
- (v) p. 557: "the equipment or entire line stops, and any line with workers can be stopped by them".
- (v) p. 557, why: "It will only be necessary to make improvements by directing attention to the stopped equipment
  and the worker who did the stopping."
- (v) p. 558: "all workers at Toyota have a right to stop the line on which they are working".
- (v) p. 559: "he can stop the entire line by pressing the stop button near at hand".
- (v) p. 559, on making trouble visible: "a working place where not only the managers and foremen but also all
  workers can detect trouble. This is called ‘visible control’."
- Not found: the word "andon" does not occur in the paper's text.

**A22. Graban, M. "What Toyota's 1992 Booklet Says About Stopping the Line, and What It Leaves to You." Lean Blog
(leanblog.org), published 2 June 2026, modified 10 November 2026.**
- Held: `factory/factory_kg:graban2026toyota_line_stop`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/graban2026toyota_line_stop.html`. Matching passages read. A secondary
  source: it quotes Toyota's April 1992 booklet *The Toyota Production System*, which is not held.
- (v) quoting the booklet's jidoka section: "a worker anywhere on the assembly line who notices an abnormality can
  stop the production flow by pulling on a rope overhead or by pushing a button".
- (v) quoting the booklet: "lights a numbered lamp on a large andon signboard immediately to call the supervisor's
  attention to the problem".
- (v) Graban's own reading: "The line only stops if the problem isn't resolved with the help of a team leader
  during the job cycle."
- (v) Graban's test of a stop mechanism: "The question is whether anyone used it in the past month, and what
  happened to them when they did."

**A35. Google. "Example Error Budget Policy." The Site Reliability Workbook, appendix.** Authors and year were not
captured: *requires verification*.
- Held: `factory/factory_kg:google_sre_workbook_error_budget_policy`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/google_sre_workbook_error_budget_policy.html`. Matching passages read.
- (v) "SLO Miss Policy": "If the service has exceeded its error budget for the preceding four-week window, we will
  halt all changes and releases".
- (v, vi) "Outage Policy": "If a single incident consumes more than 20% of error budget over four weeks, then the
  team must conduct a postmortem."
- (v) "Non-Goals": "Halting change is undesirable; this policy gives teams permission to focus exclusively on
  reliability".

### Measuring a process, provenance, cause analysis (vi)

**A29. Shewhart, W. A. *Economic Control of Quality of Manufactured Product.* D. Van Nostrand, 1931.** Seldon's
AD-032 (line 300) cites it with that publisher and year. The held record's own date field reads 1923 and its
publisher field reads "D.van Nostrand Company, London": *requires verification* against a title page.
- Held: `factory/factory_kg:shewhart1931economic_ocr`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/shewhart1931economic_ocr.html`. It is the Internet Archive full-text
  OCR of item in.ernet.dli.2015.150272. The OCR has no page numbers, so locations are chapter and section headings
  plus the file's line numbers. The OCR prints commas as "^"; they are restored below.
  `critical_thinking_evidence:mem_shewhart1931` is a second entry, excluded as candidate_only, no bytes.
- (vi) Chapter I, §3 "Definition of Control" (file lines 3396–3399): "controlled when, through the use of past
  experience, we can predict, at least within limits, how the phenomenon may be expected to vary in the future".
- (vi) Chapter II, the third postulate (lines 3669–3672; the OCR prints "Postulate j"): "Assignable causes of
  variation may be found and eliminated."
- (vi) Chapter II (lines 3674–3677): "to secure control, the manufacturer must seek to find and eliminate assignable
  causes". The difficulty named next: "judging from an observed set of data whether or not assignable causes are
  present".
- (vi) Chapter XX, §4 "Criterion I — General" (line 25652), the first step of the test for lack of control: "Divide
  the n data into m rational subgroups".

**A30. Shewhart, W. A., edited by Deming, W. E. *Statistical Method from the Viewpoint of Quality Control.*
Washington: The Graduate School, The Department of Agriculture, 1939 (held record).**
- Held: `factory/factory_kg:shewhart1939statistical_ocr`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/shewhart1939statistical_ocr.html`. Internet Archive OCR of item
  CAT10502416. Locations are file line numbers.
- (vi) Editor's foreword (line 2798; it speaks of "Dr. Shewhart" in the third person): "The state of statistical
  control is therefore the goal of all experimentation."
- (vi) Editor's foreword (lines 2796–2797): "when distribution theory is not applicable for lack of control, any
  inference, statistical or otherwise, is little better than conjecture".
- (vi) Chapter I (lines 3154–3155): "the statistical control chart technique, which is in itself an operation of
  control".

**A31. W3C. "PROV-DM: The PROV Data Model." W3C Recommendation, 30 April 2013.**
- Held: `ai-readiness-kg/ai_readiness:w3c-prov-dm-data-model`, state held,
  `/Users/brock/GitHub/ai-readiness-kg/corpus/crosswalk/w3c-prov-dm-data-model.html`. Matching passages read.
- (vi) Abstract: "Provenance is information about entities, activities, and people".
- (vi) §2.1.1: "An activity is something that occurs over a period of time and acts upon or with entities".
- (vi) §2.1.1: "Generation is the completion of production of a new entity by an activity."
- (vi) §2.1.2: "A derivation is a transformation of an entity into another, an update of an entity resulting in a
  new one".

**A32. W3C. "PROV-O: The PROV Ontology." W3C Recommendation, 30 April 2013.**
- Held in four places:
  - `ai-readiness-kg/ai_readiness:w3c-prov-o-ontology`, held,
    `/Users/brock/GitHub/ai-readiness-kg/corpus/crosswalk/w3c-prov-o-ontology.html` (read);
  - `seldon/seldon_biblio:doc_w3c_prov_o_1`, held,
    `/Users/brock/kg-archive/seldon-biblio/docs/text/w3c_prov_o__6e48bcc4a0.txt`;
  - `squiddy/biblio:w3c_prov_o` and `squiddy/library:w3c_prov_o`, held, the ontology file `prov.ttl`;
  - `seldon/seldon_biblio:w3c_prov_o` is a separate metadata_only entry.
- (vi) Abstract: "It provides a set of classes, properties, and restrictions that can be used to represent and
  interchange provenance information generated in different systems and under different contexts."

**A33. Lunney, J., Lueder, S. "Postmortem Culture: Learning from Failure." Chapter in *Site Reliability
Engineering* (the page credits "Edited by Gary O' Connor").** Chapter number, book editors, publisher and year
(2016, per the entry id): *requires verification*. The whole book is only a candidate entry
(`critical_thinking_evidence:mem_beyer2016`, excluded, no bytes).
- Held: `factory/factory_kg:beyer2016sre_postmortem_culture`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/beyer2016sre_postmortem_culture.html`. Matching passages read.
- (vi) Opening: "A postmortem is a written record of an incident, its impact, the actions taken to mitigate or
  resolve it, the root cause(s), and the follow-up actions".
- (vi) "Google's Postmortem Philosophy": "It is important to define postmortem criteria before an incident occurs
  so that everyone knows when a postmortem is necessary."
- (vi) Same section: "You can't \"fix\" people, but you can fix systems and processes".

**A34. Lunney, J. and co-authors. "Postmortem Action Items: Plan the Work and Work the Plan." Page footers read
"SPRING 2017".** Co-authors and the periodical's name: *requires verification*.
- Held: `factory/factory_kg:lunney2017postmortemactions`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/lunney2017postmortemactions.pdf`. Pages 1, 3, 5 text read.
- (vi) p. 1: "If the AIs are not closed out, you are implicitly agreeing that it is acceptable to suffer the exact
  same outage again."
- (iv, vi) p. 3, priority and age: "outstanding P1 AIs have been open almost as long as outstanding P3 AIs".
- (vi) p. 3, a measure over time: "measuring the number of postmortem AIs created vs. closed by day. The widening
  distance between the two lines indicates accumulating technical debt over time".
- (vi) p. 5, against "human error" as a cause: "The system should not have been able to fail this way."

**A36. Ewaschuk, R. "Monitoring Distributed Systems." *Site Reliability Engineering*, chapter 6 (catalog title);
"Edited by Betsy Beyer".**
- Held: `factory/factory_kg:sre2016monitoring`, state held, `/Users/brock/GitHub/factory/corpus/inbox/sre2016monitoring.html`.
  Matching passages read.
- (vi) "The Four Golden Signals": "The four golden signals of monitoring are latency, traffic, errors, and
  saturation. If you can only measure four metrics of your user-facing system, focus on these four."
- Caution: these four are signals of a running service. They are not the four software delivery metrics, for which
  nothing is held (Section C).

**A37. Allspaw, J. "The Infinite Hows (or, the Dangers Of The Five Whys)." Kitchen Soap (blog), 14 November 2014.**
- Held: `factory/factory_kg:allspaw2014infinitehows`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/allspaw2014infinitehows.html`. Matching passages read.
- (vi) "The issue with the Five Whys is that it's tunnel-visioned into a linear and simplistic explanation of how
  work gets done and events transpire."
- (vi) "When we ask “how?”, we're asking for a narrative."

**A38. Card, A. J. "The problem with '5 whys'." BMJ Quality & Safety 26(8), 671–677, 2017.
DOI 10.1136/bmjqs-2016-005849.**
- Held: `factory/factory_kg:card2017fivewhys`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/card2017fivewhys.html`. **The held file is the AHRQ PSNet summary page,
  not the article.** It supports the citation and one summary sentence only.
- (vi) PSNet summary: "it tends to simplify complex problems and limit understanding of how processes fail".

**A39. U.S. Department of Energy. *Root Cause Analysis Guidance Document.* DOE-NE-STD-1004-92, February 1992.**
- Held: `factory/factory_kg:doe1992_ne_std_1004`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/doe1992_ne_std_1004.pdf`. PDF pages 1, 7, 15 text read.
- (vi) PDF p. 7, root cause: "the fundamental reason which, if corrected, will prevent recurrence of these and
  similar occurrences throughout the facility".
- (vi) PDF p. 15, §5.2.1: "The resulting chart is a cause and effects diagram that describes the time sequence of a
  series of tasks and/or actions and the surrounding conditions leading to an event."
- Not found: neither "Ishikawa" nor "fishbone" occurs in it. Its chart is an events-and-causal-factor chart on a
  time line, a different diagram from the fishbone.

**A40. Gotel, O. C. Z., Finkelstein, A. C. W. "An Analysis of the Requirements Traceability Problem." IEEE ICRE
1994. DOI 10.1109/icre.1994.292398 (catalog row).**
- Held: `factory/factory_kg:gotel1994traceability`, state held,
  `/Users/brock/GitHub/factory/corpus/inbox/gotel1994traceability.pdf`. Page 1 text read.
- (vi) p. 1, abstract: "the majority of the problems attributed to poor requirements traceability are due to
  inadequate pre-RS traceability".
- Bearing: lineage of a requirement back to its origin, the nearest held work to "we can't track the lineage of
  anything" other than PROV.

### Seldon's own control chart reading (task step 4)

- `grep -rln "control chart" /Users/brock/GitHub/seldon/docs` returns one file,
  `docs/design/AD-033_decision_register.md`. Line 22 reads: "R-29 (the cost control chart), was withdrawn by R-32
  on 2026-09-20 (probe F32)". It names a squiddy ruling as an example of a withdrawn decision. It cites no
  published source.
- QC-002's chart evidence is `docs/evidence/qc002/cpi_first_reading.yaml`: five estimate-versus-actual pairs,
  "AD-037-R8's first reading (QC-002 Part D)". The file cites no published source.
- The sources seldon's design documents name for charts, and whether each is held:
  - **Shewhart 1931**: cited in AD-032 (lines 93, 111, 300) for control limits and three-sigma. **Held** (A29).
  - **Montgomery 2020**, *Introduction to Statistical Quality Control*, 8th ed.: cited in AD-032 (lines 93, 301).
    **Not held**; no catalog row.
  - **"Wheeler's charts"**: AD-038-R6 (line 69) says they were "already adopted in AD-037-R8". AD-037-R8 as
    written (lines 240–247) names no Wheeler work; it points to FC-10. **No Wheeler work is held**, and none is in
    the catalog.
  - **ANSI/EIA-748 and a PMI 2003 paper on earned value**: cited in AD-037 (lines 55–59) for the cost performance
    index. The Library returns zero for "earned value".
  - **Goldratt 1984**: AD-032 line 95, "cited and not adopted". **Not held.**

### Held and surfaced, but not read for this note

Listed so a later reader does not take silence for absence. Each is `factory/factory_kg`, state held, under
`/Users/brock/GitHub/factory/corpus/inbox/` unless said otherwise.
- `rogers2018sreworkbook_postmortem.html`: "Postmortem Culture: Learning from Failure" (SRE Workbook).
- `googletesting2015changedetector.html`: "Testing on the Toilet: Change-Detector Tests Considered Harmful".
- `coffman1972optimal.pdf`: "Optimal scheduling for two-processor systems", DOI 10.1007/bf00288685.
- `graham1969bounds.pdf`: "Bounds on Multiprocessing Timing Anomalies", DOI 10.1137/0117039. The first page has no
  text layer; it was not read.
- `jacobson1988congavoid.pdf`: "Congestion Avoidance and Control", DOI 10.1145/52324.52356.
- `few2004dashboardconfusion.pdf` and `few2006commonpitfalls.pdf`: on dashboards.
- `cook_howcomplexsystemsfail.html`, `reason2000humanerror.html`, `peerally2017rca.html`, `qualityone_8d.html`,
  `nasa1970_fmeca_procedure.pdf`: failure and cause analysis.
- Five papers on root cause analysis by language models (`wang2023rcagent`, `chen2024rcacopilot`, `kim2026cloudrca`,
  `gopal2026rcatelemetry`, `huang2026opsharness`).
- On the same shelf by file name, never queried and never opened: `amdahl1967validity.pdf`, `gustafson1988reevaluating.pdf`,
  `rfc6298.md`, `wilkinson2016sre_practical_alerting.html`, `kohavi2009controlled.pdf`,
  `leveson_cast_handbook_landing.html`, `nasa2011_system_safety_handbook_v1.pdf`. Their catalog state was not checked.

---

## Section B. Asked and not held

One line per query that gave no usable published work. "Internal" means the only hits were the factory's own task
files, design notes or results. Raw output for every line is in `library_find.txt`.

**Catalogued, but no bytes held (an entry exists; the copy does not):**
- "Ohno": `factory_kg:ohno1988tps`, *Toyota Production System: Beyond Large-Scale Production* (Ohno, Productivity
  Press, 1988), metadata_only, "not-acquired-by-task".
- "poka-yoke": `factory_kg:shingo1986zqc`, *Zero Quality Control* (Shingo, 1986), metadata_only.
- "shortest remaining processing time": Schrage 1968 and Schrage and Miller 1966, both metadata_only,
  "paywalled_no_open_copy". FAC-286's RESULT also closes Smith 1956 the same way and records that none of the three
  statements seldon's ruling rests on could be verified from a held copy.
- "statistical process control", "process control", "control chart", "control charts": 15, 15, 3 and 12 rows, all in
  `critical_thinking_evidence`, every one excluded or metadata_only. No bytes.
- "quality control": 21 rows; the only held published work is Shewhart 1939 (A30). The acceptance-sampling rows are
  metadata_only or excluded.
- "site reliability engineering": the whole book is `mem_beyer2016`, excluded candidate_only. Two chapters are held
  separately (A33, A36).
- "not rocket science": `factory_kg:hoare2014notrocketscience`, excluded deferred, "title from recall".
- "bors": `factory_kg:hoare_bors_readme`, metadata_only, "held_copy_lost".
- "cause and effect": Pearl and Mackenzie, *The Book of Why*, candidate_only. No bytes, and not the fishbone.
- "Deming": one deferred citation stub, "Deming (2024)". No bytes.
- "traceability": Cleland-Huang 2012 and 2014, Antoniol 2002 are metadata_only; Gotel 1994 is held (A40).

**Zero rows:**
- Toyota Production System jidoka; jidoka; autonomation; andon; Ohno Toyota Production System; Toyota Way.
- Goldratt The Goal; Goldratt; Theory of Constraints; drum buffer rope.
- software process measurement; process measurement; software measurement; goal question metric; Basili.
- Accelerate Forsgren DORA four key metrics; DORA; four key metrics; software delivery performance; DevOps;
  continuous delivery; lead time; value stream.
- run chart; Shewhart (as a title word); Wheeler understanding variation; understanding variation; Introduction to
  Statistical Quality Control; earned value.
- provenance PROV (as one phrase; PROV-DM and PROV-O are held under their own titles).
- Ishikawa fishbone cause and effect diagram; Ishikawa; fishbone.
- submit queue; merge queue (the SubmitQueue paper is held under "master green"); batch testing; speculative;
  trunk-based.
- test prioritization; testing less; test impact analysis; test pollution; electric test.
- priority inversion; priority inheritance; queues; shortest processing time; cost of delay; weighted shortest job
  first.
- kanban WIP limit; work in process; work in progress; pull system; swarming.
- Reinertsen product development flow; product development flow; principles of product development flow.
- postmortems; flaky tests at google; lean software development; empirical software engineering.
- predictive test selection; art of testing less; survey of flaky tests; flaky tests in python; catch flakes on
  main. All five are held in `kg-archive/inbox/unmatched/` and in no graph (A1, A2, A7, A8, A9).

**Rows returned, none usable:**
- The Goal: two ai-readiness-kg design records. Internal.
- constraints: six rows, none on the Theory of Constraints.
- bottleneck: two papers on verifying AI output (one is A41). Nothing on production bottlenecks.
- measurement: 31 rows; internal records, sports and clinical measurement, one paper on observer agreement.
- metric, metrics: 6 and 12 rows; machine-learning and internal. Nothing on delivery metrics.
- Accelerate: one paper on skill decay.
- variation: one arnold design record. Internal.
- provenance: 21 rows; internal except two metadata_only papers on data provenance.
- batching; priority; sequencing; WIP; post-mortem; after action; throughput; cycle time: internal.
- queue: 24 rows; Schrage and Miller 1966 (metadata_only) and internal task records.
- queueing: one row, Tan 2026 (A41).
- incident: 46 rows; hazardous-materials and incident-command documents and internal incident notes.
- reliability: 28 rows; rater reliability, fitness tests, internal. Only the SRE chapter is on point.
- retrospective: two metadata_only papers on data harmonization.
- regression: 20 rows; the on-point ones are A10–A14.

---

## Section C. Named sources: where a search should start

The brief asked for one line each on sources assumed to have no held copy. Two of the seven turned out to be held;
that is stated on their lines. Every attribution below that no held copy supports is marked.

- **Jidoka and andon (Ohno).** Start from "jidoka", "autonomation", "andon", "fixed-position stop system", "line
  stop". Ohno's 1988 book is catalogued without a copy. Attribution of the terms to Ohno's book: **requires
  verification**. Held support that does exist: Sugimori et al. 1977 defines jidoka and the right to stop the line
  (A21); Graban 2026 quotes Toyota's 1992 booklet on the andon signboard (A22).
- **Theory of Constraints (Goldratt).** Start from "theory of constraints", "drum-buffer-rope", "five focusing
  steps", "bottleneck". Commonly attributed to Goldratt and Cox, *The Goal* (1984): **requires verification**. No
  catalog row. AD-032 cites "Goldratt 1984" as "cited and not adopted".
- **Goal-question-metric (Basili).** Start from "goal question metric", "GQM paradigm", "software measurement".
  Commonly attributed to Basili and Weiss (1984) and to Basili, Caldiera and Rombach (1994): **requires
  verification**. No catalog row; the name appears nowhere in the catalog.
- **Four delivery metrics (Forsgren et al., the DORA programme).** Start from "software delivery performance",
  "deployment frequency", "lead time for changes", "change failure rate", "time to restore service", "State of
  DevOps report". Commonly attributed to Forsgren, Humble and Kim, *Accelerate* (2018): **requires verification**.
  No catalog row. The only held trace is secondhand, in Juloori et al. 2025, p. 2 (A5).
- **Statistical process control: run chart and control chart (Shewhart, Wheeler).** **Shewhart is held** (A29,
  A30): control as prediction within limits, assignable causes, the control chart as an operation of control.
  Not held: any work with "run chart" in its title, and any work by Wheeler. Start from "run chart", "process
  behavior chart", "individuals and moving range (XmR) chart", "Western Electric rules", "rational subgroup".
  Attribution of the XmR method and *Understanding Variation* to Wheeler: **requires verification**.
- **W3C PROV.** **Held** (A31, A32): PROV-DM and PROV-O, both W3C Recommendations of 30 April 2013. Start from
  "entity", "activity", "agent", "wasGeneratedBy", "used", "wasDerivedFrom". That the PROV family has further
  parts (an overview, constraints) was not checked in the Library: **requires verification**.
- **Fishbone diagram (Ishikawa).** Start from "cause-and-effect diagram", "fishbone diagram", "Ishikawa diagram",
  "seven basic quality tools". Commonly attributed to Kaoru Ishikawa, *Guide to Quality Control*: **requires
  verification**. No catalog row. Held nearby, and not the same thing: DOE-NE-STD-1004-92's events-and-causal-factor
  chart (A39); two critiques of the five whys (A37, A38).

---

## Section D. Wanted list

For the parent to place in `wanted.md`. Bibliographic details here come from memory or from a citing document, not
from a held copy, so every line **requires verification** before it is cited.

**To fetch:**
1. Ohno, T. (1988). *Toyota Production System: Beyond Large-Scale Production.* Productivity Press. Already
   catalogued as `factory_kg:ohno1988tps`, metadata_only. Why: the primary source for jidoka and andon; AD-032 cites
   it.
2. Toyota Motor Corporation (April 1992). *The Toyota Production System* (booklet). Why: the primary text of the
   fixed-position stop system that Graban quotes; only the quotation is held.
3. Goldratt, E. M., Cox, J. (1984). *The Goal.* Why: Theory of Constraints; AD-032 cites it with no held copy.
4. Basili, V. R., Caldiera, G., Rombach, H. D. (1994). "The Goal Question Metric Approach." *Encyclopedia of
   Software Engineering.* Why: the operator named measurement organized by goals; nothing is held.
5. Forsgren, N., Humble, J., Kim, G. (2018). *Accelerate.* Or the DORA "State of DevOps" reports, which are openly
   published. Why: the four delivery metrics; only a secondhand figure is held.
6. Wheeler, D. J. *Understanding Variation: The Key to Managing Chaos.* Why: AD-038-R6 names "Wheeler's charts" and
   no Wheeler work is held or catalogued.
7. Montgomery, D. C. (2020). *Introduction to Statistical Quality Control*, 8th ed. Wiley. Why: AD-032 cites it for
   the difference between specification limits and control limits; not held.
8. A primary source on the run chart, for example Perla, R. J., Provost, L. P., Murray, S. K. (2011), "The run
   chart: a simple analytical tool for learning from variation in healthcare processes", *BMJ Quality & Safety*.
   Why: the operator named run charts; no held work has "run chart" in its title.
9. Ishikawa, K. *Guide to Quality Control.* Why: the fishbone diagram, which the operator named; nothing is held.
10. Reinertsen, D. G. (2009). *The Principles of Product Development Flow.* Why: the held slides list WIP
    constraints and queueing disciplines without the argument; the IPAC paper cites the book as its reference [3].
11. Sha, L., Rajkumar, R., Lehoczky, J. P. (1990). "Priority Inheritance Protocols: An Approach to Real-Time
    Synchronization." *IEEE Transactions on Computers* 39(9). Why: priority inversion; nothing held treats it.
12. Micco, J. (2016). "Flaky Tests at Google and How We Mitigate Them." Google Testing Blog. Why: quarantine of
    flaky tests; no held page states that practice.
13. Hoare, G. (2014). "The Not Rocket Science Rule Of Software Engineering." Already catalogued as
    `factory_kg:hoare2014notrocketscience`, excluded deferred. And the bors README, catalogued with
    "held_copy_lost". Why: the origin of the merge-queue rule that the matklad post builds on.
14. Card, A. J. (2017). "The problem with '5 whys'." *BMJ Quality & Safety* 26(8), 671–677. Why: only a summary page
    is held.
15. The earned-value sources AD-037 cites for the cost performance index (ANSI/EIA-748; a 2003 PMI paper). Why:
    QC-002's only chart is a CPI chart and neither source is held.

**Not a fetch; an admission:**
16. Machalica 2019, Herzig 2015, Gruber 2021, Parry 2022 and the matklad post are on this machine in
    `/Users/brock/kg-archive/inbox/unmatched/` and in no graph's manifest, so the Library cannot find them. They
    need a manifest entry in factory-kg, not a download.

**Already closed; not re-requested:**
17. Schrage 1968, Schrage and Miller 1966, Smith 1956. FAC-286 found no open copy and closed them as metadata_only.
    The optimality statements seldon's ruling rests on remain unverified from any held copy.
