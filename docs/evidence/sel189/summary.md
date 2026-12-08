# SEL-189 summary: where each other repository's test time goes

**Date:** 2026-12-08. Read from each repository's own gate records, test sources and git history; no test was run.
Per repository: `critical-thinking-ai.md`, `hazbrief-mcp.md`, `factory.md`, `squiddy.md`. The sensors that would
have shown it early: `guard.md`. Seldon's own figures (AD-041, SEL-183) are in the last column for comparison.

| | critical-thinking-ai | hazbrief-mcp | factory | squiddy | seldon (AD-041) |
|---|---|---|---|---|---|
| per-test record read | CTAI-089 gate JUnit, 12-06 | scheduled gate's two JUnits, 12-04 | FAC-321 gate JUnit, 12-06 | **none from the gate**; SQ-141's run, 11-15 | SEL-175 JUnit |
| tests / files | 1,010 / 91 | 8,789 / 201 | 2,595 / 216 | 2,883 / 194 (11-15); 3,712 now | |
| test-seconds | 1,519 | 14,351 | 437 | 4,604 (2,801 without PA-001's nested re-run, since removed) | 12,095 |
| costliest 10 % of tests hold | 94 % | 97 % | 69 % | 92 % | |
| gate wall, last 20 (median) | 1,461 s, all full, one worker | full 3,683 s, scoped 570 s | full 513 s, scoped 73 s | 3,467 s (13 kit-pass gates) | |
| general fixture | a child re-running a generator check or a checkpointed loop over the real tree (each replays the 55 MB ledger) | one full brief: a replay of the evidence store through `assemble`, or a live page run over a fresh one | none in seldon's form; the in-process coordinator `World` at 0.2–0.4 s a test | pockets of whole factory / record-pass runs | a whole dispatcher pass on a scratch project |
| share of seconds in the general fixture | 97 % of seconds in the 69 of 91 files using one; 82 % of the top 10 files' seconds are W child processes | 68.5 % (1,507 tests, 17 %) | none in seldon's form (§15.8 kill tests and one nested pytest hold most of the top) | about 4 % | 78 % (28 % of tests) |
| new test files using a heavy fixture | 71 % (W48), 78 % (W49) | 8 % (W43) to 46 % (W46), 42 % (W48) | 41 % (W48), 31 % (W49), at 0.2–0.4 s a test | about half since October, no trend | 9 % (Sept) to 49 % (Dec) |
| has the anti-pattern | **yes, the whole suite** | **yes, half-treated** (HB-223's store) | no | in pockets only; the slow part is elsewhere | yes |
| first seam, with its seconds | the generator-currency checks run from other tasks' test files: 24 tests, **572 s (38 %)** | `BriefRun`'s injected `start` fed from the store: 89 tests, **3,450 s (24 %)**; safe part 37 tests, 1,917 s | `test_fac127.py:89`'s nested pytest of 77 tests: **38 s here, median 58 s, about 10 % of every full gate** | `factory.decide` made pure (about 100 s); the real costs are data volume (x001, 447 s), encoder loads (436 s), an O(n²) replay (155 s), a serial whole-suite gate | the controls' probe stand-in (plan item 1) |
| filed | yes | yes | no | no | |

## What the four have in common

- **The cost is concentrated in every one:** 69 % to 97 % of test-seconds are in the costliest tenth of tests. One
  whole-suite JUnit is enough to see this, and every repository but squiddy writes one at every gate.
- **None of the costly fixtures is a database or the network.** Each is the repository's own heaviest artifact
  rebuilt per test: the dispatcher pass (seldon), a brief (hazbrief), the ledger replay (the book), the library
  graph and the encoder (squiddy).
- **The §15.8 kill-and-resume test is copied per loop in every repository** (book 27 files / 658 s, factory 12
  tests / 53 s, hazbrief about 230 s, squiddy's f001). The constitution requires it (section 15 item 8). Each copy
  pays a real child and real waits, and squiddy already carries the form.
- **The book is the case the operator named.** Half of its gate (764 of 1,519 test-seconds) tests machinery that
  belongs to squiddy, seldon or factory, 11 % is residue of single tasks, and under 5 % checks anything true only of
  the book (`critical-thinking-ai.md` sections 6 to 8). Its gate exists because AD-034-R26 requires a
  `dispatch.gate_command` of every repository the dispatcher merges for, and the first product's form (the whole
  local `tests/`) was copied.
