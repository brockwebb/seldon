# SEL-189 ADDENDUM 01: who should own each test and script in a product repository

**Date:** 2026-12-08. **Authored by:** factory coordinator, Desktop thread FCT-20, on the operator's word of 08:22 EST: "This is an anti-pattern. Why does the book have its own suite and gate? How is that a modular factory architecture? Projects do not decide, they are products. They're products of the machinery."

Do critical-thinking-ai first and in full; the other three repositories as the task already says.

## Observed (coordinator, 08:25 EST, by listing only)

critical-thinking-ai holds 95 files under `tests/` and 72 under `scripts/`. Most test files are named for the task or code review that wrote them (`test_ctai004*`, `test_review006f1*` and so on). Every merge there runs all of them (CTAI-089: 958 s, 23.9 minutes median). The coordinator has not read the files; do not take the reading below as established.

## Added to Part A, for critical-thinking-ai

A. Class every file under `tests/` and `scripts/` in `docs/evidence/sel189/book_ownership.csv` (file, lines, test-seconds where a JUnit gives them, what it checks or does in one line, class, where it should live, reason):
- `machinery`: code or a test of code that any project would need (fetching, admitting, extracting, releasing, exporting, manifest handling, review handling). Name the unit it belongs to (squiddy, seldon, factory, the Library) and whether that unit already has the same thing.
- `inspection`: a check of the product's data against a standard that is not particular to this book (conformance, manifest integrity, release integrity). Name the machinery check that does or should run it against any product.
- `product`: a check or script that is true only of this book (its chapters, its plan). Say why it cannot be data or configuration read by a shared check.
- `residue`: a test left by one task to prove that task's change, which checks nothing a later change could break. Give the evidence.
B. Totals by class: files, lines, test-seconds, and share of the gate's time.
C. State, from seldon's and squiddy's code and decisions and not from this addendum, what today decides that a product repository has a merge gate and a suite of its own: the decision ids, the config keys, and `~/GitHub/CLAUDE.md` section 5 ("Every feature has tests") as applied by sessions working inside a product.
D. Do not design the fix. End with what the record shows a product repository needs checked at merge, by class, and what it does not.
