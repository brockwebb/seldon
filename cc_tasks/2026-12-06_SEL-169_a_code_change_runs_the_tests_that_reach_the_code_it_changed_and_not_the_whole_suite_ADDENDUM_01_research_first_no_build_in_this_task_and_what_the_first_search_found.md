# SEL-169 ADDENDUM 01: research first, no build in this task, and what the first search found

**Date:** 2026-12-06 13:10 EST. **Authored by:** factory coordinator, Desktop thread FCT-17, on the operator's words of 2026-12-06 13:06 EST: "I want a research task running on what is the right way to address this problem, because obviously we haven't fixed it. ... Find the way the pattern is supposed to be handled, and then we can design it in the industry accepted way." and "I have no idea if these fixes were actually researched and addressing root cause or anything."

This addendum overrides the task file where they differ.

## What changes

1. **Part B is not done in this task.** Do Part A only and stop. The design is written after he has the research. The build is its own task.
2. **Part A gains a step 0, done first:** say what the fixes already landed were built on. Read SEL-041's and SEL-055's task files, RESULTs and AD-034 ADDENDUM 12 and 13, and state in one table: what prior art each cited, whether a held copy or only a name backed it, and what cause each removed. Do the same for factory FAC-312. The answer to "were these researched" is this table, from the record, with no defence of it.
3. **Part A step 2 changes:** before writing any recorder, try the existing tool. Install `pytest-testmon` in a throwaway environment outside the repository's lock, build its dependency database once on seldon's suite, and use it for the replay in step 3 and the seeds in step 4. Write our own recorder only if testmon fails on this suite, and say exactly how it failed.
4. **The note answers five questions by name:** (a) how the selection is computed; (b) what forces every test to run, and how that set is kept small; (c) where and how often every test still runs; (d) what the selection is known to miss and what covers each miss; (e) what it costs to keep the dependency record current.

## What the first search found (2026-12-06, web search excerpts, not verified against held copies)

Treat every line below as a lead to verify, not as a finding. The Library holds `memon2017tap` (Taming Google-Scale Continuous Testing); read it first.

- **The pattern has a name and a common form.** Regression test selection, also called test impact analysis: for each change, run the tests whose outcome can depend on it; run everything on a schedule or after merge.
- **Google (TAP, Blaze/Bazel).** Selection by the build dependency graph: the tests a change transitively affects run before merge; after merge, affected tests run in batches. Sources: https://testing.googleblog.com/2011/06/testing-at-speed-and-scale-of-google.html ; https://hackthology.com/pdfs/icst-2025.pdf ; the open form is `bazel query "kind(test, rdeps(//..., set(<changed files>)))"`, https://bazel.googlesource.com/bazel/+/refs/heads/release-9.3.0/scripts/ci/ci.sh
- **Microsoft (Test Impact Analysis, Azure Pipelines).** Selection from a recorded map of tests to the code they ran. The selected set is impacted tests plus previously failing tests plus new tests. A change it cannot reason about falls back to every test. Every test runs at a set period. The fallback can be limited to named paths. Sources: https://learn.microsoft.com/en-us/vsts/build-release/test/test-impact-analysis ; https://devblogs.microsoft.com/devops/accelerated-continuous-testing-with-test-impact-analysis-part-3/
- **Datadog (Test Impact Analysis).** Per-test coverage against changed files; named "tracked files" force every test; documented misses are library dependencies, compiler options, external services and data files read by data-driven tests. Source: https://docs.datadoghq.com/tests/test_impact_analysis/
- **Python (pytest-testmon).** A pytest plugin that keeps a dependency database (`.testmondata`) from coverage and runs only the tests affected by changed files and methods; it supports subprocesses through the coverage hook; it does not track data files or external services. Source: https://pypi.org/project/pytest-testmon/
- **Meta (predictive test selection).** A learned model over past test outcomes, for a repository too large and too mixed in language for dependency recording. Source: https://arxiv.org/pdf/1810.05286.pdf . Not our scale; listed so the note can say why it is set aside.
- **Overview with the history:** https://martinfowler.com/articles/rise-test-impact-analysis.html

## Two readings to test against our record, not to assume

- Our scoped gate (declared path slices) is the hand-kept form of this pattern. It covers only changes that touch no code. Everything else falls back to every test. The waste is in how wide the fallback is.
- The book's result (59 of 91 test files read the sliced paths) and hazbrief's 53 minutes for a slide change look like the documented miss "data files read by tests" and the documented fallback "a file type the selector cannot reason about". If so, the design needs a narrow, named fallback and a way to record data-file reads, not only code reach.

## Stop conditions, added

- Fetching a paper needs network this task does not have. Do not fetch. List what must be fetched, with exact hostnames, in the RESULT.
- No session is stopped for spend. Monitoring only.
